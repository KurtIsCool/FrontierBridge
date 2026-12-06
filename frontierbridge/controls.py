"""Independent evaluator control suite. No oracle data returned to agent."""
import json
from collections.abc import Mapping
from pathlib import Path
from typing import TypedDict

from .private_storage import create_private_directory
from .repository import (
    EvaluationReport, evaluation_plan, export_predictions, load_rows, require, sha, validate_patch,
)
from .lab import valid_id


def prepare_controls(manifest, dataset, wrong_patches, directory, *, prefix):
    require(valid_id(prefix), 'invalid run prefix')
    require(sha(Path(dataset).read_bytes()) == manifest['source_sha256'], 'dataset mismatch')
    ids={t['instance_id'] for t in manifest['tasks'] if t['split']=='development'}
    require(ids and len(ids)<=5 and set(wrong_patches)==ids,'control set must cover 1–5 development tasks')
    gold={r['instance_id']:r['patch'] for r in load_rows(dataset) if r['instance_id'] in ids}
    require(set(gold)==ids,'missing gold controls')
    for i in ids:
        validate_patch(gold[i]); validate_patch(wrong_patches[i]); require(gold[i]!=wrong_patches[i],'wrong control equals gold')
    directory = Path(directory)
    create_private_directory(directory)
    plans={}
    for label, patches in [('gold',gold),('wrong',wrong_patches),('empty',{i:'' for i in ids})]:
        dest=directory/f'{label}.jsonl'
        rec=export_predictions(manifest,patches,dest,split='development',model=label)
        dest.chmod(0o600)
        plan=evaluation_plan(manifest,rec,dest,dataset_path=dataset,run_id=f'{prefix}-{label}')
        (directory/f'{label}.receipt.json').write_text(json.dumps(rec,indent=2))
        plans[label]=plan
    (directory/'plans.json').write_text(json.dumps(plans,indent=2))
    return plans


class ControlSummary(TypedDict):
    passed: bool
    instances: int
    statuses: dict[str, dict[str, str]]
    certified: bool
    warning: str


def control_verdict(reports: Mapping[str, EvaluationReport]) -> ControlSummary:
    require(set(reports)=={'gold','wrong','empty'},'missing control arm')
    expected={'gold':{'resolved'},'wrong':{'unresolved'},'empty':{'empty_patch'}}
    groups={}
    for label, report in reports.items():
        require(report.get('kind')=='external_report_import' and report.get('certified') is False,'unexpected report kind')
        records=report['records']; require(records and len({x['instance_id'] for x in records})==len(records),'empty or duplicate controls')
        groups[label]={x['instance_id']:x['status'] for x in records}
    require(set(groups['gold'])==set(groups['wrong'])==set(groups['empty']),'control instance mismatch')
    passed=all(status in expected[label] for label, group in groups.items() for status in group.values())
    return {'passed':passed,'instances':len(groups['gold']),'statuses':groups,'certified':False,'warning':'Control results alone do not authenticate the evaluator or establish uplift.'}
