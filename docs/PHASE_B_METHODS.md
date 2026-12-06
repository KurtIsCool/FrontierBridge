# Phase B architecture and evaluation protocol

This is a protocol draft. Freeze the exact models, revisions, task IDs, budgets,
analysis code, and stopping rules in a dated preregistration before collecting
live outcomes. The local result is in the [implementation report](../FINAL_IMPLEMENTATION_REPORT.md).

## Evidence path

| Stage | Component | Evidence and access |
| --- | --- | --- |
| Prepare data | `acquisition`, `repository` | Evaluator retains the raw pinned dataset and provenance. Only reviewed issue text, task ID, repository, and base commit reach the agent. Development, validation, and sealed splits use disjoint repository families. |
| Prepare controls | `controls`, `repository.evaluation_plan` | Evaluator retains the gold, incorrect, and empty prediction files and the plans created before execution. Each plan binds the data, task manifest, revision, and prediction file. |
| Execute | `official`, `mini_bridge` | Reviewer-managed Linux workers. The agent sees its issue and pre-fix checkout. The evaluator receives the candidate patch and retains hidden tests and raw logs. The official upstream executor and optional dependencies require pinned, tested versions. |
| Verify | `repository.import_reports`, `attestation`, `control_evidence` | The signer binds the verdict and evidence digests to the exact run and plan. The verifier uses independently held material to verify the signature and compare patch hashes. |
| Analyze | `lab`, `cluster`, `gate` | The current routines are exploratory. Confirmatory intervals, final sample sizing, certification, and a validated release registry are pending. |

Keep the public manifest separate from evaluator data. Review upstream image layers
and Git objects for tests and post-fix history. Use only selected tasks whose
licenses and execution requirements have been verified. Record selection and
exclusion before any scoring. The public Lite dev slice is an infrastructure
smoke set. It has public historical fixes and may be contaminated. Keep its
repository families out of the later study panels. See the [dataset plan](PHASE_A_DATASET.md)
and [evaluation runbook](V05_EXECUTION_GUIDE.md).

## Baseline arms after B1

| Arm | Model | Intervention |
| --- | --- | --- |
| A | Exact economical revision | Standard runtime and default effort |
| B | Same revision as A | Higher effort under its declared budget |
| C | Same revision as A | Frozen, human-written skills |
| D | Same revision as A | Frozen FrontierBridge policy selected on separate development data |
| E | Exact frontier revision | Standard runtime and default effort |
| F | Same revision as E | FrontierBridge policy under the same applicability rules as D |
| G | Economical revision and a declared frontier revision | Explicit escalation policy with all calls and overhead counted |

Pair arms on each task, pre-fix commit, isolated environment, and evaluator
revision. Counterbalance arm order using a recorded seed. Report equal-dollar and
equal-token comparisons separately and specify how each cap is enforced. Record
provider revision, turn count, displayed and billed tokens where available,
cache status, latency, retry count, API spend, and infrastructure cost. Log
retries as separate attempts. For the primary pass@1 analysis, keep unresolved
and infrastructure-error attempts in the denominator and show separate
infrastructure counts. Register a sensitivity analysis covering genuine
pre-execution infrastructure failures. Repetitions measure variability within
a task and do not create independent tasks.

## Outcomes and statistical design

- Primary comparison is D versus A using task-level independent evaluation of
  pass@1. Report matched success rates, absolute uplift, discordant pairs,
  uncertainty, and counts per repository family. Use frozen validation and
  sealed panels. Assess consistency by repository and model in the planned
  D–F comparisons and report a leave-one-family-out sensitivity check.
- Use repository-family resampling for the proposed interval when enough
  independent families are available, preserving pairings and repetitions
  within each family. Simulate the planned estimator under plausible cluster
  sizes and dependence before settling on a confidence interval with a small
  number of families. The existing cluster sign-flip calculation assumes
  exchangeable cluster signs and does not produce a confidence interval.
  [Cluster inference reference](https://facultysites.dss.ucdavis.edu/research/Cameron_Miller_JHR_2015_February.pdf)
- Keep a preregistered family of secondary comparisons for Holm adjustment.
  Evaluate diagnosis, context retrieval, verification, and budget controls in
  separate ablations. Keep the sealed outcomes outside candidate selection.
- Estimate matched-pair discordance and variation across families in a pilot.
  An independent-pair approximation illustrates scale. With 20% discordance,
  a five-percentage-point effect, a two-sided 5% error rate and 80% power,
  `(1.96 + 0.84)^2 × 0.20 / 0.05^2` gives about 628 paired tasks. This is a
  planning illustration with assumed inputs. Size the real experiment with
  pilot estimates, cluster simulation, and authorized spending.
- Gap closure is `(D − A) / (E − A)` only when `E − A` is positive. Report
  absolute uplift alongside the ratio, and report the ratio as unstable when
  the denominator is near zero. Cost per solved task is all measured spend
  divided by verified successes and is undefined with zero verified successes.
  Record the volume assumption when amortizing development costs.
- Use reviewer-scored observable traces for diagnostic hypotheses. Distinguish
  observed events, such as an omitted verification command, from interpretations
  of why a model omitted it. Never collect private internal reasoning. Require
  a comparison under held-out data before accepting a proposed intervention.

## Security review and remaining verification

| Finding | Check or outcome |
| --- | --- |
| A patch that applied with a missing or blank log could be counted as a valid negative. | Import now requires substantive log bytes for a tested verdict. The signed control layer rejects missing or zero-byte test hashes. The evaluator must still inspect the log for actual test execution. |
| Report status alone does not establish which task or patch was scored. | Signed control verification matches exact task sets and per-task patch hashes, and requires distinct run IDs, a common pinned evaluator, and the same manifest and data across controls. |
| Unsigned or status-only control checks could return a successful process exit for wrong outcomes. | Both CLI paths now return failure on negative control verdicts. The signed path additionally checks the trusted plan and key. |
| A Windows fixture directory inside the source checkout led Git to skip patch paths. | The host-only runner sets its Git discovery boundary to its fresh arm directory. It checks the exact named assertion and requires no errors or skips. |
| Upstream empty submissions are skipped before scoring. | Treat the empty record as an accounting control. Verify an unchanged checkout separately to show that tests fail on the original bug. [Upstream evaluator source](https://github.com/SWE-bench/SWE-bench/blob/main/swebench/harness/run_evaluation.py) |
| Signing keys, hidden tests and reports remain sensitive. | Use independently controlled key custody and evaluator storage. Signatures establish origin and integrity under that trust. Visibility and content assurance still depend on the worker, logs, and reviewer. |
| Isolation, dependency vulnerabilities, contamination, latency, and cost still require external measurement. | Windows has no verified Docker worker. The current dependency lock covers Windows development. Complete source review, Linux lock, vulnerability audit, sandbox controls, and worker reproducibility before external execution. |

Treat issue text, repository content, tool output, and retrieved skills as
untrusted inputs. Keep authorization at the tool boundary, keep worker privileges
minimal, and require independent review of anything that changes execution
permissions. Record versioned skill provenance and rollback instructions before
a registry release. [OWASP Agentic Applications guidance](https://genai.owasp.org/top-10-for-agentic-applications-2026/)
