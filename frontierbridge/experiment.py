"""Bounded, randomized paired development experiment; provider injected explicitly."""
from random import Random
from .lab import Policy, digest, require, valid_id
from .probes import PROBES
from .runner import run_probe
from .provider import MeteredProvider
from .intelligence import profile, propose

def plan(*, experiment_id, baseline, candidate, seed, task_ids):
    require(valid_id(experiment_id) and len(experiment_id)<=64,'invalid experiment ID')
    require(type(seed) is int,'invalid seed')
    policies=[Policy.parse({'policy_id':p.policy_id,'interventions':list(p.interventions)}) for p in (baseline,candidate)]
    require(policies[0].interventions!=policies[1].interventions,'identical interventions')
    ids=list(task_ids); known={p.task_id for p in PROBES}
    require(bool(ids) and len(ids)==len(set(ids)) and set(ids)<=known,'invalid probe selection')
    rng=Random(seed); ids.sort(); rng.shuffle(ids); schedule=[]
    for task in ids:
        arms=[0,1]; rng.shuffle(arms)
        for arm in arms: schedule.append({'task_id':task,'arm':arm,'run_id':f'{experiment_id}.{task}.{arm}'})
    return {'experiment_id':experiment_id,'seed':seed,'task_ids':sorted(ids),'policies':[{'policy_id':p.policy_id,'interventions':list(p.interventions)} for p in policies],'policy_digests':[p.fingerprint for p in policies],'schedule':schedule,'split':'development','certified':False}

def execute(*, experiment_plan, metered, journal, max_input_tokens, max_output_tokens):
    require(isinstance(metered,MeteredProvider),'invalid provider')
    policies=[Policy.parse(p) for p in experiment_plan['policies']]
    expected=plan(experiment_id=experiment_plan['experiment_id'],baseline=policies[0],candidate=policies[1],seed=experiment_plan['seed'],task_ids=experiment_plan['task_ids'])
    require(expected==experiment_plan,'plan changed or unsupported')
    require(all(type(x) is int and x>0 for x in (max_input_tokens,max_output_tokens)),'invalid token ceilings')
    snapshot=metered.ledger.snapshot()
    maximum=metered.price.charge(max_input_tokens,max_output_tokens)*len(expected['schedule'])
    require(not snapshot['halted'] and snapshot['cap']-snapshot['spent']-snapshot['pending']>=maximum,'insufficient estimated budget for full experiment')
    existing={r['run_id'] for r in journal.records()}
    require(not existing.intersection(s['run_id'] for s in expected['schedule']),'experiment already started; no automatic replay')
    probes={p.task_id:p for p in PROBES}; rows={}
    for s in expected['schedule']:
        r=run_probe(probe=probes[s['task_id']],policy=policies[s['arm']],metered=metered,journal=journal,run_id=s['run_id'],max_input_tokens=max_input_tokens,max_output_tokens=max_output_tokens)
        rows[s['task_id'],s['arm']]=r
    metrics=[]
    for arm in (0,1):
        subset=[rows[t,arm] for t in expected['task_ids']]
        passes=sum(r['status']=='pass' for r in subset); cost=sum(r['metered_cost_microusd'] for r in subset)
        metrics.append({'tasks':len(subset),'passes':passes,'cost_microusd':cost,'cost_per_pass_microusd':cost/passes if passes else None})
    return {'plan_digest':digest(expected),'model_revision':metered.price.model_revision,'baseline':metrics[0],'candidate':metrics[1],'uplift':(metrics[1]['passes']-metrics[0]['passes'])/len(expected['task_ids']),'profiles':[profile(list(rows.values()),model_revision=metered.price.model_revision,policy_digest=p.fingerprint) for p in policies],'certified':False,'warning':'Public development probes only; no model performance or promotion claim. Local cost estimate, provider may be a fixture.'}
