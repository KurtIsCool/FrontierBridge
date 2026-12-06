# FrontierBridge v0.5.2 infrastructure recovery

**Checkpoint incomplete.** The Windows test recovery passed. Linux execution,
the official evaluator, licensed benchmark data, and the first real model run
remain blocked. No model calls were made and API expenditure was **$0**.

## Checkpoint and investigation

- Compared all 80 starting source files byte-for-byte with the preserved v0.5.1
  ZIP and recorded its SHA-256
  `620bbbd7dcc6b34e760deeb25f0119d9219a20bad5884e9043fd29ea76c56b5c`.
  Created local Git checkpoint `7451e4c308f0ad9c37ce8bb80fc2e7662bfd1c4d`.
- Removing only the existing B1 status note yields the original master
  blueprint byte-for-byte after newline normalization. v0.5.2 leaves that file
  intact. The [changes since v0.5](docs/evidence/changes-since-v0.5.txt) and
  [baseline dependency versions](docs/evidence/windows-before-dependencies.txt)
  describe the starting state.
- Captured the complete baseline, isolated-fixture and clean-environment
  result logs. Removed local account path prefixes from the distributable
  copies while preserving test output, tracebacks, and counts.

## Windows results

| Run | Tests | Passed | Errors by test | Error events | Assertion failures | Skips |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v0.5.1 baseline | 136 | 72 | 60 | 115 | 0 | 4 |
| After separating public fixture scratch | 136 | 131 | 2 | 3 | 0 | 3 |
| v0.5.2 clean locked environment | 140 | 137 | 0 | 0 | 0 | 3 |

Windows denied the current process access to directories created with the
owner-private mode. SQLite and Git worked on the synthetic fixture paths. The
intermediate run identified a separate test-fixture CRLF error and confirmed
that private control preparation could fail before using its first artifact.
The production allocator now reports a permission error before exporting
evaluator material. The Windows artifact-serialization test uses a synthetic
fixture boundary, and native private-storage behavior has independent tests.
The three remaining skips are POSIX-only process tests. See the
[per-test matrix](WINDOWS_ERROR_ROOT_CAUSE_MATRIX.md) and
[final test log](docs/evidence/windows-after.txt).

## Infrastructure and release checks

- The Windows lock was installed from the local cache into a new environment.
  All 13 pinned distributions passed consistency checks. The Linux lock pins
  12 packages and includes cross-checked hashes for its native wheels. Linux
  installation and Docker smoke remain unexecuted.
- Pinned Actions workflows cover Windows/Linux tests, dependencies, installed
  package smoke and the manual authored-container check. No Git remote or
  authorized external worker was available.
- The dependency SBOM reflects the installed Windows distributions. The OSV
  endpoint was unreachable from this runtime. No advisory clearance is
  claimed. The public project license and evaluator-stack review remain open.
  See the [dependency audit](DEPENDENCY_AUDIT.md).
- The normal PEP 517 build path still encounters owner-private temporary
  storage restrictions on this Windows session. The release source inclusion
  rules explicitly retain the fixtures, documentation, and lock files. The
  direct setuptools command built the source distribution and then built the
  wheel from its verified extraction in a clean, locked environment. This
  local alternate build uses setuptools' deprecated command entry point.

## Official experiment status

The pinned Hugging Face URL could not be reached by the workspace. No dataset
bytes or repository task were acquired. The [provenance manifest](BENCHMARK_PROVENANCE.json)
records the expected revision, file length and SHA-256 separately from the
acquisition outcome. The [four evaluator controls](EVALUATOR_CONTROL_REPORT.md)
and the [first model experiment](FIRST_MODEL_EXPERIMENT.md) remain blocked.
There are no live benchmark results or signed external evaluation records.
The [Linux worker guide](LINUX_WORKER_SETUP.md) and
[blocker register](REMAINING_BLOCKERS.md) record the outstanding requirements.

## Reproduce the local release build

Use CPython 3.12.13, Git, and the appropriate clean hash-locked environment.
From a clean source checkout, build the source distribution into a fresh
output directory. Extract it to a fresh directory before building the wheel.

```sh
python -c "from setuptools import setup; setup(script_args=['sdist', '--dist-dir', 'dist'])"
python -m tarfile -e dist/frontierbridge_local-0.5.2.tar.gz source-check
cd source-check/frontierbridge_local-0.5.2
python -c "from setuptools import setup; setup(script_args=['bdist_wheel', '--dist-dir', '../../dist'])"
```

Install the wheel in a fresh environment and run
`python -I -m frontierbridge.checkpoint preflight` from outside the checkout.
