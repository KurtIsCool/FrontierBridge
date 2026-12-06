# Independent evaluator controls

**Blocked.** The pinned development Parquet file, isolated Linux evaluator
and independently verified upstream evaluator revision were unavailable.
There were zero official evaluations, zero fresh-worker repetitions, and
zero signed external evaluation artifacts.

| Arm | Required method | Evidence required | Actual status |
| --- | --- | --- | --- |
| A. Original repository | Execute the pinned verifier starting from the exact unmodified target checkout. Apply only the evaluator test material under the official task protocol. | Base commit, untouched source tree, actual test output with the relevant behavioral failure, exit code. | Not executed. |
| B. Correct reference patch | Run the official harness with the selected task's evaluator-only reference patch. | Applicable patch and passing `FAIL_TO_PASS` and `PASS_TO_PASS` evidence, patch and log hashes. | Not executed. |
| C. Applicable incorrect patch | Apply a controlled wrong patch and score with the same pinned verifier in a fresh workspace. | Patch application succeeded, prescribed behavioral test failed, and logs distinguish it from execution or dependency errors. | Not executed. |
| D. Empty submission | Submit an empty prediction through the same official harness. | Official harness's actual empty-submission accounting. Preserve the source and log showing any skip. | Not executed. |

The upstream source reviewed in B1 filters empty predictions before
scheduling tests. It cannot supply A's executed baseline by itself. Review the
selected evaluator revision and confirm the documented way to execute the same
test protocol on the untouched target. Independently inspect run logs and
retain the baseline's test evidence. [Upstream evaluator source](https://github.com/SWE-bench/SWE-bench/blob/main/swebench/harness/run_evaluation.py)

Keep evaluator-controlled run plans independent of the result envelopes.
Record task and base commit, dataset and evaluator versions, image IDs, patch
and output hashes, both runner and test exit codes, timing, CPU/RAM use, and
disk consumption. Use `sign-report` and `verify-report` for eligible imported
reports. Use `verify-controls` for the current three prediction artifacts B,
C and D. Arm A requires its own actual execution record bound to its
independently retained plan. There is no signed official control result
available for this checkpoint.

The Windows suite ran the bundled authored Git and SQLite regression and
cryptographic tests. That evidence is under `docs/evidence`
and covers the local fixture and attestation code.
