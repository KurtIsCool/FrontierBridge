# Manual model experiment guide

The manual interface uses the existing FrontierBridge CLI and takes Git patches from an authorized external coding session. It makes no provider requests. The evaluator holds the operator pack and its original receipts. Give each solving session only one exported task ZIP. Keep the operator pack, cases, repairs, previous outputs and study plan off the solving machine or agent workspace.

## 1. Export an assignment

Run from the FrontierBridge source tree. Set `private` to the absolute path of the extracted operator pack and `run` to an existing owner-private run directory. Prepared packages and receipts are supplied for all ten tasks in the baseline and reproduce arms. Use this command to create another assignment.

```sh
task="$private/tasks/PS-01"
python -m frontierbridge manual-export "$task" "$run/task.zip" "$run/assignment.json" \
  --treatment baseline --run-id PS-01-baseline
```

The baseline uses the standard prompt. `reproduce`, `criteria`, `dependencies` and `regressions` each add one instruction. Send the assigned package as `task.zip` in both arms. Use one fresh isolated solving session per assignment. When the model can execute code, give it a disposable agent workspace with only the assigned repository and approved tools. Equivalent arms use the same tool permissions and execution limits.

After extracting the task ZIP, create a Git baseline inside `repo/` before running the model. On the solving worker:

```sh
cd repo
git init
git -c core.autocrlf=false add -- .
git -c user.name=FrontierBridge -c user.email=frontierbridge@invalid commit -m "Pinned task snapshot"
```

Capture the returned patch on the solving worker. Git writes the UTF-8 LF diff directly to a file. A zero-byte file records no submission.

```sh
git --no-pager diff --no-ext-diff --output=../candidate.diff HEAD --
sha256sum ../candidate.diff
```

Collect each model's first patch plus its independently communicated SHA-256 and a session record. For a chat-only workflow, preserve the diff content as UTF-8 LF with no Markdown fence. Keep any permitted transcript inside the evaluator's private retention boundary.

## 2. Import the patch

Record the actual declared model and harness in JSON. The values below describe the schema. Substitute actual values before importing.

```json
{
  "model": "declared model identifier",
  "provider": null,
  "harness": "declared interface and version",
  "session_id": "unique external session identifier",
  "configuration": {
    "effort": null,
    "tools": "declared tool set",
    "time_limit_seconds": null
  },
  "input_tokens": null,
  "output_tokens": null,
  "cost_usd": null
}
```

Use a decimal string for known cost. Unknown values remain JSON `null`. The local record's provenance is `manually_imported_model_output`, and its model identity is `operator_declared`. A matching checksum verifies the bytes against the checksum received. Authentication still depends on the source of that checksum. Never type provider secrets into the configuration record.

```sh
python -m frontierbridge manual-import "$task" "$run/task.zip" "$run/assignment.json" \
  "$run/candidate.diff" "$run/model.json" "$run/submission.json" --sha256 "$received_sha"
```

Import regenerates the expected task ZIP from the trusted snapshot and receipt, checks the exact ZIP and Git diff hashes, and enforces the editable path list. It parses patch text without running the code. The evaluator verifies these inputs again before execution. Keep receipts, model and output records under separate operator access. A record digest is an integrity checksum.

## 3. Stage the evaluator and run controls

Use one authorized disposable Linux x86-64 evaluator VM with cgroup v2, a local Docker socket and no unrelated data. Use bash and CPython 3.12.13. Run the existing compatibility and isolation checks before accepting submissions. Stage a reviewed linux/amd64 digest for the full official Python image containing Git, for example the image tagged `3.12.13-bookworm`. The actual `base` value must have the form `docker.io/library/python@sha256:...`. Record the base digest, final local image ID, reviewed source and selected worker revision. Keep Docker and its socket on the VM host. No host filesystem or secrets are mounted into candidate containers.

```sh
docker pull --platform=linux/amd64 "$base"
python -m frontierbridge manual-stage-image "$task" "$run/image.json" \
  --base-image "$base" --dedicated-vm
image_id=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["image_id"])' "$run/image.json")
bash scripts/container-preflight.sh "$image_id"
python -m frontierbridge manual-control "$task" "$run/image.json" "$run/original.json" \
  --control original --dedicated-vm
python -m frontierbridge manual-control "$task" "$run/image.json" "$run/reference.json" \
  --control reference --dedicated-vm
```

Stage and calibrate one task at a time. Require a behavioral or case-budget failure on the original, passing regressions and a clean pass for the reference. Have a separate reviewer reproduce the controls and compare the catalog, suite and image evidence. A Docker or cleanup error blocks scoring until resolved. The `--dedicated-vm` flag records operator attestation. The CLI also checks Linux, cgroup v2 and the local Docker socket.

## 4. Evaluate and retain the record

```sh
python -m frontierbridge manual-evaluate "$task" "$run/task.zip" "$run/assignment.json" \
  "$run/candidate.diff" "$run/submission.json" "$run/image.json" "$run/evaluation.json" \
  --dedicated-vm
```

Every case gets a fresh container, with no network, no host mounts, resource limits and a timeout. Git validates patch applicability before execution. The private evaluator checks each result against expected behavior outside the container. Confirm cleanup evidence, inspect case results and retain the hashes and original inputs. An empty submission is recorded without launching a candidate container. A command can write a valid report with `passed: false`; use the report fields to interpret the verdict.

The evaluation record identifies the manual submission, patch, task snapshot, image and private suite. Independent reproduction requires a separate operator to use the same inputs and record the outcome on another approved worker. Use the original-pilot evidence only for the exploratory study.
