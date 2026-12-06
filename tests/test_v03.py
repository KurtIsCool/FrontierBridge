import unittest
from pathlib import Path
from tests.fixture_workspace import public_test_directory
from types import SimpleNamespace
from frontierbridge.lab import Policy, digest
from frontierbridge.probes import PROBES, FIXES, assess
from frontierbridge.intelligence import profile, propose
from frontierbridge.cluster import cluster_test, holm
from frontierbridge.experiment import plan, execute
from frontierbridge.runner import Journal
from frontierbridge.ledger import Ledger
from frontierbridge.provider import Price, Reply, MeteredProvider

BASE=Policy('base',())
CAND=Policy('candidate',('acceptance_criteria',))

def record(p, expr, run_id='r1', model='fixture', policy=BASE):
    return {'evidence_kind':'development_probe_provider_response','model_revision':model,'policy_digest':policy.fingerprint,'run_id':run_id,'task_id':p.task_id,'evaluator_digest':p.evaluator_digest,'certified':False,**assess(p,expr)}

class IntelligenceTests(unittest.TestCase):
    def setUp(self): self.rows=[record(p,p.buggy,'r'+str(i)) for i,p in enumerate(PROBES)]
    def test_profile(self):
        p=profile(self.rows,model_revision='fixture',policy_digest=BASE.fingerprint)
        self.assertEqual(p['attempts'],6); self.assertEqual(p['passes'],0); self.assertEqual(p['failure_counts']['behavior_mismatch'],6);self.assertFalse(p['certified'])
    def test_model_filter(self):
        r=record(PROBES[0],FIXES['clamp'],'other',model='other')
        self.assertEqual(profile(self.rows+[r],model_revision='fixture',policy_digest=BASE.fingerprint)['attempts'],6)
    def test_repeat_not_distinct(self):
        r=record(PROBES[0],PROBES[0].buggy,'another')
        p=profile(self.rows+[r],model_revision='fixture',policy_digest=BASE.fingerprint)
        self.assertEqual(p['attempts'],7);self.assertEqual(p['distinct_task_support']['behavior_mismatch'],6)
    def test_duplicate(self): self.assertRaises(ValueError,profile,self.rows+self.rows,model_revision='fixture',policy_digest=BASE.fingerprint)
    def test_wrong_evaluator(self):
        self.rows[0]['evaluator_digest']='x';self.assertRaises(ValueError,profile,self.rows,model_revision='fixture',policy_digest=BASE.fingerprint)
    def test_inconsistent_labels(self):
        self.rows[0]['diagnosis']=['execution_error'];self.assertRaises(ValueError,profile,self.rows,model_revision='fixture',policy_digest=BASE.fingerprint)
    def test_incomplete_checks(self):
        self.rows[0]['checks'].pop();self.assertRaises(ValueError,profile,self.rows,model_revision='fixture',policy_digest=BASE.fingerprint)
    def test_no_sealed(self):
        self.rows[0]['evidence_kind']='sealed';self.assertEqual(profile(self.rows,model_revision='fixture',policy_digest=BASE.fingerprint)['attempts'],5)
    def test_propose(self):
        r=propose(self.rows,BASE,model_revision='fixture'); self.assertEqual(r['candidates'][0]['policy']['interventions'],['acceptance_criteria']);self.assertEqual(r['candidates'][0]['status'],'untested_hypothesis')
    def test_no_failure_no_candidate(self):
        r=propose([record(PROBES[0],FIXES['clamp'])],BASE,model_revision='fixture');self.assertEqual(r['candidates'],[])
    def test_no_duplicate_skill(self):
        r=propose([record(PROBES[0],PROBES[0].buggy,policy=CAND)],CAND,model_revision='fixture');self.assertTrue(all(len(x['policy']['interventions'])==2 and x['policy']['interventions'][1]!='acceptance_criteria' for x in r['candidates']))

class ClusterTests(unittest.TestCase):
    def test_independent_clusters(self):
        r=cluster_test([(str(i),str(i),False,True) for i in range(6)]);self.assertEqual(r['one_sided_p'],1/64)
    def test_one_cluster(self):
        r=cluster_test([(str(i),'repo',False,True) for i in range(6)]);self.assertEqual(r['one_sided_p'],.5)
    def test_ties(self): self.assertEqual(cluster_test([('a','r',True,True)])['one_sided_p'],1)
    def test_mixed(self):
        r=cluster_test([('a','r1',False,True),('b','r1',False,True),('c','r2',True,False)]);self.assertEqual(r['one_sided_p'],.5);self.assertAlmostEqual(r['uplift'],1/3)
    def test_dup(self): self.assertRaises(ValueError,cluster_test,[('a','r',True,True)]*2)
    def test_holm(self): self.assertEqual(holm({'a':.01,'b':.03,'c':.04}),{'a':.03,'b':.06,'c':.06})
    def test_holm_bad(self): self.assertRaises(ValueError,holm,{'a':float('nan')})

class ExperimentTests(unittest.TestCase):
    def setUp(self):
        self.root = self.enterContext(public_test_directory())
        self.j = Journal(self.root / "j.sqlite")
        self.l = Ledger(self.root / "b.sqlite", 10000)
        self.calls=[]
        def generate(**kw):
            self.calls.append(kw)
            p=next(p for p in PROBES if p.prompt()==kw['prompt'])
            expr=FIXES[p.task_id] if 'acceptance criteria' in kw['instructions'] else p.buggy
            return Reply(expr,20,10,'fixture')
        self.m=MeteredProvider(SimpleNamespace(generate=generate),self.l,Price('fixture',1000000,1000000,'synthetic price'))
        self.p=plan(experiment_id='test',baseline=BASE,candidate=CAND,seed=42,task_ids=[p.task_id for p in PROBES])
    def run_experiment(self, p=None, ceiling=100): return execute(experiment_plan=p or self.p,metered=self.m,journal=self.j,max_input_tokens=ceiling,max_output_tokens=20)
    def test_reproducible(self): self.assertEqual(self.p,plan(experiment_id='test',baseline=BASE,candidate=CAND,seed=42,task_ids=reversed(self.p['task_ids'])))
    def test_pairs(self):
        r=self.run_experiment();self.assertEqual(r['baseline']['passes'],0);self.assertEqual(r['candidate']['passes'],6);self.assertEqual(len(self.calls),12);self.assertEqual(self.l.snapshot()['spent'],360);self.assertFalse(r['certified'])
    def test_tamper(self):
        self.p['schedule'].reverse();self.assertRaises(ValueError,self.run_experiment);self.assertEqual(len(self.calls),0)
    def test_budget(self): self.assertRaises(ValueError,self.run_experiment,ceiling=1000);self.assertEqual(len(self.calls),0)
    def test_replay(self): self.run_experiment();self.assertRaises(ValueError,self.run_experiment);self.assertEqual(len(self.calls),12)
    def test_duplicate_tasks(self): self.assertRaises(ValueError,plan,experiment_id='x',baseline=BASE,candidate=CAND,seed=1,task_ids=['clamp','clamp'])
    def test_identical_policy(self): self.assertRaises(ValueError,plan,experiment_id='x',baseline=BASE,candidate=BASE,seed=1,task_ids=['clamp'])
    def test_provider_failure_stops(self):
        def fail(**kw): raise TimeoutError('fixture timeout')
        self.m.provider=SimpleNamespace(generate=fail);self.assertRaises(TimeoutError,self.run_experiment);self.assertEqual(self.l.snapshot()['unsettled'],1);self.assertEqual(self.j.records(),[])
