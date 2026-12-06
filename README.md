# FrontierBridge

FrontierBridge is an experimental toolkit for checking code fixes produced by
AI coding agents. Give an agent a bug report and a copy of the code. Collect the
agent's patch, which is a list of its edits. FrontierBridge checks the patch
against the assignment and lets a separate evaluator run the tests.

The research question is practical: does a change to the instructions help an
agent fix more bugs? For example, compare a normal prompt with the same prompt
plus “reproduce the bug before editing.” Give both sessions the same starting
code and score them against the same tests.

## Choose a starting point

| If you want to… | Start here |
| --- | --- |
| See FrontierBridge work in a few minutes | [Run the offline demo](#run-the-offline-demo) |
| Give Codex or another coding agent a real practice task | [Export and check a practice patch](#export-and-check-a-practice-patch) |
| Verify the source on your machine | [Install the test environment](#install-the-test-environment) |
| Run a scored experiment | [Set up an independent evaluator](#set-up-an-independent-evaluator) |

## Prepare your terminal

Clone this repository or download and extract its source. Open a terminal in
the folder that contains `pyproject.toml`. You need Python 3.11 or later for the
basic CLI. The pinned development and evaluation environment uses **CPython
3.12.13 on x86-64**. Install Git for the repository examples and patch workflow.

The examples below use `python`. If your terminal uses `python3`, substitute
that command. If you created the verified virtual environment below, use its
Python executable. From PowerShell that is `./.venv/Scripts/python.exe`, and from
a Linux shell it is `./.venv/bin/python`.

```text
python --version
git --version
python -m frontierbridge --help
```

## Run the offline demo

From the source folder, run:

```text
python -m frontierbridge smoke-probes --journal frontierbridge-demo.sqlite --run-id quickstart-1
python -m frontierbridge inspect-journal frontierbridge-demo.sqlite
```

Look for `pass_counts`. The six authored bugs should yield zero passes and the
six known fixes should all pass. The second command reads the record saved in
the SQLite journal. Use a new run ID if you repeat the run in the same journal.

This demo uses bundled examples and runs without Docker, a model account, or
an API key. To see Git patches instead of expressions, run the bundled ledger
fixture in a new directory:

```text
python -m examples.trusted_repository_smoke --workdir ledger-demo-01
```

In its JSON output, the original and incomplete repair should each have
`passed: false`. The corrected version should have `passed: true`. Each arm has
three tests. Use a different directory name for each run. This fixture runs
the bundled source and authored patches on the host.

## Export and check a practice patch

The [classroom booking example](examples/practice_booking/issue.md) gives a
coding agent a small boundary bug. Two bookings that meet at 10:00 should both
be allowed. The example and its tests are public teaching material.

### 1. Export a solver task

Run these from the FrontierBridge source folder. Use a fresh run directory
and ID:

```text
mkdir artifacts
mkdir artifacts/booking-01
python -m frontierbridge manual-export examples/practice_booking artifacts/booking-01/task.zip artifacts/booking-01/assignment.json --treatment baseline --run-id booking-01
```

You can skip creating `artifacts` if it already exists. The ZIP contains
`ISSUE.md`, `INSTRUCTIONS.md`, `task.json`, and the starting code under `repo/`.
Keep `assignment.json` on the evaluator side. Extract only the ZIP to a fresh
folder outside the FrontierBridge source tree and open your terminal there.

### 2. Give the task to a coding agent

In the extracted folder, save the starting code in Git so you can capture the
agent's changes:

```text
git -C repo init
git -C repo config core.autocrlf false
git -C repo add -- .
git -C repo -c user.name=FrontierBridge -c user.email=frontierbridge@invalid commit -m "Starting code"
```

Open the extracted folder in a fresh local Codex session, or start your coding
agent from that folder. Give it this prompt:

> Read `ISSUE.md`, `INSTRUCTIONS.md`, and `task.json`. Follow the instructions
> in the task package. Edit only the allowed files inside `repo/` and leave the
> edits uncommitted so I can export the patch.

When the agent finishes, return to the same terminal folder:

```text
git --no-pager -C repo diff --no-ext-diff --src-prefix=a/ --dst-prefix=b/ --output=../candidate.diff HEAD --
```

Git saves `candidate.diff` alongside `ISSUE.md`. Record the submitted file's
SHA-256 before transferring it. In PowerShell use
`(Get-FileHash ./candidate.diff -Algorithm SHA256).Hash.ToLowerInvariant()`.
On Linux use `sha256sum candidate.diff` and record the first field.

### 3. Import the patch in FrontierBridge

Copy the exact `candidate.diff` to `artifacts/booking-01/` in the FrontierBridge
source tree. In the same run directory, create `model.json` with the agent's
actual displayed model, interface, and a unique session ID. Leave unknown
telemetry as JSON `null`:

```json
{
  "model": "REPLACE_WITH_DISPLAYED_MODEL",
  "provider": null,
  "harness": "REPLACE_WITH_AGENT_INTERFACE",
  "session_id": "REPLACE_WITH_UNIQUE_SESSION_ID",
  "configuration": {},
  "input_tokens": null,
  "output_tokens": null,
  "cost_usd": null
}
```

From the FrontierBridge source folder, replace `PASTE_SHA256_HERE` with the
checksum recorded on the solving side:

```text
python -m frontierbridge manual-import examples/practice_booking artifacts/booking-01/task.zip artifacts/booking-01/assignment.json artifacts/booking-01/candidate.diff artifacts/booking-01/model.json artifacts/booking-01/submission.json --sha256 PASTE_SHA256_HERE
```

A nonempty patch accepted at intake gets the status
`imported_pending_evaluation`. FrontierBridge has checked its assignment,
checksum, and allowed file paths. The test verdict comes in the evaluation
step. The [seven practice tests](examples/practice_booking/checks/test_booking.py)
are available to try the original source or a reviewed practice patch locally.
From the extracted task's
`repo/` directory, use
`python -m unittest discover -s "ABSOLUTE_PATH_TO_PRACTICE_BOOKING_CHECKS" -v`
with the absolute path to that tests folder. The original code passes five
checks and fails the two back-to-back cases. A valid fix should pass all seven.

## Set up an independent evaluator

Run candidate code on an authorized disposable x86-64 Linux VM with cgroup v2,
a local Docker socket, and the reviewed image. Follow the
[manual experiment guide](MANUAL_EXPERIMENT_GUIDE.md) for the exact staging,
control, and scoring commands. Keep hidden tests, expected outputs, reference
patches, private dataset material, and receipts with the evaluator.

| Command | What it does |
| --- | --- |
| `manual-stage-image` | Builds the evaluator image for the pinned task. |
| `manual-control` | Runs the original and known repair to validate the evaluator and its test cases. |
| `manual-evaluate` | Evaluates an imported submission in disposable containers and records each case and cleanup. |

Before scoring, verify that the original fails the relevant behavior and the
known repair passes. A separate reviewer reproduces the controls. For a
comparison, use fresh sessions with the same model, budget, tools, and task
snapshot. Change just the instruction under study. Retain empty submissions
and infrastructure failures in the study record. See the
[original benchmark specification](ORIGINAL_BENCHMARK_SPECIFICATION.md)
for the task design and paired study.

## Install the test environment

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run
the commands for your platform from the FrontierBridge source folder. These
locks pin the development dependencies and verify their hashes.

**Windows PowerShell**

```powershell
uv venv --python 3.12.13 .venv
uv pip sync --python ./.venv/Scripts/python.exe --require-hashes --only-binary=:all: requirements-windows-x86_64-py312.lock
uv pip check --python ./.venv/Scripts/python.exe
./.venv/Scripts/python.exe -m unittest discover -s tests -v
```

**Linux or Ubuntu on WSL 2**

```bash
uv venv --python 3.12.13 .venv
uv pip sync --python .venv/bin/python --require-hashes --only-binary=:all: requirements-linux-x86_64-py312.lock
uv pip check --python .venv/bin/python
.venv/bin/python -m unittest discover -s tests -v
```

On the disposable evaluator, [Linux worker setup](LINUX_WORKER_SETUP.md)
also covers the separate-account storage probe and Docker preflight.

## Verified status

| Area | Evidence |
| --- | --- |
| Windows | 145 tests passed and three POSIX-only tests were skipped. |
| Ubuntu 26.04 on WSL 2 | All 148 tests passed and all 12 locked dependencies passed their consistency check. |
| Trusted Docker fixture | The incomplete repair failed and the known repair passed. Cleanup was confirmed for both runs. |
| Model benchmarking | The independent scored pilot, external benchmark evaluation, and model comparisons remain pending. |
| Release checks | GitHub-hosted workflows and the online dependency advisory screen remain to be verified. |

See the [experimental recovery report](EXPERIMENTAL_RECOVERY_REPORT.md) for
the commands, evidence, and remaining milestones. The
[dependency audit](DEPENDENCY_AUDIT.md) records the scope of the lock files and
advisory screening. The [changelog](CHANGELOG.md) has version history.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| `No module named frontierbridge` | Run from the source folder that contains `pyproject.toml` and `frontierbridge/`. |
| `run ID already exists` or a file already exists | Use a new run ID and a new output directory. FrontierBridge keeps earlier receipts and outputs. |
| The patch is empty | Confirm the agent edited the right extracted copy and left the edits uncommitted. Check `git -C repo status --short`. |
| The patch fails intake | Check the original assignment ZIP, the checksum, and the allowed paths. Re-export from Git so the patch keeps its original LF line endings. |
| Docker worker unavailable | Use the disposable Linux evaluator described in the manual guide. The offline demos run separately without it. |

## License and repository contents

Original FrontierBridge code, documentation, and public examples are under
the [Apache License 2.0](LICENSE). See [NOTICE](NOTICE) and
[license scope](docs/LICENSE_STATUS.md). Keep credentials, raw datasets,
private evaluator materials, and run logs outside the public repository.
