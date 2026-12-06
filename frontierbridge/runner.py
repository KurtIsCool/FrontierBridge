"""End-to-end deterministic probe smoke test and persistent event journal."""
from pathlib import Path
from dataclasses import asdict
from collections import Counter
import json
import sqlite3
from contextlib import closing
import time
from .lab import digest, canonical
from .probes import PROBES,FIXES,assess

class Journal:
    def __init__(self,path):
        self.path=Path(path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL)')
    def append(self, record):
        key=record['run_id']; raw=canonical(record).decode(); h=digest(record)
        try:
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute('INSERT INTO runs VALUES (?,?,?)',(key,raw,h))
        except sqlite3.IntegrityError as e: raise ValueError('run ID already exists') from e
        return h
    def records(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            rows=db.execute('SELECT payload,digest FROM runs ORDER BY id').fetchall()
        out=[]
        for raw,h in rows:
            r=json.loads(raw)
            if digest(r)!=h: raise ValueError('journal digest mismatch')
            out.append(r)
        return out

def smoke(journal,run_id):
    if not isinstance(run_id,str) or not run_id: raise ValueError('missing run ID')
    rows=[]
    for p in PROBES:
        for arm,text in [('known_bug',p.buggy),('known_fix',FIXES[p.task_id])]:
            t=time.monotonic(); score=assess(p,text)
            rows.append(dict(task_id=p.task_id,arm=arm,evaluator_digest=p.evaluator_digest,submission_digest=digest(text),elapsed_seconds=time.monotonic()-t,**score))
    totals={arm:sum(r['status']=='pass' for r in rows if r['arm']==arm) for arm in ('known_bug','known_fix')}
    profile=Counter(label for r in rows if r['arm']=='known_bug' for label in r['diagnosis'])
    record={'run_id':run_id,'evidence_kind':'authored_probe_smoke_test','certified':False,'paid_calls':0,'task_count':len(PROBES),'pass_counts':totals,'failure_profile':dict(profile),'rows':rows,'warning':'Known bugs and known fixes, not AI outputs. No model capability claim.'}
    journal.append(record)
    return record

def run_probe(*, probe, policy, metered, journal, run_id, max_input_tokens, max_output_tokens):
    """One metered provider submission; no automatic retry or promotion.

    Operator supplies a configured provider, pricing, ledger and token ceiling.
    Only the public specification is sent; hidden case inputs and expected outputs
    stay with the evaluator. This is a development probe, not a sealed benchmark.
    """
    from .lab import Policy, valid_id
    from .provider import MeteredProvider
    if probe not in PROBES or not isinstance(policy, Policy) or not isinstance(metered, MeteredProvider) or not valid_id(run_id):
        raise ValueError('invalid probe, policy, provider or run ID')
    # Reparse typed policy to enforce its allowlist even for manually constructed instances.
    policy = Policy.parse({'policy_id':policy.policy_id,'interventions':list(policy.interventions)})
    instructions = 'Repair only the requested expression. Do not return commentary or code fences.\n' + policy.render()
    start=time.monotonic()
    reply=metered.generate(call_id=run_id,instructions=instructions,prompt=probe.prompt(),max_input_tokens=max_input_tokens,max_output_tokens=max_output_tokens)
    result=assess(probe,reply.text)
    record={'run_id':run_id,'task_id':probe.task_id,'evidence_kind':'development_probe_provider_response','certified':False,'model_revision':reply.model_revision,'policy_digest':policy.fingerprint,'evaluator_digest':probe.evaluator_digest,'submission_digest':digest(reply.text),'input_tokens':reply.input_tokens,'output_tokens':reply.output_tokens,'metered_cost_microusd':metered.price.charge(reply.input_tokens,reply.output_tokens),'price_source':metered.price.source,'elapsed_seconds':time.monotonic()-start,**result,'warning':'Development probe; provider authenticity and billing not independently verified.'}
    journal.append(record)
    return record
