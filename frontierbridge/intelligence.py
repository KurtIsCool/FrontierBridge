"""Development-only capability profiles and bounded candidate proposals.

Labels describe observable outcomes, not internal reasoning. No promotion, model
training, or teacher calls. Input is local probe records, not sealed data.
"""
from collections import Counter
from .lab import Policy, digest, require, valid_id
from .probes import PROBES

RULES = {
    'invalid_submission': ('acceptance_criteria',),
    'behavior_mismatch': ('acceptance_criteria', 'reproduce_first'),
    'execution_error': ('reproduce_first', 'regression_checks'),
    'edge_case_failure': ('acceptance_criteria', 'regression_checks'),
}

def profile(records, *, model_revision, policy_digest):
    probes = {p.task_id:p for p in PROBES}
    rows = []
    seen = set()
    for r in records:
        require(isinstance(r,dict), 'invalid record')
        if r.get('evidence_kind') != 'development_probe_provider_response':
            continue
        if r.get('model_revision') != model_revision or r.get('policy_digest') != policy_digest:
            continue
        key = r.get('run_id')
        require(valid_id(key) and key not in seen, 'duplicate or invalid run ID')
        seen.add(key)
        p = probes.get(r.get('task_id'))
        require(p is not None and r.get('evaluator_digest') == p.evaluator_digest, 'unknown probe/evaluator')
        require(r.get('certified') is False and r.get('status') in ('pass','fail'), 'invalid result')
        labels = r.get('diagnosis')
        require(isinstance(labels,list) and all(isinstance(x,str) and x in RULES for x in labels) and len(set(labels)) == len(labels), 'invalid failure labels')
        require(bool(labels) == (r['status']=='fail'), 'inconsistent outcome')
        checks=r.get('checks')
        require(isinstance(checks,list), 'missing checks')
        if labels == ['invalid_submission']:
            require(not checks, 'invalid submission must have no checks')
        else:
            require(len(checks)==len(p.cases), 'incomplete checks')
            require(all(isinstance(c,dict) and c.get('case')==case[0] and type(c.get('passed')) is bool and c.get('error') in (None,'domain_or_arithmetic_error') and not(c['passed'] and c.get('error')) for c,case in zip(checks,p.cases)), 'invalid checks')
            failed=[c for c in checks if not c['passed']]
            expected=[]
            if failed: expected.append('behavior_mismatch')
            if any(c['error'] for c in failed): expected.append('execution_error')
            if any(c['case'] in ('boundary','zero','touch','exceeds','negative','remainder','small','multiple','large') for c in failed): expected.append('edge_case_failure')
            require(labels==expected, 'diagnosis does not match checks')
        rows.append(r)
    require(bool(rows),'no matching development records')
    counts=Counter(label for r in rows for label in r['diagnosis'])
    unique={label:len({r['task_id'] for r in rows if label in r['diagnosis']}) for label in sorted(counts)}
    return dict(model_revision=model_revision,policy_digest=policy_digest,attempts=len(rows),distinct_tasks=len({r['task_id'] for r in rows}),passes=sum(r['status']=='pass' for r in rows),failure_counts=dict(sorted(counts.items())),distinct_task_support=unique,evidence={label:sorted(r['run_id'] for r in rows if label in r['diagnosis']) for label in sorted(counts)},records_digest=digest(sorted(rows,key=lambda r:r['run_id'])),certified=False,warning='Development records only; provider identity and evidence authenticity unverified. Repeated tasks are not independent.')

def propose(records, baseline, *, model_revision, max_candidates=4):
    require(type(max_candidates) is int and 1<=max_candidates<=8,'invalid candidate limit')
    baseline=Policy.parse({'policy_id':baseline.policy_id,'interventions':list(baseline.interventions)})
    p=profile(records,model_revision=model_revision,policy_digest=baseline.fingerprint)
    scores=Counter()
    evidence={}
    for label,n in p['distinct_task_support'].items():
        for skill in RULES[label]:
            if skill not in baseline.interventions:
                scores[skill]+=n
                evidence.setdefault(skill,set()).update(p['evidence'][label])
    ranked=sorted(scores,key=lambda s:(-scores[s],s))[:max_candidates]
    candidates=[]
    for skill in ranked:
        interventions=list(baseline.interventions)+[skill]
        candidate={'policy_id':'hyp-'+digest(interventions)[:16],'interventions':interventions}
        candidates.append({'policy':candidate,'support_score':scores[skill],'supporting_run_ids':sorted(evidence[skill]),'status':'untested_hypothesis'})
    return {'profile':p,'candidates':candidates,'certified':False,'warning':'Rule-based candidate generation; scores are heuristic, not expected uplift. No automatic promotion.'}
