# Repository evaluation: v0.4

## Scope and actual evidence

This checkpoint establishes interoperable repository evaluation infrastructure, not a working full autonomous coding agent. The official SWE-bench integration is an offline data/command/artifact adapter. Docker worker code exists, but Docker, Podman and unprivileged namespace isolation are unavailable in the development environment. The worker never executes a supplied patch on the host. The local regression check runs only the bundled, reviewed v0.3 ledger source with authored patches in separate temporary directories. Hashes detect accidental fixture changes, not malicious changes to the entire project. Do not adapt the host smoke to run external repositories or model-generated code.

The original ledger accepts a numeric settlement ID that aliases a string reservation due to SQLite TEXT affinity. The original and incomplete repair each fail one of three tests; the correct repair passes all three. v0.4 fixes this in production; the original snapshot remains unchanged. This is a real defect in our own software, not a third-party benchmark, model evaluation, or held-out task. The report is in `examples/repository_fixture/smoke_report.json`.

## Run the trusted fixture

```sh
python -m examples.trusted_repository_smoke
python -m unittest discover -s tests -v
```

## Dedicated Linux container worker

Operator-managed, reviewed images only. Use a dedicated disposable Linux machine or VM with Docker installed, default seccomp/AppArmor and resource controls enabled. Do not run hostile patches against an everyday workstation, mount credentials, or expose the Docker socket to evaluated code. Image ID is bound to the local immutable image; the development Dockerfile's base tag and package downloads are not reproducibly pinned yet. Build only from reviewed sources. For research runs pin all image/dependency revisions and record the build manifest. Container tests use a trusted read-only verifier, but code under test and the verifier share a process: a malicious patch can manipulate exit codes or tests. This is development evidence only, not tamper-proof grading. Stronger independent process/VM validation remains required. The worker uses a root-owned trusted entrypoint contract: 0 pass, 10 test failure, 11 patch rejected, other infrastructure error; there are no host mounts, network, elevated privileges or unbounded result logs. Candidate paths are constrained to modified existing text files with ordinary Git diffs; the prefilter does not replace container isolation.

```sh
docker build -t frontierbridge-fixture:dev examples/repository_fixture
IMAGE_ID=$(docker image inspect --format '{{.Id}}' frontierbridge-fixture:dev)
python -m frontierbridge evaluate-repository-patch examples/repository_fixture/known_fix.diff --image-id "$IMAGE_ID" --allow-path frontierbridge/ledger.py
```

The CLI prints structured status and cleanup confirmation. A JSON status is the task outcome; a zero CLI exit indicates the command returned a record, not necessarily a passing patch. The GitHub Actions workflow `repository-worker.yml` can run the two authored patches in Docker; it has not been run in this session. The fixture Dockerfile uses network access during build only. There is no automatic image pull during evaluation. Worker host integration is Linux-specific and intentionally does not support remote Docker contexts, Windows Docker Desktop or rootless sockets yet.

## Real external benchmark workflow

Use the official harness for external SWE-bench instances, rather than trying to reconstruct each upstream evaluator. The original dataset contains sensitive-to-evaluation oracle fields: keep its raw data on the evaluator side. An authorized operator must obtain a licensed benchmark JSON array at a pinned revision and review each repository's license, provenance and fork/related-project mapping. Do not put the raw dataset, gold patches, test patches or evaluator logs into an agent's workspace. No dataset is bundled, no remote acquisition is implemented, and no dataset license is automatically verified. A declared license is an operator attestation, not legal proof.

Create `provenance.json` with `dataset_id`, `dataset_revision` (40-character commit SHA), `dataset_license`, `source_url` (HTTPS), and `evaluator_revision` (40-character commit SHA). Create `splits.json` mapping each exact `owner/repo` to `family`, `split` (`development`, `validation`, `sealed`), and `repository_license`. Keep related forks together. Sealed task statements are redacted; this is not a complete sealed-test access-control system. Public benchmarks may have training contamination even with split checks.

```sh
python -m frontierbridge import-repository-dataset private_dataset.json provenance.json splits.json > manifest.json
python -m frontierbridge repository-task manifest.json INSTANCE_ID > agent_task.json
python -m frontierbridge export-repository-predictions manifest.json patches.json predictions.jsonl --split development --model configured-model > receipt.json
python -m frontierbridge plan-repository-evaluation manifest.json receipt.json predictions.jsonl private_dataset.json --run-id unique-run-1 > plan.json
```

`patches.json` maps instance IDs to unified diff strings, with explicit empty strings for missing solutions. Every task in the selected split must appear. Output is the documented SWE-bench JSONL fields `instance_id`, `model_name_or_path`, and `model_patch`. The plan is an argument vector, not an automatically executed shell command. Inspect and run only on the independent evaluator machine with the reviewed, pinned official harness installed, a dedicated working directory and a new run ID. The official harness caches by run ID, so do not reuse it. The command adapter is based on the documented `swebench.harness.run_evaluation` entry point with local JSON dataset support and `--instance_ids`. It is not yet integration-tested against an installed upstream harness. Use a private evaluator run workspace; do not feed the generated plan or logs to the agent.

After the official run, import its per-instance report and patch evidence (the logs root is typically `logs/evaluation`):

```sh
python -m frontierbridge import-repository-reports manifest.json receipt.json predictions.jsonl private_dataset.json logs/evaluation --run-id unique-run-1 > imported.json
```

Records distinguish resolved, unresolved, empty patch, patch-not-applied, missing report and infrastructure error. Positive verdicts require test output and matching evaluated patch bytes (one appended newline tolerated). Imported files are not cryptographically authenticated; missing/ambiguous cases cannot silently become successes. The existing experimental gate does not certify imported results. Actual upstream schema/version compatibility needs a live integration test. No provider billing is inferred from evaluator files.

## Upstream references consulted

- https://www.swebench.com/SWE-bench/guides/evaluation/ — prediction format, local Docker evaluation, report layout.
- https://github.com/SWE-bench/SWE-bench/blob/main/swebench/harness/utils.py — local JSON dataset input.
- https://github.com/SWE-bench/SWE-bench/blob/main/swebench/harness/run_evaluation.py — command-line arguments and run caching.
- https://github.com/SWE-bench/SWE-bench/blob/main/swebench/harness/grading.py — per-instance resolution flags.
- https://github.com/microsoft/SWE-bench-Live — benchmark isolation and no-oracle-access rules.
- https://github.com/harbor-framework/docs/blob/main/guides/creating-tasks.mdx — future Harbor interoperability; not implemented this version.

## Next acceptance gates

1. Run the manual Docker workflow successfully and inspect image/runtime isolation, timeout and cleanup behavior. Verify the image contract independently.
2. Acquire a small licensed, pinned external benchmark subset and run an official harness smoke test, including an oracle control, a wrong patch, and an empty prediction (oracle only in the evaluator).
3. Integrate an agent with controlled repository checkout, no oracle/network access, and patch-only output. Model integration remains optional and requires separately authorized eligible access and budgets.
4. Add authenticated independent execution records, sealed test enforcement, complete provenance, cost reconciliation and regression-safe capability validation. Do not claim Sol/Astra improvement before paired held-out measurements.
