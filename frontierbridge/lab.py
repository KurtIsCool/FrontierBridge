"""Offline experiment manifests and evaluation imports. Never executes supplied code."""
from __future__ import annotations
import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from .gate import Result, compare

HASH = re.compile(r'[0-9a-f]{64}\Z')
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z')
SPLITS = {'development', 'validation', 'sealed'}
INTERVENTIONS = {
    'reproduce_first': 'Reproduce the reported failure before proposing a change.',
    'acceptance_criteria': 'List observable acceptance criteria and verify each one.',
    'dependency_map': 'Inspect relevant callers and dependencies before editing.',
    'bounded_retries': 'After a failed attempt, change strategy rather than repeat it.',
    'regression_checks': 'Run applicable independent regression checks before completion.',
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()

def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()

def read_json(path):
    def pairs(items):
        out = {}
        for k, v in items:
            require(k not in out, f'duplicate JSON key: {k}')
            out[k] = v
        return out
    def bad_constant(value):
        raise ValueError(f'invalid JSON constant: {value}')
    return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=pairs, parse_constant=bad_constant)

def fields(obj, names):
    require(isinstance(obj, dict) and set(obj) == set(names.split()), f'expected fields: {names}')

def valid_id(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None

def valid_hash(value):
    return isinstance(value, str) and HASH.fullmatch(value) is not None

def nonempty(value):
    return isinstance(value, str) and bool(value.strip())

def number(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0

@dataclass(frozen=True)
class Task:
    task_id: str
    repository_family: str
    split: str
    revision: str
    evaluator_digest: str
    dataset_license: str
    source: str

    @classmethod
    def parse(cls, obj):
        fields(obj, 'task_id repository_family split revision evaluator_digest dataset_license source')
        t = cls(**obj)
        require(valid_id(t.task_id) and valid_id(t.repository_family), 'invalid task/family ID')
        require(t.split in SPLITS and valid_hash(t.evaluator_digest), 'invalid split/evaluator digest')
        require(all(nonempty(x) for x in (t.revision, t.dataset_license, t.source)), 'missing provenance')
        return t

@dataclass(frozen=True)
class Manifest:
    tasks: tuple[Task, ...]
    evidence_kind: str

    @classmethod
    def parse(cls, obj):
        fields(obj, 'schema_version evidence_kind tasks')
        require(type(obj['schema_version']) is int and obj['schema_version'] == 1, 'unsupported schema')
        require(obj['evidence_kind'] in ('synthetic_fixture', 'external_import'), 'unknown evidence kind')
        require(isinstance(obj['tasks'], list) and obj['tasks'], 'empty tasks')
        tasks = tuple(Task.parse(t) for t in obj['tasks'])
        require(len({t.task_id for t in tasks}) == len(tasks), 'duplicate task ID')
        families = {}
        for t in tasks:
            require(families.setdefault(t.repository_family, t.split) == t.split, 'repository family split leakage')
        return cls(tasks, obj['evidence_kind'])

    def to_dict(self):
        return {'schema_version': 1, 'evidence_kind': self.evidence_kind, 'tasks': [asdict(t) for t in self.tasks]}

    @property
    def fingerprint(self):
        return digest(self.to_dict())

@dataclass(frozen=True)
class Policy:
    policy_id: str
    interventions: tuple[str, ...]

    @classmethod
    def parse(cls, obj):
        fields(obj, 'policy_id interventions')
        require(valid_id(obj['policy_id']), 'invalid policy ID')
        v = obj['interventions']
        require(isinstance(v, list) and all(isinstance(i, str) and i in INTERVENTIONS for i in v), 'unsupported intervention')
        require(len(set(v)) == len(v), 'duplicate intervention')
        return cls(obj['policy_id'], tuple(v))

    @property
    def fingerprint(self):
        return digest(asdict(self))

    def render(self):
        return '\n'.join('- ' + INTERVENTIONS[i] for i in self.interventions)

@dataclass(frozen=True)
class Arm:
    arm_id: str
    model_revision: str
    scaffold_digest: str
    policy_digest: str
    budget_usd: float

    @classmethod
    def parse(cls, obj):
        fields(obj, 'arm_id model_revision scaffold_digest policy_digest budget_usd')
        a = cls(**obj)
        require(valid_id(a.arm_id) and nonempty(a.model_revision), 'invalid arm identity')
        require(valid_hash(a.scaffold_digest) and valid_hash(a.policy_digest), 'invalid arm hash')
        require(number(a.budget_usd) and a.budget_usd > 0, 'invalid budget')
        return a

@dataclass(frozen=True)
class Observation:
    task_id: str
    arm_id: str
    status: str
    cost_usd: float
    elapsed_seconds: float
    critical_violation: bool
    evaluator_digest: str
    artifact_digest: str

    @classmethod
    def parse(cls, obj):
        fields(obj, 'task_id arm_id status cost_usd elapsed_seconds critical_violation evaluator_digest artifact_digest')
        r = cls(**obj)
        require(valid_id(r.task_id) and valid_id(r.arm_id), 'invalid observation ID')
        require(r.status in ('pass', 'fail', 'timeout', 'infra_error'), 'invalid status')
        require(number(r.cost_usd) and number(r.elapsed_seconds), 'invalid usage')
        require(type(r.critical_violation) is bool, 'invalid violation flag')
        require(valid_hash(r.evaluator_digest) and valid_hash(r.artifact_digest), 'invalid evidence hash')
        return r


def evaluate(manifest, baseline, candidate, records, *, split='validation', min_tasks=20):
    """Exploratory report only. Import digests are not signatures or proof of execution."""
    require(split in ('development', 'validation'), 'sealed data excluded from exploratory evaluation')
    require(baseline.arm_id != candidate.arm_id, 'identical arm IDs')
    require(baseline.model_revision == candidate.model_revision, 'intervention comparison requires same model')
    require(baseline.scaffold_digest == candidate.scaffold_digest, 'scaffold mismatch')
    require(baseline.budget_usd == candidate.budget_usd, 'unequal budgets')
    require(baseline.policy_digest != candidate.policy_digest, 'identical policies')
    tasks = {t.task_id: t for t in manifest.tasks if t.split == split}
    require(bool(tasks), 'empty split')
    arms = {a.arm_id: a for a in (baseline, candidate)}
    rows = {}
    for r in records:
        require(r.task_id in tasks and r.arm_id in arms, 'unexpected task/arm')
        require((r.task_id, r.arm_id) not in rows, 'duplicate observation')
        require(r.evaluator_digest == tasks[r.task_id].evaluator_digest, 'evaluator mismatch')
        require(r.cost_usd <= arms[r.arm_id].budget_usd, 'reported cost exceeds task budget')
        rows[r.task_id, r.arm_id] = r
    require(set(rows) == {(t, a) for t in tasks for a in arms}, 'missing paired observations')
    def select(a):
        return [rows[t, a.arm_id] for t in sorted(tasks)]
    a, b = select(baseline), select(candidate)
    def to_result(r):
        return Result(r.task_id, r.status == 'pass' and not r.critical_violation, r.cost_usd, r.critical_violation)
    decision = compare(map(to_result, a), map(to_result, b), min_tasks=min_tasks)
    def metrics(rs):
        successes = sum(r.status == 'pass' and not r.critical_violation for r in rs)
        cost = sum(r.cost_usd for r in rs)
        return {'tasks': len(rs), 'successes': successes, 'success_rate': successes / len(rs),
                'cost_usd': cost, 'cost_per_success': cost / successes if successes else None,
                'elapsed_seconds': sum(r.elapsed_seconds for r in rs),
                'infra_errors': sum(r.status == 'infra_error' for r in rs),
                'timeouts': sum(r.status == 'timeout' for r in rs),
                'critical_violations': sum(r.critical_violation for r in rs)}
    from .cluster import cluster_test
    cluster_report = cluster_test((t, tasks[t].repository_family, rows[t,baseline.arm_id].status == 'pass' and not rows[t,baseline.arm_id].critical_violation, rows[t,candidate.arm_id].status == 'pass' and not rows[t,candidate.arm_id].critical_violation) for t in sorted(tasks))
    clusters = len({t.repository_family for t in tasks.values()})
    reasons = list(decision.reasons)
    if any(r.status == 'infra_error' for r in a+b):
        reasons.append('unresolved infrastructure errors')
    if any(r.critical_violation for r in a+b):
        reasons.append('critical violation in comparison')
    # Conservative: imported outcomes lack independently verified signatures.
    return {'schema_version': 1, 'manifest_digest': manifest.fingerprint,
            'evidence_kind': manifest.evidence_kind, 'split': split,
            'baseline': asdict(baseline), 'candidate': asdict(candidate),
            'observations_digest': digest([asdict(rows[k]) for k in sorted(rows)]),
            'baseline_metrics': metrics(a), 'candidate_metrics': metrics(b),
            'repository_families': clusters, 'cluster_exploratory': cluster_report, 'uplift': decision.uplift,
            'exploratory_p_value': decision.p_value,
            'exploratory_gate_passed': not reasons, 'reasons': reasons,
            'certified': False,
            'certification_blockers': ['external evaluator authenticity not verified', 'cluster-aware confirmatory evaluation not implemented', 'sealed evaluation not implemented'],
            'warning': 'Exploratory independent-pair test; repository clustering may invalidate inference. No performance claim or deployment authorization.'}
