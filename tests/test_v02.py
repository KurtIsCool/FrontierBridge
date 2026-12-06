import unittest, sqlite3
from contextlib import closing
from pathlib import Path
from tests.fixture_workspace import public_test_directory
from types import SimpleNamespace
from frontierbridge.ledger import Ledger
from frontierbridge.provider import Reply, Price, MeteredProvider, ResponsesAdapter
from frontierbridge.expression import compile_expression
from frontierbridge.probes import PROBES,FIXES,assess
from frontierbridge.runner import Journal,smoke

class LocalTests(unittest.TestCase):
    def setUp(self):
        self.path = self.enterContext(public_test_directory()) / "db.sqlite"
    def test_reopen_pending(self):
        Ledger(self.path,100).reserve('a',70); l=Ledger(self.path,100); self.assertEqual(l.snapshot()['pending'],70); self.assertRaises(ValueError,l.reserve,'b',31)
    def test_settle(self):
        l=Ledger(self.path,100); l.reserve('a',70); l.settle('a',40); self.assertEqual(l.snapshot()['spent'],40); l.reserve('b',60)
    def test_no_reuse(self):
        l=Ledger(self.path,100); l.reserve('a',1); l.settle('a',0); self.assertRaises(ValueError,l.reserve,'a',1)
    def test_overrun_durable(self):
        l=Ledger(self.path,100); l.reserve('a',1); self.assertRaises(ValueError,l.settle,'a',2); l=Ledger(self.path,100); self.assertTrue(l.snapshot()['halted']);self.assertEqual(l.snapshot()['spent'],2)
    def test_cap_mismatch(self):
        Ledger(self.path,100); self.assertRaises(ValueError,Ledger,self.path,200)
    def test_unknown_charge(self):
        l=Ledger(self.path,100);self.assertRaises(ValueError,l.settle,'no',1)
    def test_price(self): self.assertEqual(Price('m',2_000_000,10_000_000,'test').charge(2,3),34)
    def test_invalid_tokens(self): self.assertRaises(ValueError,Price('m',1,1,'test').charge,True,0)
    def test_metered(self):
        l=Ledger(self.path,100); fake=SimpleNamespace(generate=lambda **kw:Reply('x',2,3,'m'))
        m=MeteredProvider(fake,l,Price('m',1_000_000,1_000_000,'fixture')); self.assertEqual(m.generate(call_id='a',instructions='',prompt='x',max_input_tokens=10,max_output_tokens=10).text,'x'); self.assertEqual(l.snapshot()['spent'],5)
    def test_unknown_usage_pending(self):
        l=Ledger(self.path,100)
        def fail(**kw): raise TimeoutError('unknown billing')
        m=MeteredProvider(SimpleNamespace(generate=fail),l,Price('m',1_000_000,1_000_000,'fixture'))
        self.assertRaises(TimeoutError,m.generate,call_id='a',instructions='',prompt='x',max_input_tokens=10,max_output_tokens=10);self.assertEqual(l.snapshot()['pending'],20)
    def test_adapter(self):
        def create(**kw):
            self.assertFalse(kw['store']);self.assertEqual(kw['model'],'m');return SimpleNamespace(output_text='x',usage=SimpleNamespace(input_tokens=2,output_tokens=3),model='m',status='completed')
        self.assertEqual(ResponsesAdapter(SimpleNamespace(responses=SimpleNamespace(create=create)),'m').generate(instructions='',prompt='p',max_output_tokens=10),Reply('x',2,3,'m'))
    def test_journal(self):
        j=Journal(self.path); r=smoke(j,'r1');self.assertEqual(r['pass_counts'],{'known_bug':0,'known_fix':6});self.assertEqual(j.records(),[r]);self.assertRaises(ValueError,smoke,j,'r1');self.assertFalse(r['certified'])
    def test_journal_tamper(self):
        j=Journal(self.path);smoke(j,'r');
        with closing(sqlite3.connect(self.path)) as db, db: db.execute("UPDATE runs SET payload='{}'")
        self.assertRaises(ValueError,j.records)

class ExpressionTests(unittest.TestCase):
    def test_fixtures(self):
        for p in PROBES:
            self.assertEqual(assess(p,FIXES[p.task_id])['status'],'pass');self.assertEqual(assess(p,p.buggy)['status'],'fail')
    def test_no_execution(self):
        for text in ['f(x)','x.__class__','[x]','x**2','(lambda: x)()','__import__("os")','x[0]','1.2','y','"str"']:
            with self.subTest(text=text): self.assertRaises(ValueError,compile_expression,text,('x',))
    def test_dead_branch_rejected(self): self.assertRaises(ValueError,compile_expression,'x if True else f(x)',('x',))
    def test_bounds(self): self.assertRaises(ValueError,compile_expression('x*x',('x',)),{'x':10**9})
    def test_short_circuit(self): self.assertEqual(compile_expression('x and 1//x',('x',))({'x':0}),0)
    def test_type_strict(self): self.assertEqual(assess(PROBES[2],'1')['status'],'fail')
    def test_prompt_hides_cases(self): self.assertNotIn('touch',PROBES[2].prompt())
    def test_invalid_diagnosis(self): self.assertEqual(assess(PROBES[0],'bad(x)')['diagnosis'],['invalid_submission'])

class PipelineTests(unittest.TestCase):
    def test_metered_probe_pipeline(self):
        from frontierbridge.runner import run_probe
        from frontierbridge.lab import Policy
        with public_test_directory() as d:
            l=Ledger(Path(d)/'budget.sqlite',1000); j=Journal(Path(d)/'runs.sqlite')
            def generate(**kw):
                self.assertIn('Clamp',kw['prompt']);self.assertNotIn('upper',kw['prompt']);self.assertIn('acceptance criteria',kw['instructions']);return Reply(FIXES['clamp'],10,5,'fake')
            m=MeteredProvider(SimpleNamespace(generate=generate),l,Price('fake',1_000_000,2_000_000,'local fixture'))
            r=run_probe(probe=PROBES[0],policy=Policy.parse({'policy_id':'p','interventions':['acceptance_criteria']}),metered=m,journal=j,run_id='probe1',max_input_tokens=100,max_output_tokens=20)
            self.assertEqual(r['status'],'pass');self.assertEqual(r['metered_cost_microusd'],20);self.assertEqual(l.snapshot()['spent'],20);self.assertEqual(j.records(),[r]);self.assertFalse(r['certified'])
