"""CLI for offline planning and result import."""
import argparse
import json
import sys
from .lab import Manifest, Policy, Arm, Observation, evaluate, read_json, digest
from .manual_cli import register_manual_commands, run_manual


def main(argv=None):
    p = argparse.ArgumentParser(prog='frontierbridge')
    sub = p.add_subparsers(dest='command', required=True)
    v = sub.add_parser('validate-manifest')
    v.add_argument('manifest')
    s = sub.add_parser('render-policy')
    s.add_argument('policy')
    e = sub.add_parser('compare')
    for arg in ('manifest', 'baseline', 'candidate', 'observations'):
        e.add_argument(arg)
    e.add_argument('--split', choices=['development','validation'], default='validation')
    e.add_argument('--min-tasks', type=int, default=20)
    sm = sub.add_parser('smoke-probes')
    sm.add_argument('--journal', required=True)
    sm.add_argument('--run-id', required=True)
    j = sub.add_parser('inspect-journal')
    j.add_argument('journal')
    for command in ('profile','propose'):
        q=sub.add_parser(command)
        q.add_argument('journal')
        q.add_argument('policy')
        q.add_argument('--model-revision',required=True)
    r=sub.add_parser('import-repository-dataset')
    for arg in ('dataset','provenance','splits'): r.add_argument(arg)
    r=sub.add_parser('repository-task')
    r.add_argument('manifest'); r.add_argument('instance_id')
    r=sub.add_parser('export-repository-predictions')
    for arg in ('manifest','predictions','output'): r.add_argument(arg)
    r.add_argument('--split',choices=['development','validation'],required=True); r.add_argument('--model',required=True)
    r=sub.add_parser('plan-repository-evaluation')
    for arg in ('manifest','receipt','predictions','dataset'): r.add_argument(arg)
    r.add_argument('--run-id',required=True); r.add_argument('--workers',type=int,default=1)
    r=sub.add_parser('import-repository-reports')
    for arg in ('manifest','receipt','predictions','dataset','logs_root'): r.add_argument(arg)
    r.add_argument('--run-id',required=True)
    r=sub.add_parser('evaluate-repository-patch')
    r.add_argument('patch'); r.add_argument('--image-id',required=True); r.add_argument('--allow-path',action='append',required=True); r.add_argument('--timeout',type=int,default=60)
    register_manual_commands(sub)
    try:
        args = p.parse_args(argv)
        if args.command.startswith('manual-'):
            out = run_manual(args)
        elif args.command == 'import-repository-dataset':
            from .repository import import_swebench
            out=import_swebench(args.dataset,read_json(args.provenance),read_json(args.splits))
        elif args.command == 'repository-task':
            from .repository import agent_task
            out=agent_task(read_json(args.manifest),args.instance_id)
        elif args.command == 'export-repository-predictions':
            from .repository import export_predictions
            out=export_predictions(read_json(args.manifest),read_json(args.predictions),args.output,split=args.split,model=args.model)
        elif args.command == 'plan-repository-evaluation':
            from .repository import evaluation_plan
            out=evaluation_plan(read_json(args.manifest),read_json(args.receipt),args.predictions,dataset_path=args.dataset,run_id=args.run_id,workers=args.workers)
        elif args.command == 'import-repository-reports':
            from .repository import import_reports
            out=import_reports(read_json(args.manifest),read_json(args.receipt),args.predictions,args.dataset,args.logs_root,run_id=args.run_id)
        elif args.command == 'evaluate-repository-patch':
            from pathlib import Path
            from .repository import MAX_PATCH, require
            from .worker import evaluate_patch
            require(Path(args.patch).stat().st_size<=MAX_PATCH,'patch exceeds limit')
            out=evaluate_patch(image_id=args.image_id,patch=Path(args.patch).read_text(encoding='utf-8'),allowed=args.allow_path,timeout=args.timeout)
        elif args.command == 'smoke-probes':
            from .runner import Journal, smoke
            out = smoke(Journal(args.journal), args.run_id)
        elif args.command == 'inspect-journal':
            from .runner import Journal
            out = Journal(args.journal).records()
        elif args.command in ('profile','propose'):
            from .intelligence import profile, propose
            from .runner import Journal
            policy=Policy.parse(read_json(args.policy))
            rows=Journal(args.journal).records()
            out=profile(rows,model_revision=args.model_revision,policy_digest=policy.fingerprint) if args.command=='profile' else propose(rows,policy,model_revision=args.model_revision)
        elif args.command == 'validate-manifest':
            m = Manifest.parse(read_json(args.manifest))
            out = {'manifest_digest': m.fingerprint, 'tasks': len(m.tasks), 'evidence_kind': m.evidence_kind}
        elif args.command == 'render-policy':
            policy = Policy.parse(read_json(args.policy))
            out = {'policy_digest': policy.fingerprint, 'instructions': policy.render()}
        else:
            m = Manifest.parse(read_json(args.manifest))
            a, b = (Arm.parse(read_json(f)) for f in (args.baseline, args.candidate))
            raw = read_json(args.observations)
            if not isinstance(raw, list):
                raise ValueError('observations must be an array')
            out = evaluate(m, a, b, [Observation.parse(x) for x in raw], split=args.split, min_tasks=args.min_tasks)
            out['report_digest'] = digest(out)
        print(json.dumps(out, indent=2, allow_nan=False))
        return 0
    except (ValueError, TypeError, OSError, KeyError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
