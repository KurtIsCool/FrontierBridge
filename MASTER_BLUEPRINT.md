# FrontierBridge — Master Blueprint
Research baseline: 2026-12-06 | Proposed v0.1 design | No live model experiments completed

## Phase B1 checkpoint

Version 0.5.1 verifies signed control reports against independently retained plans
and exact patch hashes. The public, authored ledger regression passed its
expected correct and incorrect controls locally. Official benchmark execution,
an actual model-generated repair, and independent external reproduction remain
B1 exit conditions. The upstream harness skips genuinely empty submissions, so
that arm checks accounting. A separately executed untouched baseline is needed
to measure the verifier's behavior on the unchanged repository. See the
[implementation report](FINAL_IMPLEMENTATION_REPORT.md) and
[methodology draft](docs/PHASE_B_METHODS.md).

## 1. Mission and scope
Build an open-source, local-first evaluation and optimization toolkit for frozen-model coding agents. Improve independently verified task success under cost and latency constraints using external, declarative interventions. The research question is whether a fixed student model with a validated harness can narrow the gap to a stronger baseline on unseen tasks. Do not claim model equivalence, universal transfer, or internal reasoning extraction. FrontierBridge is a working name; trademark, package and domain availability are not established. Start with Python repository bug fixes; extend only after reproducible gains. No hosted model proxy, model training, unrestricted shell agent, or automatic public deployment in v0.1.

## 2. Research map and decisions
The sources below were reviewed through public paper text, abstracts, official project documentation and dataset descriptions; this is a literature/engineering review, not a reproduction or dependency security audit.

| Source | Decision |
|---|---|
| [AI4AI at Test-Time](https://arxiv.org/abs/2608.12307) | Test external scaffolds that offload deterministic work; its theory-of-mind experiments do not validate coding transfer. |
| [Teaching the Harness](https://arxiv.org/abs/2611.13144) | Model-specific profiles, evidence before intervention; compare against model-agnostic skills. Preprint. |
| [Meta-Harness](https://github.com/stanford-iris-lab/meta-harness) | Search harness configurations; start with bounded declarative components instead of arbitrary generated Python. |
| [GEPA](https://github.com/gepa-ai/gepa) / [ICLR paper](https://proceedings.iclr.cc/paper_files/paper/2026/hash/0e9e708b6f48e14fd0ac29e167413f76-Abstract-Conference.html) | Reflective candidate search and Pareto front; optional optimizer after the baseline is stable. |
| [gskill](https://gepa.dev/guides/gskill/) | Repository-specific skill selection; separate repo adaptation from cross-repo generalization. |
| [SkillOpt](https://github.com/microsoft/SkillOpt) | Bounded candidate edits, validation gates, rollback and offline improvement. |
| [Trace2Skill](https://github.com/Qwen-Applications/Trace2Skill) | Generalize observable execution lessons; strip task-specific solutions and sensitive content. |
| [AutoSaddler](https://autosaddler-projectpage.github.io/) | Classify failures and allow interventions beyond prompt changes. Strong overlap with proposed functionality. |
| [AFlow](https://proceedings.iclr.cc/paper_files/paper/2025/hash/5492ecbce4439401798dcd2c90be94cd-Abstract-Conference.html) | Optional constrained workflow search once simpler policies show value. |
| [Mini-SWE-Agent](https://github.com/swe-agent/mini-swe-agent) | Minimal comparative coding agent; use pinned version and identical execution environment. |
| [Harbor](https://github.com/harbor-framework/harbor) | Benchmark adapters and disposable environments; enforce additional isolation controls. |
| [Agent Skills specification](https://agentskills.io/specification) | Export portable SKILL.md artifacts, but keep provenance and validation metadata in separate manifests. |
| [OWASP Agentic Applications](https://genai.owasp.org/top-10-for-agentic-applications-2026/) | Threat model covering untrusted inputs, tools, supply chain, permissions, data, and persistence. |

Reported evidence: student-aware teaching reports 86.46% acceptance versus 81.04% agnostic and 75.00% no skills, across its primary four runs; gskill reports 55%→82% Jinja and 24%→93% Bleve in repository-specific experiments ([report](https://gepa.dev/blog/2026/02/18/automatically-learning-skills-for-coding-agents/)). AutoSaddler reports 46.9% versus 37.3% SWE-agent on its three-repository SWE-Bench Pro test panel. None is a FrontierBridge result or a Sol/Astra comparison. No novelty claim is justified by this review alone.

## 3. Product surfaces and users
Researcher: create reproducible experiments and compare interventions. Developer: use validated skill packs for a project with a compatible agent. Maintainer: inspect evidence, approve updates, roll back. Initial interface CLI + JSON/Markdown reports, not a web dashboard. Later optional local UI. Integrate with existing coding agents via adapters, not a replacement IDE. Distribution: Python package and source repo, with downloadable experiment manifests, not raw proprietary conversations.

## 4. Architecture and ownership boundaries
Offline lab: Task Registry → Baseline Runner → Event Recorder → Failure Classifier → Intervention Proposer → Experiment Scheduler → Independent Evaluator → Certification Gate → Registry.
Runtime: task fingerprint → verified compatible policy retrieval → budget and permission broker → agent adapter → sandbox → independent verification → evidence report. No live teacher needed in the student-only arm. Candidate proposer cannot modify evaluation code, release policy, permissions or benchmark labels. Evaluation service controls hidden tests and supplies only authorized feedback. Release registry is immutable, versioned, revocable. Human approval for publication, sensitive actions or changing trust boundaries. No self-rewriting privileged runtime.

### Module contracts
| Module | Input | Output / invariant |
|---|---|---|
| Task registry | dataset revision, repo base commit, task scope, image digest, evaluator revision | immutable TaskSpec; split and provenance required |
| Agent adapter | TaskSpec, allowed tools, budget, policy | normalized event stream, patch, usage; no hidden test access |
| Budget broker | price revision, limits, estimates | reservations before calls; hard cap, reconciled actual usage |
| Context manager | task, repo metadata, validated skills | bounded evidence snippets; no protected reasoning |
| Failure classifier | tool events, test summaries, patch metadata | multi-label diagnosis with evidence references and confidence |
| Intervention compiler | bounded spec and compatibility requirements | typed policy; reject unrecognized capabilities |
| Optimizer | dev feedback, allowed candidate space | candidate manifest; independent of held-out outcomes |
| Evaluator | patch, clean base image, sealed tests | signed result, pass/fail/infrastructure classification |
| Certification gate | paired outcomes, scope, policy | candidate decision and reasons; reject missing pairs |
| Registry | approved manifest and evidence | content-addressed versions, scope, revocation and rollback |
| Reporter | experiment manifest, outcomes, price metadata | rates, intervals, cost, limitations, failure counts |

## 5. Capability taxonomy and intervention library
Diagnostic labels are hypotheses, not facts about model internals. Record the triggering event and alternate explanations. Start with: specification misread; incomplete localization; context overload; premature patch; wrong invariant; insufficient edge coverage; missed regression; tool misuse; repetitive actions; budget exhaustion; environmental failure; incomplete final report. Candidate interventions: acceptance-criteria checklist; bounded symbol/file search; dependency-aware context retrieval; reproduce-first rule; minimal patch and invariant checks; deterministic test/lint validation; retry cap with state summary; explicit stop rule; typed tool contract; budget-aware escalation. No generic instruction to think harder. Each intervention has scope, required tools, max overhead, incompatible skills, failure class, tests, and evidence. Use simple lexical metadata retrieval first; embeddings optional after ablation. Conflicting skills resolve deterministically; unknown scope falls back to baseline.

## 6. Data and benchmark plan
| Dataset | Intended use | Caveat |
|---|---|---|
| Original small Python tasks authored for project | plumbing tests, controlled failure probes | not a capability claim; keep held-out variants separate |
| [SWE-smith](https://github.com/SWE-bench/SWE-smith) (approx. 52k instances advertised) | development sampling, subject to source and dataset licensing | generated bug tasks differ from production issues |
| [SWE-bench-Live](https://github.com/microsoft/SWE-bench-Live) | time- and repository-held-out real issues | prohibit future commits and oracle patches |
| [SWE-Bench Pro V2](https://huggingface.co/datasets/ScaleAI/SWE-bench_Pro) (642 public V2 tasks per card) | locked external confirmatory evaluation | use official protocol, pin revision, respect repo licenses |
| [Terminal-Bench](https://github.com/harbor-framework/terminal-bench) | later terminal-generalization study | continuous releases: pin exact tag, start with benign tasks |
| [SWE-bench Verified](https://github.com/swe-bench/SWE-bench) | legacy comparability only | contamination and flawed tests: [OpenAI audit](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) |

Data acquisition pipeline: record dataset URL, commit/revision, SPDX terms and attribution for each task; check source repo and data licenses independently; pin base commit, image hash, test runner and dependency lock; deduplicate by repo ancestry, issue similarity, patch and test fingerprints; exclude tasks with secrets, nonconsensual personal data, unresolved licensing, hazardous workflows or unreliable tests. Download only approved subsets. Split by repository/family and date, not random individual issue alone. Development tasks visible; validation aggregated and limited; final test sealed and evaluated once per preregistered release. Publish task IDs, manifest and reproducibility instructions when allowed, never hidden answers. No benchmark contents have been downloaded or executed yet.

## 7. Evaluation protocol
Begin with 20–30 development tasks and 20 separate validation tasks; smoke-test environments before spending on models. Exploratory pilot: target 50 distinct unseen tasks, 3 repetitions where feasible. Confirmatory target: 200+ distinct tasks across several repositories with sample size justified from paired discordance and desired effect before collecting outcomes. Prefer repository-cluster bootstrap and paired comparisons. Repetitions do not make one task into three independent tasks. Baseline and candidate run on same task, pinned model versions, same budget and tool set, same test protocol; randomize order and record dates. Equal-dollar and equal-token comparisons separately; track cache status, wall-clock, model and infra costs, failures/timeouts and retries. Do not drop unsuccessful or infrastructure-failed attempts silently; predeclare infra retry and reporting policy.

Arms: A student standard; B student increased effort; C student + fixed human-authored skills; D student + adaptive validated interventions; E stronger model standard; F optional stronger model + same interventions (checks interaction); G optional runtime escalation reported separately. Also compare gskill/SkillOpt/Meta-Harness-style baseline if compatible and feasible. Ablate diagnosis, retrieval, gate, and budget controls separately. Final scoring: externally verified pass@1 primary; regression-free rate, cost per task and per resolved task, p50/p95 latency, security violations, intervention overhead, transfer to unseen repos. Confidence intervals and denominators mandatory; no leaderboards from selective subsets. Compare stronger baseline under same scaffold as a distinct arm.

Gap closure = (enhanced student success - baseline student success)/(stronger baseline success - baseline student success), only if denominator positive. Report absolute uplift and CI; do not clamp negative or >100% values. Cost per resolved = total expense / verified successes; undefined/infinite if none. Include amortized lab cost (development spend / projected deployment volume) in economics, and disclose assumed volume. Escalation calls counted in total costs; no teacher-free label if runtime uses teacher.

Proposed release criteria (not observed results): +5 percentage points on held-out paired tasks with lower confidence bound >0 for a confirmatory claim; cost per solved task at least 20% lower than stronger baseline; no critical safety violations; regression within prespecified margin by relevant slice; report negative results. These are targets, subject to a preregistered feasibility/power analysis. Internal candidate gates use independent validation and capped search; final test must not feed search. Prototype gate uses an exact paired sign test, which assumes independent pairs; cluster-aware analysis is required for real data.

## 8. Cost and operational design
Provider-specific price manifest, timestamp, currency, cached/uncached input, output and billable reasoning, storage, sandbox CPU, retries. Example only: if teacher run costs $2, student run $0.50, student enhanced $0.75, then a 50% vs 60% vs 65% success rate gives $1.00, $1.25 and $3.08 per solved task respectively (baseline student, enhanced student, teacher). Enhanced accuracy does not necessarily improve student economics. If optimization costs $100, expected per-task saving versus $2 baseline is $1.25; 80 tasks break even on runtime cost under equal task volume, not equal solved output. Use actual metering to make decisions. Start offline free, then capped pilot with explicitly authorized provider spend; a ChatGPT subscription is not API credit. No GPU needed for API-based harness. Windows development supported via Python; WSL2/Docker or remote isolated Linux workers for benchmarks.

## 9. Trust, policy, privacy and licensing
Use public papers and independently authored workflows; benchmark proprietary models as allowed. No private chain-of-thought, model extraction, reverse engineering, safeguards bypass, or training competing/substitute models on restricted outputs. Review [OpenAI usage policies](https://openai.com/policies/usage-policies/) effective 2026-11-20 and [Services Agreement](https://openai.com/policies/services-agreement/) before enabling any teacher integration. Keep Astra comparison as evaluation-only by default; any output-derived optimization must be reviewed against provider terms. Open-weight teacher only where its license and terms permit. No assumption that public source code, model outputs or dataset are unrestricted. Parent/guardian permission where account terms require it. Local-first, no shared API keys, no hosted proxy. Do not send repository data to a model without owner permission.

Security: disposable isolated workers, unprivileged user, no host/docker socket mounts, no secrets in worker, egress denied by default, read-only fixtures/evaluator, separate patch extraction, resource/time quotas; stronger VM isolation for untrusted code. Treat repository text, issue descriptions, tool output and skill files as untrusted. Permit typed actions only; no privileged commands, arbitrary generated executable policies, or external publishing without explicit authorization. Protect evaluator and tests from mutation, hash artifacts, redact credentials, retention opt-in, delete controls. Supply-chain: pinned dependencies, SBOM, scan and review, reproducible images; skill signatures and review for external packs. Fail closed on policy violations. Threat model and incident response with revoke/rollback procedures. The offline prototype executes no model-generated code and is not itself a sandbox.

Proposed original-code license Apache-2.0, pending name/rights and dependency review. Record SPDX per dependency and data source; distribute third-party content only if permitted. Separate optional adapters, data manifests and learned artifacts. Add attribution, contributor guidelines, DCO or CLA decision, security disclosure, code of conduct. No trademark endorsement. Before public release include actual license text and owner/copyright details.

## 10. Implementation phases and acceptance criteria
P0: research, scope, policy and preregistration; create task/result/intervention schemas; offline tests. Exit: schema validation, deterministic gate, no paid access.
P1: baseline integration with Mini-SWE-Agent/Harbor in isolated environments; one authorized model adapter, dry-run pricing, pinned tasks, event records. Exit: repeatable small real benchmark and externally verified score.
P2: deterministic failure classifier and static interventions; paired dev evaluation; skill manifests/export. Exit: traceable diagnoses, reproducibility and capped cost.
P3: candidate search (GEPA optional) with bounded edits, validation gating, separate sealed final panel. Exit: candidate promotion and rollback demonstrated, no leakage.
P4: confirmatory experiments, compare stronger baseline, confidence intervals, report limitations. Exit: evidence-backed performance claim or clearly published negative result.
P5: release package, CI, SBOM, docs, signed artifacts, examples, contribution process. Exit: clean installation, independent reproduction and security review.
P6: optional new languages, agents and user interface only after Python proof. No calendar estimate until benchmark setup and pilot metering.

## 11. Repository target and deliverables
```
frontierbridge/
  core/       # schemas, policy, budgets
  adapters/   # provider and agent interfaces
  lab/        # experiment planner, diagnosis, candidate search
  runtime/    # compatible skill selection and typed policy execution
  eval/       # paired metrics, gates and benchmark integrations
  registry/   # immutable manifests, approvals, rollback
  cli/        # init, probe, evaluate, optimize, compare, export, audit
  tests/      # unit, integration, security, leakage, regression
  docs/       # methodology, threat model, reports, tutorials
  data/       # manifest-only by default
```
Suggested stack: Python 3.11+, dataclasses or Pydantic, SQLite, JSONL events, Typer CLI (later), pytest, uv, Git, Docker/isolated workers, Harbor, optional GEPA, optional OpenTelemetry. CI: lint/type/unit tests offline, integration in isolated environment, paid benchmark jobs manually approved; release version hashes and evidence report. No framework dependency added before needed.

## 12. Risk and verification checklist
High risk: lack of measurable uplift (stop if reproducible failure); overfitting (repo/time split, sealed tests); model drift (pinned IDs, rerun on update); escalating spend (budget reservation and cap); false verification (independent tests, protect oracle); arbitrary code (isolation and least privilege); policy/licensing violation (review before integration); untrustworthy skills (signed manifests, revoke); proprietary data leakage (local-first redaction). Benchmark public artifacts can still be memorized; no guarantee of contamination-free results. The current report did not clone repos, download full datasets, run external models, check name availability, or reproduce reported study results. The offline starter is a foundation only. Do not present it as a working enhanced coding agent.
