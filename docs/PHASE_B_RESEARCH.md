# Phase B research and competitive review

The sources below inform experimental controls. Their papers and repositories
use different tasks, agents, interventions, and budgets. Their reported gains
cannot substitute for a FrontierBridge estimate.

| Work | Design choice and limitation | Primary source |
| --- | --- | --- |
| Student-aware skill transfer | Compare diagnostic-driven selection against an otherwise identical static-skill arm. Use observable traces to state a testable hypothesis about each student. The preprint's primary student and evaluation tasks differ from the planned FrontierBridge setting. | [Teaching the Harness](https://arxiv.org/abs/2611.13144) |
| Test-time scaffolding | Use deterministic checks to remove avoidable work from the model. The studied test-time scaffold is evidence for that task setting. Measure repair transfer and any token or latency savings directly. | [AI4AI at Test-Time](https://arxiv.org/abs/2608.12307) |
| Meta-Harness | The reference implementations search code around the base model, including memory and retrieval. Start with a fixed intervention vocabulary so an optimizer cannot change tests, privileges, or billing rules. | [Framework and reference source](https://github.com/stanford-iris-lab/meta-harness) |
| GEPA | The optimizer source evaluates a proposal and updates Pareto state using validation feedback. An eventual comparison should record all optimization calls and compare against a simpler search under the same budget. Keep a final panel outside that feedback loop. | [GEPA engine](https://github.com/gepa-ai/gepa/blob/main/src/gepa/core/engine.py) |
| DSPy MIPROv2 | The optimizer searches program instructions and demonstrations. Fix the task, verifier, and metric when comparing prompt optimization with broader harness changes. | [MIPROv2 implementation](https://github.com/stanfordnlp/dspy/blob/main/dspy/teleprompt/mipro_optimizer_v2.py) |
| gskill | Uses repository tasks and GEPA to optimize skills for a particular repository. Evaluate within-repository adaptation separately from transfer to different repositories and keep raw test-derived content outside the registry. | [gskill method and implementation links](https://gepa.dev/guides/gskill/) |
| SkillOpt | Scored rollouts drive bounded skill edits and validation-gated updates. Version each candidate and cap the number of validation queries. Before reuse, review this project's provider terms and the license for the exact artifact. | [SkillOpt code and method](https://github.com/microsoft/SkillOpt) |
| Trace2Skill | Treat trajectory-derived instructions as hypotheses. Strip repository-specific answers, minimize trace retention, and require consent and license review before derivative skill packaging. The project states that some released skill artifacts have separate licenses. | [Trace2Skill code, method and license](https://github.com/Qwen-Applications/Trace2Skill) |
| AutoSaddler | Compare evidence-backed failure labels with static interventions. Report the model and budget used for diagnosis and any extra tools. Its SWE-Bench Pro comparison does not evaluate the FrontierBridge task panel. | [AutoSaddler code and reported experiments](https://github.com/microsoft/AutoSaddler) |
| SWE-bench and Mini-SWE-Agent | Source inspection found that the evaluator filters empty predictions before execution. Mini's Docker configuration forwards only configured environment names, and the adapter supplies an empty forwarding list. The pinned installation, image isolation and report layout still need execution checks. | [Evaluator source](https://github.com/SWE-bench/SWE-bench/blob/main/swebench/harness/run_evaluation.py) · [Docker adapter source](https://github.com/SWE-agent/mini-swe-agent/blob/main/src/minisweagent/environments/docker.py) |

For subsequent design work, distinguish retrieval from experience learning.
Start retrieval with bounded file and symbol evidence, and record its overhead.
A memory or lesson is a versioned input supplied to the model, subject to the
same trust and provenance checks as any other skill. Keep optional routing
and escalation in their own arm. Review automated workflows with a fixed,
testable evaluator, record each candidate selection, and compare savings
against additional model and execution costs.

No external optimizer was integrated in this checkpoint. Phase B1 needs a
verified evaluator before the project can measure the value of these approaches.
The source review was targeted. It does not resolve all licensing, artifact
version, transitive dependency, or execution questions. See the
[license status](LICENSE_STATUS.md) and [methodology](PHASE_B_METHODS.md).
