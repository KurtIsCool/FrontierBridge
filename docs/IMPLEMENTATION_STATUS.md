# Implementation checkpoint

## Delivered
- Preserved original approved blueprint and paired gate.
- Dependency-free task manifest, arm, policy, observation and report schemas.
- Repository-family split check and deterministic content fingerprints.
- Allowlisted human-authored intervention rendering (not automatic skill learning).
- Imported paired comparisons, conservative failure accounting and exploratory gate.
- In-memory thread-safe reservation and reconciliation with halt on overrun.
- CLI, fixture examples, local tests, CI workflow configuration.

## Not delivered / phase exit blockers
P1 is **not complete**. No real benchmark downloaded, isolated agent execution, signed evaluator, live model integration, real cost metering or pinned Harbor/Mini-SWE-Agent integration. No credentials or authorized API spend were established. The fixture report is not evidence of capability uplift. P2–P6 remain pending. No claims of performance, repository novelty, external licensing clearance, or production security.

Next implementation priority: choose a licensed small Python task subset, pin repo commits/evaluator images, integrate an independent isolated runner, verify external evaluator provenance, and add a provider adapter with durable budgets. Run an authorized capped pilot before optimizing policies. Establish cluster-aware inference before any certification or held-out evaluation. Do not use protected model reasoning or restricted training outputs. Recheck upstream versions and terms before integrating.

## Design decisions
The initial CLI imports observations instead of executing arbitrary benchmark or model-generated code. It uses Python standard library only. Exploratory reports are always marked uncertified. No hidden teacher calls. No network usage or publication. The CI workflow uses major-version action tags; pin commit SHAs before production release. No license grant included pending review.

## v0.2 checkpoint (supersedes v0.1 status where applicable)

Delivered: SQLite budget ledger, metered provider protocol, optional injected Responses SDK adapter (fake SDK test only), bounded arithmetic expression evaluator, six original small development probes, evidence-linked behavioral labels, persistent digest-checked experiment journal, CLI smoke test and an end-to-end injected-provider integration test. These are local components, not the full P1 benchmark system. The prior manifest, policy and exploratory gate interfaces are preserved.

Design decision: Docker and Podman were unavailable in the execution environment. Rather than run arbitrary generated code on the host, the checkpoint uses a deliberately limited expression interpreter. The original probes are not a representative SWE benchmark, do not support multi-file edits, and cannot validate Sol/Astra performance. No benchmark corpus, live account, API keys, spend authorization, official evaluator signatures, full agent sandbox, or external licensing audit was established. Mini-SWE-Agent and Harbor were reviewed at the documentation level only; neither is installed or pinned. The optional SDK adapter has not been tested against the live endpoint, and local budget reservations cannot guarantee actual provider billing. Journal digests are not signatures. Failure labels describe observable test failures, not hidden reasoning. No sealed evaluation, automatic optimization, certified promotion, or adaptive runtime.

Next: pin and review the upstream dependencies and authorized dataset subset, configure an isolated Linux worker, integrate the official benchmark harness and actual agent adapter, verify independent evaluator provenance, validate pricing and provider compatibility, then run an explicitly authorized capped pilot. Add cluster-aware statistics and cross-repository validation before claiming improvement.

Upstream documentation consulted:
- https://github.com/SWE-agent/mini-swe-agent/blob/main/docs/quickstart.md
- https://github.com/SWE-agent/mini-swe-agent/blob/main/src/minisweagent/environments/docker.py
- https://platform.openai.com/pricing/
- https://platform.openai.com/docs/api-reference/responses/create

## v0.3 checkpoint

Delivered: model-and-policy-specific profiles of public probe failures, validated per-case labels, distinct-task support counts, deterministic single-skill candidate proposals with evidence run IDs, seeded paired schedules, conservative full-schedule budget preflight, replay rejection, and metered injected-provider execution. Added an exploratory whole-repository-cluster sign-flip test and standalone Holm correction. The imported comparison report now includes the cluster statistic; the original gate remains exploratory and cannot certify. Fixed SQLite journal connection cleanup. The demo uses a scripted provider that selects hand-authored corrections based on the prompt, not a model, so the difference in passes is deliberately constructed. 77 local tests pass.

Scope decisions: rule-based search over existing allowlisted policies rather than unconstrained generated skills; six original public probes rather than unlicensed or unreviewed downloaded tasks; no execution of external code. The cluster test assumes independent exchangeable cluster signs, provides no confidence interval, and is limited to 200 clusters/10,000 tasks. Holm correction is a utility, not an integrated multi-candidate selection engine. The scheduler is single-operator, aborts on failure, and does not yet resume partial experiments or atomically reserve the entire schedule. Cost accounting is local. Evidence records are not signed. No live API calls, external benchmark runs, pinned upstream integration, sealed evaluation, certified registry, autonomous optimization loop, or live runtime deployment. P1 and P2 remain incomplete. No publication or license grant.

Next: isolated repository-worker integration, license-checked dataset ingestion, trusted evaluator verification, preregistered multi-candidate validation, confidence intervals and power analysis. Real model experiments require independently verified provider compatibility, billing and explicit spend authorization.

## v0.4 repository infrastructure checkpoint

- SWE-bench public-field importer with explicit provenance and split map: implemented, synthetic schema tests only.
- Prediction JSONL export, external harness plan, result import: implemented, local contract tests; upstream harness not installed/run.
- Dedicated restricted Docker evaluator: implemented, local command/limit tests; actual Docker unavailable and manual CI workflow unexecuted.
- Real repository regression: local trusted v0.3 ledger snapshot original and incomplete repair failed 1/3 checks; corrected repair passed 3/3; production fix applied.
- 108 local tests passed. No live model calls, paid API expenditure, downloaded external benchmark data, remote CI execution, independent evaluator attestation or capability certification.
- Harbor and Mini-SWE-Agent integration deferred. Apache-2.0 license remains proposed pending review.
