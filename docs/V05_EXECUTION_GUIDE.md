# v0.5 external evaluation runbook

## Evidence and status

This checkpoint extends v0.4, not the research claim. 129 local tests passed. Docker/socket, SWE-bench, Mini-SWE-Agent, PyArrow and model credentials were unavailable. Direct HTTPS fetches failed due to DNS; a separate download attempt also failed. The dataset is **not acquired**; no external harness, container or model run took place. The local tests use authored fixture data and mocks where indicated. Ed25519 sign/verify uses the installed cryptography library and ephemeral keys. No keys are shipped. No API costs incurred.

## 1. Dedicated evaluator worker

Use a disposable Linux VM managed by an authorized operator, with Docker, reviewed dependencies and resource restrictions. Do not mount secrets, the evaluator key, or host directories into agent containers. Separate the evaluator VM (private dataset, gold patches and tests) and agent VM (pre-fix checkout and public issue only). Official SWE-bench and Mini-SWE-Agent are third-party execution systems; review their pinned source and image contents before running. Docker is not a complete security boundary. The CLI's `--dedicated-vm` flag is an operator attestation, not a VM detector. Do not run untrusted patches on a personal machine. The original manual Docker CI workflow remains included and unrun.

```
python -m frontierbridge.checkpoint preflight
python -m unittest discover -s tests -v
```

Build and evaluate the reviewed FrontierBridge fixture using the instructions in REPOSITORY_EVALUATION.md. Verify timeout, cleanup, network restriction and resource controls on that worker before external tests. The v0.4 worker workflow uses a development image and is not a reproducibly pinned research image.

## 2. Pinned external dataset

The Princeton SWE-bench Lite dev split contains 23 instances and is selected only for infrastructure smoke testing, not model capability measurement. Revision `6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2`, file `data/dev-00000-of-00001.parquet`, SHA-256 `8312f321838051849d2fa7c6ca071244733a3e90bb517ff6ca8186f722199b5c`, 119551 bytes. These values come from the public dataset commit; no local acquisition has been verified. The public dataset card does not establish complete redistribution rights. Review dataset terms and licenses for each source repository at the pinned base commit. No dataset rights approval or repository-license review is claimed here. Do not redistribute raw rows or oracle patches. Install reviewed, pinned PyArrow and cryptography dependencies separately on the appropriate worker; the optional extras declare compatibility ranges, not a locked environment.

After rights review, acquire on the evaluator VM:

```
python -m frontierbridge.checkpoint fetch-dev dev.parquet --rights-reviewed
```

Inspect instance IDs on the evaluator side. Select 1–5 explicit development IDs, record selection rules *before* scoring, create a provenance JSON with `dataset_id` = `princeton-nlp/SWE-bench_Lite`, `dataset_revision` = the full revision above, `dataset_license` = reviewed rights information, `source_url` = public dataset source URL, and `evaluator_revision` = full reviewed SWE-bench Git commit. Create a splits mapping as in v0.4. These rights fields are operator attestations only. Then:

```
python -m frontierbridge.checkpoint prepare-subset dev.parquet private-run provenance.json splits.json --id INSTANCE_ID
```

Raw evaluator data and the public manifest are separate files. Transfer only the public manifest to the agent worker. Do not transfer the directory as a whole. Public historical issues may already be in model training data; this smoke subset is not sealed.

## 3. Official harness control run

Install and review an upstream SWE-bench source checkout at the exact evaluator revision recorded in the manifest. Choose a compatible revision and dependency set; no upstream revision was executed or compatibility-certified here. Make an evaluator-only JSON mapping every selected instance to a deliberately incorrect, applicable patch. The wrong patch must not equal the gold patch and must genuinely fail relevant tests. Prepare controls:

```
python -m frontierbridge.checkpoint prepare-controls private-run/public_manifest.json private-run/private_dataset.json wrong.json controls --prefix smoke1
```

For each label (gold, wrong, empty), run on the evaluator VM with a fresh work directory, e.g. for gold:

```
python -m frontierbridge.checkpoint run-official private-run/public_manifest.json controls/gold.receipt.json controls/gold.jsonl private-run/private_dataset.json /path/to/reviewed/SWE-bench fresh-gold-work --run-id smoke1-gold --dedicated-vm > gold-report.json
```

Repeat for wrong and empty with their own unique names. The runner checks the Git revision, cleanliness, Docker availability and fresh workdir. It invokes the official harness and imports reports rather than guessing correctness. A harness failure or timeout may leave upstream resources; inspect and dispose of the dedicated worker. The subprocess environment is limited but this is not a hardened independent process sandbox. Compatibility with different upstream versions (including newer report layout changes) is untested. A successful control requires gold resolved, wrong applied but unresolved, empty recorded as empty, with exact instance matching. Infrastructure failures do not count as correct negatives.

```
python -m frontierbridge.checkpoint check-controls gold-report.json wrong-report.json empty-report.json
```

Control results are not evidence of uplift. Independently inspect the test output and patch evidence, and verify signatures against expected plans before using results. The control verdict helper itself only checks report status consistency; it does not establish artifact provenance.

## 4. Agent job

On a separate disposable agent VM, use reviewed Mini-SWE-Agent v2 source at a recorded commit and an operator-reviewed, locally built immutable image for each repository. It must have the exact pre-fix Git checkout at /testbed, writable by UID 65532, with no later Git history, test patches, hidden answers, credentials, or evaluator data. Inspect image layers and Git objects as well as files. The adapter verifies HEAD and clean status, but cannot prove the absence of hidden oracle material. Do not pull an arbitrary public evaluator image and assume it is an oracle-free agent image. The Mini wrapper selects Docker only, no environment forwarding, network disabled, no host mounts, bounded steps, memory and wall time. The upstream library cost cap is checked between calls and is not a guaranteed hard billing cap. An eligible, authorized operator must configure provider billing limits and review provider terms. Use no credentials inside the container.

```
python -m frontierbridge.checkpoint prepare-mini public_manifest.json INSTANCE_ID --image-id sha256:REVIEWED_IMAGE_HASH --model PROVIDER_MODEL --mini-revision FULL_COMMIT --budget-cents 50 > job.json
```

Compute the job digest using `frontierbridge.lab.digest` on the parsed JSON. Review the job and installed upstream package, including model selection, image digest, exact revision and budget. The `mini_revision` is recorded but not automatically verified against the installed distribution. Supply a trusted agent-config JSON with `system_template` and `instance_template` only. Use reviewed templates compatible with the selected upstream model's action protocol and submission sentinel; no templates are copied from upstream. The wrapper invokes the documented v2 classes and returns only instance ID, model label and candidate patch (or empty patch for non-submission). The live upstream interface is untested. No agent-generated command runs on the host. The worker's rootless identity and image requirements may need adaptation after external integration testing.

```
python -m frontierbridge.checkpoint run-mini job.json reviewed_templates.json --reviewed-digest REVIEWED_DIGEST --dedicated-vm > mini-preds.json
```

For multiple selected tasks merge the separate prediction dictionaries only after checking duplicate IDs; no missing cases should be silently filled in. Transfer candidate patches only back to the independent evaluator. Import the documented Mini `preds.json` format:

```
python -m frontierbridge.checkpoint import-mini public_manifest.json mini-preds.json candidate.jsonl --expected-model PROVIDER_MODEL --label candidate > candidate-receipt.json
```

Run the candidate with the official runner as in step 3 using a fresh directory and run ID. Record exact model revision, provider billing, model settings, tool image, upstream revisions, and evaluator costs separately; the Mini adapter does not yet reconcile provider costs with the v0.2 ledger. Do not run paid requests until an eligible operator has authorized and capped costs.

## 5. Authenticated evidence

Generate the signing key on an independently controlled evaluator machine, never on an agent machine. Keep the private file private and distribute the public key using a trusted out-of-band channel. Sign only reports generated and inspected by the evaluator. The signer authenticates a report, not its truth. The report binds a plan digest, evaluator revision, run ID, candidate patch and test artifact hashes. Verification rejects tampering, a different key and a different expected run/plan. It does not provide automatic freshness, revocation, replay tracking, or tamper-proof evaluation.

```
python -m frontierbridge.checkpoint keygen private.pem public.pem
python -m frontierbridge.checkpoint sign-report candidate-report.json private.pem --run-id candidate1 --evaluator-revision FULL_COMMIT > signed.json
python -m frontierbridge.checkpoint verify-report signed.json public.pem --run-id candidate1 --evaluator-revision FULL_COMMIT --plan-digest EXPECTED_PLAN_DIGEST
```

Expected identifiers must come from an independent plan, not from the signed envelope alone. This is an authentication primitive, not a capability certification. `certified` is deliberately false for all outputs.

For the control suite, retain the original `controls/plans.json` and the three
prediction files in evaluator-only storage before execution. Keep the plans
under their original path references because the plan hash includes those
references. After inspection, sign the three reports and name the envelopes
`gold.json`, `wrong.json`, and `empty.json` in a separate directory, for example
`signed-controls`. The verification operator supplies the previously trusted
public key and retained plans.

```sh
python -m frontierbridge.checkpoint verify-controls controls signed-controls public.pem
```

Exit 0 means the expected control outcomes were authenticated. Exit 1 means
the authenticated outcomes failed the control check. Exit 2 means validation
or execution failed. The earlier `check-controls` command reports status
consistency without verifying signatures.

The official harness source reviewed for Phase B skips empty predictions. The
empty control checks that absence is counted correctly and stale results are
rejected. To establish that the tests detect the bug on an untouched checkout,
execute the same verifier on the pinned base revision in the dedicated evaluator
worker and retain its test evidence separately. Verify these behaviors for the
specific upstream revision before collecting model results. [Upstream evaluator
source](https://github.com/SWE-bench/SWE-bench/blob/main/swebench/harness/run_evaluation.py)

## 6. External acceptance gate

Required before claiming the next milestone: successful trusted Docker smoke; license-reviewed downloaded/checksum-verified dev subset; actual official oracle/wrong/empty controls; real model-generated patch through reviewed agent-only image; fresh official evaluation and evidence signature; complete provider and infrastructure cost accounting. After this, conduct paired experiments on unrelated, unseen repositories with pre-registered protocols. None of those external executions has been completed here.

## Consulted upstream documentation

- https://huggingface.co/datasets/princeton-nlp/SWE-bench_Lite/commit/6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2
- https://huggingface.co/datasets/princeton-nlp/SWE-bench_Lite
- https://github.com/SWE-bench/SWE-bench/blob/main/docs/guides/evaluation.md
- https://mini-swe-agent.com/latest/reference/run/swebench/
- https://mini-swe-agent.com/latest/reference/environments/docker/
- https://mini-swe-agent.com/latest/reference/agents/default/
