# FrontierBridge v0.5 Phase A setup report

December 6, 2026

**Readiness for Phase B: blocked.** The checkout runs local development
commands with a hash-locked Windows Python environment. The complete test suite
and external benchmark infrastructure still require validation on a supported
Linux worker. The original source was checkpointed at
`6d8c280a7faf0730ebe303c9fd98d9faebc4141a` before edits.

## Environment

| Component | Recorded result |
| --- | --- |
| Host | Windows 10 Home 22H2 x64, build 19045.6466 |
| Hardware | Intel Core i7-7500U, 4 logical processors, 11.9 GiB usable RAM, GeForce 930MX with 2 GiB VRAM |
| Resource snapshot | 2.0 GiB RAM available at inventory, approximately 23.2 GiB free on the project volume during preflight |
| Python | CPython 3.11.16, 3.12.13 and 3.14.5 launched. The locked dev environment uses 3.12.13 in `.venv312`. |
| Git and uv | Git 2.51.0.windows.2 and uv 0.12.5 used. Git initial commit, index, integrity and ignore checks passed. |
| Virtualization | WSL 3.0.5.0 and kernel package 6.18.58.1-1 reported by `wsl --version`. WSL status and distro enumeration returned `E_ACCESSDENIED`. No runnable WSL2 distro or virtualization support was confirmed. |

## Setup and execution evidence

| Capability | Status | Evidence |
| --- | --- | --- |
| Python development dependencies | Installed and execution verified | Hash-enforced offline sync installed 13 packages. Cryptography 51.0.1, pytest 9.1.1, Ruff 0.16.10, basedpyright 1.40.2 and setuptools 84.2.1 are the direct pins. uv found compatible installed dependencies and regenerated the same dependency pins and hashes. |
| FrontierBridge | Implemented and imported from source | Existing CLI and package modules work from the checkout. Setuptools could not build the editable wheel because it could not access its private temp directory. |
| SQLite and artifact storage | Execution verified | Wrote and reopened a real budget ledger, settled a pending reservation, and verified persistence. Wrote and verified a hash of a local artifact in the ignored storage path. |
| Ed25519 evidence | Execution verified | Signed and verified a public fixture with the project attestation API and rejected a tampered record. The disposable keys were deleted. An in-memory primitive check also passed. |
| Offline demo and CLI | Execution verified with authored fixtures | Scripted demo completed twice with the same plan digest, metrics and costs. Timing-dependent record digests differed. Authored expression smoke produced six passes for the known fixes and zero for the known bugs. Manifest validation and paired fixture comparison ran. |
| Repository regression | Attempted, blocked | Reviewed fixture sources and both patches passed hash and Git patch-application checks. The verifier could not open private temporary directories for its three SQLite tests. The corrected arm remains unverified. |
| Docker daemon and containers | Blocked | No Docker CLI, standard Docker Desktop binary, or Docker daemon pipe was visible. No container was created. Network restrictions, CPU/RAM limits, filesystem isolation and cleanup remain unverified. The Linux probe's embedded Python parsed. Git Bash could not start in this session. |
| SWE-bench and Mini-SWE-Agent | Implemented adapters, fixture-tested; installation blocked | Offline resolution found no cached distributions. PyArrow was also unavailable. Official harness imports, Mini API compatibility and real external evaluation remain unverified. |
| Harbor | Documentation reviewed | Optional architectural baseline. The v0.5 evaluation path invokes SWE-bench directly. |
| Dataset | Pinned upstream metadata confirmed; acquisition blocked | The upstream pointer confirms the byte count and SHA-256. The workspace could not reach the exact file URL. Rights clearance and data-level validation are pending. No rows were downloaded or substituted. |
| Project configuration | Configured and verified locally | Blank credential template, verified ignore patterns for credentials and private artifacts, and LF-preserved shell/lock and byte-preserved fixture files. |
| Providers | Offline fixture available; live configuration absent | The OpenAI Responses adapter uses an injected client and archived mock tests. Anthropic is an optional upstream Mini provider configuration. Neither credential was present and zero model requests were made. |

The machine-executed fixture checks verify the corresponding local paths only.
The old mocked external adapters, fixture predictions and report imports provide
no evidence of external sandbox protection or model performance.

The v0.5 official adapter expects a healthy Linux Docker socket and a clean
evaluator checkout at the manifest's exact Git revision. The Mini adapter records
an expected upstream revision, while confirmation of the installed revision and
provider billing requires operator-side controls. The existing manual Docker
workflow builds from a development image tag. The project license is still
proposed in the blueprint. These gaps affect reproducible or public evaluation.

## Tests and audits

The Windows CPython 3.12.13 run started all **129** existing tests.
**65 passed, 60 errored, and 4 skipped**. There were 115 error events because
some tests also failed while cleaning up. The four skips were existing POSIX
conditions. Error events ended in file permissions or SQLite's inability to
open its database. The private-directory failure reproduced on all three Python
versions with both project-local and alternate writable temp roots. Ordinary
project files and SQLite databases were accessible. No tests or assertions were
changed. The older v0.5 archive reported 129 passes on its original host.

The dependency metadata check, lock regeneration, Git integrity and ignore
checks passed. Ruff and basedpyright ran with repository-wide diagnostics.
Ruff passed on the new Python preflight. The vulnerability audit could not get
package metadata through the workspace network, so vulnerability clearance
remains pending. See [test report](TEST_REPORT.txt) for the diagnostic scope.

The demo now accepts an optional fresh working directory for its public fixture
databases. This made the existing demo runnable without changing Windows ACLs.
The trusted fixture keeps its original tests and hash checks. General library
compatibility, editable installation and a clean Linux dependency resolution
remain separate validation tasks.

## Phase B readiness

The open gates are a clean full test run, dependency vulnerability screening,
an execution-verified Linux Docker worker, reviewed and locked external
packages, and acquisition and separation of the license-reviewed SWE-bench Lite
development subset. Paid provider validation is gated on explicit spend
authorization and a verified budget. Phase B has not started.

See the [environment manifest](ENVIRONMENT_MANIFEST.json),
[platform setup instructions](docs/PHASE_A_SETUP.md), and
[dataset provenance and subset plan](docs/PHASE_A_DATASET.md).
