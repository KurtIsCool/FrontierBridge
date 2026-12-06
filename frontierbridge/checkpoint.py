"""Operator CLI for v0.5 evaluation readiness. JSON artifacts; never shell eval."""
import argparse
import json
import os
from pathlib import Path
import shutil
import importlib.util
from subprocess import TimeoutExpired
from .lab import read_json, digest

def main(argv=None):
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('preflight')
    q=sub.add_parser('fetch-dev'); q.add_argument('destination'); q.add_argument('--rights-reviewed',action='store_true')
    q=sub.add_parser('prepare-subset'); q.add_argument('parquet'); q.add_argument('directory'); q.add_argument('provenance'); q.add_argument('splits'); q.add_argument('--id',action='append',required=True)
    q=sub.add_parser('prepare-controls'); [q.add_argument(k) for k in ('manifest','dataset','wrong_patches','directory')]; q.add_argument('--prefix',required=True)
    q=sub.add_parser('check-controls'); q.add_argument('gold'); q.add_argument('wrong'); q.add_argument('empty')
    q = sub.add_parser("verify-controls")
    for argument in ("prepared", "signed", "public_key"):
        q.add_argument(argument, type=Path)
    q=sub.add_parser('keygen'); q.add_argument('private'); q.add_argument('public')
    q=sub.add_parser('sign-report'); q.add_argument('report'); q.add_argument('private'); q.add_argument('--run-id',required=True); q.add_argument('--evaluator-revision',required=True)
    q=sub.add_parser('verify-report'); q.add_argument('envelope'); q.add_argument('public'); q.add_argument('--run-id',required=True); q.add_argument('--evaluator-revision',required=True); q.add_argument('--plan-digest',required=True)
    q=sub.add_parser('prepare-mini'); q.add_argument('manifest'); q.add_argument('instance_id'); q.add_argument('--image-id',required=True); q.add_argument('--model',required=True); q.add_argument('--mini-revision',required=True); q.add_argument('--budget-cents',type=int,required=True); q.add_argument('--steps',type=int,default=30)
    q=sub.add_parser('run-mini'); q.add_argument('job'); q.add_argument('agent_config'); q.add_argument('--reviewed-digest',required=True); q.add_argument('--dedicated-vm',action='store_true')
    q=sub.add_parser('import-mini'); q.add_argument('manifest'); q.add_argument('preds'); q.add_argument('output'); q.add_argument('--expected-model',required=True); q.add_argument('--label',required=True)
    q=sub.add_parser('run-official'); [q.add_argument(k) for k in ('manifest','receipt','predictions','dataset','checkout','workdir')]; q.add_argument('--run-id',required=True); q.add_argument('--dedicated-vm',action='store_true')
    a=p.parse_args(argv)
    try:
        from . import acquisition as ac, controls as co, attestation as at, mini_bridge as mi
        if a.command=='preflight':
            out={'docker':bool(shutil.which('docker')),'docker_socket':Path('/var/run/docker.sock').exists(),'swebench':bool(importlib.util.find_spec('swebench')),'mini_swe_agent':bool(importlib.util.find_spec('minisweagent')),'pyarrow':bool(importlib.util.find_spec('pyarrow')),'cryptography':bool(importlib.util.find_spec('cryptography')),'provider_credentials_present':any(bool(os.environ.get(k)) for k in ('OPENAI_API_KEY','ANTHROPIC_API_KEY')),'certified':False}
        elif a.command=='fetch-dev': out=ac.fetch_dev(a.destination,rights_reviewed=a.rights_reviewed)
        elif a.command=='prepare-subset': out=ac.prepare_subset(a.parquet,a.directory,ids=a.id,provenance=read_json(a.provenance),splits=read_json(a.splits))
        elif a.command=='prepare-controls': out=co.prepare_controls(read_json(a.manifest),a.dataset,read_json(a.wrong_patches),a.directory,prefix=a.prefix)
        elif a.command=='check-controls': out=co.control_verdict({k:read_json(getattr(a,k)) for k in ('gold','wrong','empty')})
        elif a.command == "verify-controls":
            from .control_evidence import ControlEvidence, verify_control_evidence
            out = verify_control_evidence(ControlEvidence(a.prepared, a.signed, a.public_key))
        elif a.command=='keygen': at.generate_keypair(a.private,a.public); out={'public_key':a.public}
        elif a.command=='sign-report': out=at.sign(read_json(a.report),run_id=a.run_id,evaluator_revision=a.evaluator_revision,private_key=a.private)
        elif a.command=='verify-report': out=at.verify(read_json(a.envelope),public_key=a.public,run_id=a.run_id,evaluator_revision=a.evaluator_revision,plan_digest=a.plan_digest)
        elif a.command=='prepare-mini': out=mi.prepare_job(read_json(a.manifest),a.instance_id,image_id=a.image_id,model=a.model,mini_revision=a.mini_revision,budget_usd_cents=a.budget_cents,steps=a.steps)
        elif a.command=='run-mini': out=mi.run_job(read_json(a.job),reviewed_job_digest=a.reviewed_digest,trusted_agent_config=read_json(a.agent_config),dedicated_vm=a.dedicated_vm)
        elif a.command=='run-official':
            from .official import run_official
            out=run_official(read_json(a.manifest),read_json(a.receipt),a.predictions,a.dataset,a.checkout,a.workdir,run_id=a.run_id,dedicated_vm=a.dedicated_vm)
        else: out=mi.import_mini_predictions(read_json(a.manifest),read_json(a.preds),a.output,expected_model=a.expected_model,label=a.label)
        print(json.dumps(out,indent=2,allow_nan=False))
        return 1 if a.command in ("check-controls", "verify-controls") and not out["passed"] else 0
    except (ValueError,TypeError,OSError,KeyError,ImportError,TimeoutExpired) as e:
        p.exit(2,f'error: {e}\n')
if __name__=='__main__': raise SystemExit(main())
