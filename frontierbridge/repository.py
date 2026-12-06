"""Repository benchmark data boundary and SWE-bench interoperability.
No network, host code execution, or capability certification in this module.
"""
from __future__ import annotations
import hashlib
import json
import re
from pathlib import Path
from typing import NotRequired, TypedDict
from .lab import require, valid_id, valid_hash, digest, fields, read_json

COMMIT = re.compile(r'[0-9a-f]{40}\Z')
REPO = re.compile(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z')
MAX_PATCH = 256_000
MAX_DATASET = 100_000_000


class EvaluationRecord(TypedDict):
    instance_id: str
    patch_sha256: str
    status: str
    report_sha256: str | None
    test_output_sha256: str | None


class EvaluationReport(TypedDict):
    kind: str
    plan_digest: str
    records: list[EvaluationRecord]
    certified: bool
    warning: NotRequired[str]

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def load_rows(path):
    path = Path(path)
    require(path.stat().st_size <= MAX_DATASET, 'dataset exceeds local import limit')
    rows = read_json(path)
    require(isinstance(rows,list) and 0 < len(rows) <= 10000, 'expected nonempty JSON dataset array')
    return rows

def import_swebench(path, provenance, splits):
    """Only allowlisted public task fields cross into agent-facing records.
    License/source are operator attestations, not automatically verified rights.
    Repository families must be supplied explicitly to account for forks.
    """
    fields(provenance, 'dataset_id dataset_revision dataset_license source_url evaluator_revision')
    require(all(isinstance(v,str) and v.strip() for v in provenance.values()), 'missing provenance')
    require(COMMIT.fullmatch(provenance['dataset_revision']) and COMMIT.fullmatch(provenance['evaluator_revision']), 'pin dataset and evaluator to full commit SHA')
    require(provenance['source_url'].startswith('https://'), 'source URL must be HTTPS')
    require(isinstance(splits,dict) and splits, 'explicit repository split map required')
    tasks=[]; seen=set(); families={}; repositories={}
    for row in load_rows(path):
        require(isinstance(row,dict), 'invalid dataset row')
        iid,repo,rev,issue=(row.get(k) for k in ('instance_id','repo','base_commit','problem_statement'))
        require(valid_id(iid) and iid not in seen,'invalid or duplicate instance ID')
        require(isinstance(repo,str) and REPO.fullmatch(repo) and all(p not in ('.','..') for p in repo.split('/')), 'invalid repo')
        require(isinstance(rev,str) and COMMIT.fullmatch(rev), 'invalid base commit')
        require(isinstance(issue,str) and 0 < len(issue) <= 100000 and issue.strip(), 'invalid issue')
        rule=splits.get(repo)
        fields(rule,'family split repository_license')
        require(valid_id(rule['family']) and rule['split'] in ('development','validation','sealed'), 'invalid family/split')
        require(isinstance(rule['repository_license'],str) and rule['repository_license'].strip(), 'repository license review required')
        require(families.setdefault(rule['family'].lower(),rule['split'])==rule['split'],'repository family split leakage')
        require(repositories.setdefault(repo.lower(),(rule['family'].lower(),rule['split']))==(rule['family'].lower(),rule['split']), 'case-variant repository leakage')
        seen.add(iid)
        tasks.append(dict(instance_id=iid,repo=repo,base_commit=rev,problem_statement=issue if rule['split']!='sealed' else None,**rule))
    return dict(schema_version=1,kind='swebench_public_tasks',provenance=provenance,source_sha256=sha(Path(path).read_bytes()),tasks=tasks,certified=False)

def validate_public_manifest(m):
    fields(m,'schema_version kind provenance source_sha256 tasks certified')
    require(m['schema_version']==1 and m['kind']=='swebench_public_tasks' and m['certified'] is False and valid_hash(m['source_sha256']),'invalid public manifest')
    fields(m['provenance'],'dataset_id dataset_revision dataset_license source_url evaluator_revision')
    require(all(isinstance(v,str) and v.strip() for v in m['provenance'].values()),'invalid provenance')
    require(all(COMMIT.fullmatch(m['provenance'][k]) for k in ('dataset_revision','evaluator_revision')),'unpinned provenance')
    require(isinstance(m['tasks'],list) and 0<len(m['tasks'])<=10000,'invalid tasks')
    ids=set(); families={}; repos={}
    for t in m['tasks']:
        fields(t,'instance_id repo base_commit problem_statement family split repository_license')
        require(valid_id(t['instance_id']) and t['instance_id'] not in ids,'duplicate/invalid instance')
        require(isinstance(t['repo'],str) and REPO.fullmatch(t['repo']) and all(p not in ('.','..') for p in t['repo'].split('/')),'invalid repo')
        require(isinstance(t['base_commit'],str) and COMMIT.fullmatch(t['base_commit']),'invalid revision')
        require(valid_id(t['family']) and t['split'] in ('development','validation','sealed'),'invalid family/split')
        require(isinstance(t['repository_license'],str) and t['repository_license'].strip(),'missing license')
        require(t['problem_statement'] is None if t['split']=='sealed' else isinstance(t['problem_statement'],str) and 0<len(t['problem_statement'])<=100000 and t['problem_statement'].strip(),'invalid issue or exposed sealed statement')
        require(families.setdefault(t['family'].lower(),t['split'])==t['split'],'family split leakage')
        require(repos.setdefault(t['repo'].lower(),(t['family'].lower(),t['split']))==(t['family'].lower(),t['split']),'repository split leakage')
        ids.add(t['instance_id'])
    return m

def agent_task(manifest, instance_id):
    validate_public_manifest(manifest)
    matches=[t for t in manifest['tasks'] if t['instance_id']==instance_id]
    require(len(matches)==1,'unknown task')
    t=matches[0]; require(t['split']!='sealed','sealed task not available to development agent')
    return {k:t[k] for k in ('instance_id','repo','base_commit','problem_statement')}

def validate_patch(patch, *, allow_empty=False):
    require(isinstance(patch,str) and '\x00' not in patch and '\r' not in patch,'invalid patch text')
    require(len(patch.encode('utf-8'))<=MAX_PATCH,'patch exceeds limit')
    require((allow_empty and patch=='') or patch.startswith('diff --git '),'expected git unified diff')
    return patch

def export_predictions(manifest, predictions, output, *, split, model):
    """Official SWE-bench JSONL interchange; no evaluator or agent execution."""
    validate_public_manifest(manifest)
    require(split in ('development','validation'),'sealed export disabled')
    require(valid_id(model),'invalid model label')
    require(isinstance(predictions,dict),'expected instance-to-patch mapping')
    expected={t['instance_id'] for t in manifest['tasks'] if t['split']==split}
    require(expected and set(predictions)==expected,'predictions must cover selected split exactly, including explicit empty patches')
    rows=[dict(instance_id=i,model_name_or_path=model,model_patch=validate_patch(predictions[i],allow_empty=True)) for i in sorted(expected)]
    payload=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows).encode()
    with Path(output).open('xb') as f: f.write(payload)
    return dict(kind='swebench_prediction_export',manifest_digest=digest(manifest),prediction_sha256=sha(payload),instances=len(rows),split=split,model=model,certified=False)

def evaluation_plan(manifest, receipt, prediction_path, *, dataset_path, run_id, workers=1):
    """Create reproducible operator command, never execute third-party harness here."""
    validate_public_manifest(manifest)
    fields(receipt,'kind manifest_digest prediction_sha256 instances split model certified')
    require(receipt['kind']=='swebench_prediction_export' and receipt['certified'] is False and receipt['manifest_digest']==digest(manifest),'receipt mismatch')
    require(receipt['split'] in ('development','validation') and valid_id(receipt['model']),'invalid receipt')
    require(valid_id(run_id) and type(workers) is int and 1<=workers<=8,'invalid run settings')
    require(sha(Path(dataset_path).read_bytes())==manifest['source_sha256'],'private dataset differs from imported bytes')
    payload=Path(prediction_path).read_bytes(); require(sha(payload)==receipt['prediction_sha256'],'prediction bytes changed')
    rows=[json.loads(l) for l in payload.decode().splitlines()]
    ids={t['instance_id'] for t in manifest['tasks'] if t['split']==receipt['split']}
    require(len(rows)==receipt['instances']==len(ids),'prediction count mismatch')
    require({r.get('instance_id') for r in rows}==ids,'prediction set mismatch')
    for r in rows:
        fields(r,'instance_id model_name_or_path model_patch'); require(r['model_name_or_path']==receipt['model'],'model label mismatch'); validate_patch(r['model_patch'],allow_empty=True)
    # The underlying dataset contains oracle fields; keep it out of the agent's workspace.
    command=['python','-m','swebench.harness.run_evaluation','--dataset_name',str(Path(dataset_path).resolve()),'--predictions_path',str(Path(prediction_path).resolve()),'--instance_ids',*sorted(ids),'--max_workers',str(workers),'--run_id',run_id]
    return dict(kind='external_evaluator_plan',argv=command,manifest_digest=digest(manifest),prediction_sha256=receipt['prediction_sha256'],dataset_sha256=manifest['source_sha256'],run_id=run_id,evaluator_revision=manifest['provenance']['evaluator_revision'],certified=False,warning='Operator must use a fresh run ID, pinned harness and dedicated isolated worker; no results verified by this plan.')

def import_reports(
    manifest, receipt, predictions_path, dataset_path, logs_root, *, run_id,
) -> EvaluationReport:
    """Import external harness artifacts, never authenticate them or certify uplift.
    Missing nonempty-patch reports remain infrastructure errors; empty patches stay
    explicit non-successes. Reject positive verdicts without patch/log evidence.
    """
    plan=evaluation_plan(manifest,receipt,predictions_path,dataset_path=dataset_path,run_id=run_id)
    base = Path(logs_root) / run_id / receipt["model"]
    records: list[EvaluationRecord] = []
    for line in Path(predictions_path).read_text(encoding='utf-8').splitlines():
        pred=json.loads(line); iid=pred['instance_id']; directory=base/iid
        report=directory/'report.json'; log=directory/'test_output.txt'; diff=directory/'patch.diff'
        patch_sha=sha(pred['model_patch'].encode())
        item: EvaluationRecord = {
            "instance_id": iid, "patch_sha256": patch_sha, "status": "missing_report",
            "report_sha256": None, "test_output_sha256": None,
        }
        if not pred['model_patch']:
            require(not report.exists(),'unexpected report for empty patch; stale run ID?')
            item['status']='empty_patch'
        elif report.is_file():
            require(report.stat().st_size<=5_000_000,'oversized report')
            r=read_json(report); require(isinstance(r,dict) and set(r)=={iid},'report identity mismatch')
            v=r[iid]; require(isinstance(v,dict) and all(type(v.get(k)) is bool for k in ('resolved','patch_successfully_applied')),'invalid report verdict')
            require(not v['resolved'] or (v['patch_successfully_applied'] and not v.get('infra_failure',False)),'inconsistent positive verdict')
            require(diff.is_file() and diff.stat().st_size<=MAX_PATCH+2,'missing or oversized evaluated patch')
            # Harness may add one trailing newline when writing the prediction.
            raw=diff.read_bytes(); expected=pred['model_patch'].encode()
            require(raw in (expected,expected+b'\n'),'evaluated patch differs from prediction')
            item['report_sha256']=sha(report.read_bytes())
            if log.is_file():
                require(log.stat().st_size<=32_000_000,'oversized test log')
                log_bytes = log.read_bytes()
                if log_bytes.strip():
                    item['test_output_sha256'] = sha(log_bytes)
            if v['resolved']:
                require(item['test_output_sha256'], 'missing test evidence for positive verdict')
                item['status']='resolved'
            elif v.get('infra_failure') is True: item['status']='infrastructure_error'
            elif v['patch_successfully_applied']: item['status']='unresolved' if item['test_output_sha256'] else 'infrastructure_error'
            else: item['status']='patch_not_applied'
        records.append(item)
    return {
        "kind": "external_report_import", "plan_digest": digest(plan), "records": records,
        "certified": False, "warning": "Unsigned artifact import. Authentication requires "
        "the independently retained evaluator key and plan.",
    }
