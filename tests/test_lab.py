import unittest
from dataclasses import replace, asdict
from frontierbridge.lab import Manifest, Task, Arm, Observation, Policy, evaluate, digest
from frontierbridge.budget import Budget

H = 'a'*64
J = 'b'*64
K = 'c'*64

def fixture():
    m = Manifest.parse({'schema_version':1,'evidence_kind':'synthetic_fixture','tasks':[dict(task_id=f't{i}',repository_family=f'r{i//5}',split='validation',revision='fixture-v1',evaluator_digest=H,dataset_license='original test fixture',source='local synthetic fixture') for i in range(20)]})
    a = Arm.parse(dict(arm_id='baseline',model_revision='synthetic',scaffold_digest=H,policy_digest=J,budget_usd=1))
    b = replace(a,arm_id='candidate',policy_digest=K)
    rows = [Observation.parse(dict(task_id=t.task_id,arm_id=arm.arm_id,status='pass' if arm == b or i<5 else 'fail',cost_usd=.1,elapsed_seconds=1,critical_violation=False,evaluator_digest=H,artifact_digest=digest([t.task_id,arm.arm_id]))) for i,t in enumerate(m.tasks) for arm in (a,b)]
    return m,a,b,rows

class LabTests(unittest.TestCase):
    def test_fixture_gate_not_certification(self):
        r=evaluate(*fixture()); self.assertTrue(r['exploratory_gate_passed']); self.assertFalse(r['certified']); self.assertEqual(r['uplift'],.75)
    def test_order_independence(self):
        m,a,b,r=fixture(); self.assertEqual(evaluate(m,a,b,r),evaluate(m,a,b,list(reversed(r))))
    def test_missing(self):
        m,a,b,r=fixture(); self.assertRaises(ValueError,evaluate,m,a,b,r[:-1])
    def test_duplicate(self):
        m,a,b,r=fixture(); self.assertRaises(ValueError,evaluate,m,a,b,r+[r[0]])
    def test_evaluator_mismatch(self):
        m,a,b,r=fixture(); r[0]=replace(r[0],evaluator_digest=J); self.assertRaises(ValueError,evaluate,m,a,b,r)
    def test_cost_cap(self):
        m,a,b,r=fixture(); r[0]=replace(r[0],cost_usd=2); self.assertRaises(ValueError,evaluate,m,a,b,r)
    def test_infra_failure(self):
        m,a,b,r=fixture(); r[0]=replace(r[0],status='infra_error'); self.assertFalse(evaluate(m,a,b,r)['exploratory_gate_passed'])
    def test_violation(self):
        m,a,b,r=fixture(); r[0]=replace(r[0],critical_violation=True); self.assertFalse(evaluate(m,a,b,r)['exploratory_gate_passed'])
    def test_model_mismatch(self):
        m,a,b,r=fixture(); self.assertRaises(ValueError,evaluate,m,a,replace(b,model_revision='other'),r)
    def test_budget_mismatch(self):
        m,a,b,r=fixture(); self.assertRaises(ValueError,evaluate,m,a,replace(b,budget_usd=2),r)
    def test_sealed(self):
        self.assertRaises(ValueError,evaluate,*fixture(),split='sealed')
    def test_family_leakage(self):
        m,*_=fixture(); raw=m.to_dict(); raw['tasks'][0]['split']='sealed'; self.assertRaises(ValueError,Manifest.parse,raw)
    def test_unknown_intervention(self):
        self.assertRaises(ValueError,Policy.parse,dict(policy_id='x',interventions=['arbitrary_shell']))
    def test_policy_render(self):
        p=Policy.parse(dict(policy_id='x',interventions=['reproduce_first'])); self.assertIn('Reproduce',p.render())
    def test_bool_cost(self):
        _,_,_,r=fixture(); d=asdict(r[0]); d['cost_usd']=True; self.assertRaises(ValueError,Observation.parse,d)
    def test_no_success(self):
        m,a,b,r=fixture(); r=[replace(x,status='fail') for x in r]; o=evaluate(m,a,b,r); self.assertIsNone(o['baseline_metrics']['cost_per_success']); self.assertFalse(o['exploratory_gate_passed'])

class BudgetTests(unittest.TestCase):
    def test_reservation(self):
        b=Budget(100); b.reserve('a',70); self.assertRaises(ValueError,b.reserve,'b',40); b.settle('a',30); b.reserve('b',70); b.settle('b',70); self.assertEqual(b.spent,100)
    def test_overrun_halts(self):
        b=Budget(100); b.reserve('a',20); self.assertRaises(ValueError,b.settle,'a',30); self.assertTrue(b.halted); self.assertRaises(ValueError,b.reserve,'b',1)
    def test_no_reuse(self):
        b=Budget(100); b.reserve('a',20); b.settle('a',0); self.assertRaises(ValueError,b.reserve,'a',20)
