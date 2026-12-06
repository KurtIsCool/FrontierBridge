# FrontierBridge v0.5.1 implementation report

**Phase B1 is blocked at external evaluator validation.** This checkpoint
repairs the local repository evaluator, verifies signed control evidence, and
documents the next study. Docker, the official benchmark, a live Mini-SWE-Agent
repair, independent external reproduction, and the Sol/Astra comparison remain
unverified. No model calls were made and API spend was zero.

## What was implemented

- The trusted host-only ledger runner now supports a fresh, explicitly named
  public-fixture directory. Git applies changes inside each arm's workspace
  without treating it as a subdirectory of the parent checkout. The runner
  accepts an incorrect control only when the expected ledger assertion fails
  with zero infrastructure errors or skips.
- The report importer requires nonblank test output for a tested verdict.
  `verify-controls` uses the trusted public key and separately retained plans
  and predictions to authenticate all three control arms. It rejects wrong
  run IDs, evaluator revisions, plans, patch hashes, and instance sets.
  The CLI reports control failures through its return code.
- The research note, evaluation protocol, security review, changelog, and
  release rights status document the remaining gates. The production model,
  cost, and capability registry sections of Phase B are still pending.

## Actual measured results

The controls executed real Git and SQLite against the same local reviewed source
snapshot. The check was repeated in fresh directories.

| Local control | Checks passed | Assertion failures | Infrastructure errors |
| --- | ---: | ---: | ---: |
| Original snapshot | 2/3 | 1 | 0 |
| Authored incomplete patch | 2/3 | 1 | 0 |
| Authored corrected patch | 3/3 | 0 | 0 |

The failing assertion rejects an integer settlement ID matching a string
reservation. The corrected version passed that assertion and the other two
ledger checks. The focused Phase B suite passed **7/7**. It exercises actual
Ed25519 signatures with disposable in-memory keys, including valid signatures
that bind a substituted patch or substituted plan, and the CLI's rejection of
an incorrect control verdict.

The full suite attempted **136** tests on Windows CPython 3.12.13. **72 passed,
60 errored, and 4 skipped**. There were 115 error events because several erroring
tests also failed during cleanup. No test reached an assertion failure in that
suite. The project had already recorded private temporary-directory failures
during Phase A. A targeted reproduction confirmed that SQLite could open an
ordinary project directory while the explicit private-directory permission mode
failed on this host. The public fixture runner avoids that dependency for
authored data. It does not change the evaluator's private storage requirements.
See the [local evidence summary](docs/evidence/phase-b1-local.json).

Dependency consistency checks passed for the 13 packages in the Windows
environment. A direct setuptools wheel build and offline install in a fresh
target succeeded. The installed package reported version 0.5.1 and ran
preflight. The normal `uv build` source-distribution path stopped at the
private temporary-directory failure. The source ZIP carries the full checkout,
including the fixture and documentation.

## External validation status

| Required evidence | Current status |
| --- | --- |
| Executed Docker isolation and cleanup | Blocked. Docker CLI and socket absent. WSL enumeration returned access denied. No separate Linux worker was available. |
| Approved pinned SWE-bench Lite dev bytes and subset | Blocked. The upstream metadata is accessible through documentation research. The workspace HTTP probe failed before reaching the endpoint. Subset license review and acquired-byte checks remain pending. |
| Official gold, wrong and empty controls and untouched base checks | Pending. The reviewed upstream source skips empty predictions. Its empty arm will measure submission accounting. Preserve a separate execution on the pinned unmodified baseline to verify a test failure there. |
| Genuine Mini-SWE-Agent repair, scoring and independent reproduction | Blocked. The external packages, reviewed agent image, and authorized provider setup are unavailable. No API budget was authorized. |
| Dependency and public release checks | The Phase A Windows dependency lock is included. Linux lock, advisory screening, public license grant, and release CI verification remain pending. |

The project stayed at B1 as required by the Phase B brief. The results do not
estimate model uplift, frontier performance, or cost per successful model task.
Several shortcuts were rejected because they would compromise the result.
Running external code locally would lack the requested worker separation,
randomly splitting issues could leak repository information, and treating an
empty upstream submission as an executed failing test would overstate coverage.

## Reproduction

From the source root using a supported Python installation and the reviewed
optional evidence dependencies from the setup guide:

```sh
python -m frontierbridge.checkpoint preflight
python -m unittest discover -s tests -p test_phase_b.py -v
python -m examples.trusted_repository_smoke --workdir phase-b-fixture-1
python -m examples.trusted_repository_smoke --workdir phase-b-fixture-2
python -m unittest discover -s tests -v
```

Use `.venv312\Scripts\python.exe` with the Phase A Windows environment. Choose
fresh fixture paths each time. The files written by these two fixture runs contain
only the bundled public fixture and its scratch databases. The [execution guide](docs/V05_EXECUTION_GUIDE.md)
defines the evaluator-only signed control flow. The [dataset plan](docs/PHASE_A_DATASET.md),
[research review](docs/PHASE_B_RESEARCH.md), [evaluation protocol and security review](docs/PHASE_B_METHODS.md),
and [license status](docs/LICENSE_STATUS.md) accompany this checkpoint.
