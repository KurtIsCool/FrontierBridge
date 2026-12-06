"""A deliberately small, fail-closed paired-evaluation prototype."""
from dataclasses import dataclass
from math import comb, isfinite

@dataclass(frozen=True)
class Result:
    task_id: str
    passed: bool
    cost_usd: float
    critical_violation: bool = False

@dataclass(frozen=True)
class Decision:
    accepted: bool
    uplift: float
    p_value: float
    baseline_cost_per_success: float
    candidate_cost_per_success: float
    reasons: tuple[str, ...]

def _index(rows):
    out = {}
    for r in rows:
        if not isinstance(r, Result) or not isinstance(r.task_id, str) or not r.task_id.strip() or r.task_id in out:
            raise ValueError('invalid or duplicate task ID')
        if type(r.passed) is not bool or type(r.critical_violation) is not bool or type(r.cost_usd) not in (float, int) or not isfinite(r.cost_usd) or r.cost_usd < 0:
            raise ValueError('invalid result')
        out[r.task_id] = r
    return out

def _cost(rows):
    successes = sum(r.passed for r in rows)
    return sum(r.cost_usd for r in rows) / successes if successes else float('inf')

def compare(baseline, candidate, *, min_tasks=20, min_uplift=.05, alpha=.05, max_cost_ratio=1.0):
    """One-sided exact paired sign test; independent tasks only. Validation gate, not certification."""
    if type(min_tasks) is not int or min_tasks < 1 or not all(isfinite(v) for v in (min_uplift, alpha, max_cost_ratio)) or not 0 <= min_uplift <= 1 or not 0 < alpha < 1 or max_cost_ratio <= 0:
        raise ValueError('invalid thresholds')
    a, b = _index(baseline), _index(candidate)
    if not a or a.keys() != b.keys():
        raise ValueError('nonempty identical task sets required')
    wins = sum(not a[k].passed and b[k].passed for k in a)
    losses = sum(a[k].passed and not b[k].passed for k in a)
    n = wins + losses
    p = sum(comb(n, k) for k in range(wins, n+1)) / 2**n if n else 1.0
    uplift = (wins - losses) / len(a)
    ca, cb = _cost(a.values()), _cost(b.values())
    reasons = []
    if len(a) < min_tasks: reasons.append('insufficient paired tasks')
    if uplift < min_uplift or p >= alpha: reasons.append('insufficient improvement evidence')
    if not isfinite(ca) or not isfinite(cb) or cb > ca * max_cost_ratio: reasons.append('cost gate failed or undefined')
    if any(r.critical_violation for r in b.values()): reasons.append('critical violation')
    return Decision(not reasons, uplift, p, ca, cb, tuple(reasons))
