# Linux worker setup

**Status: prepared, execution pending.** This workspace had no connected Linux
worker or Git remote. Docker and usable WSL2 remained unverified from the
previous checkpoint. No new Docker or WSL platform installation was attempted.
The prepared workflows have not run on a hosted runner.

| Environment | Finding |
| --- | --- |
| Existing Linux or Docker host | No authorized connection, endpoint, or runner was provided. |
| Local WSL2 | Previous WSL enumeration returned access denied. The recovery used the existing Windows environment. |
| GitHub-hosted Linux | The workflow targets `ubuntu-24.04`. No repository remote was configured and no publication was authorized. |
| Disposable VM | Requires an existing authorized VM or separate authorization for any cost. No VM was provisioned. |

GitHub lists standard public x64 Linux runners at 4 vCPU, 16 GB RAM and 14 GB SSD.
The manual workflow covers the small, authored container fixture. SWE-bench
image pulls and packaging can consume more storage. Measure the actual free
capacity before a benchmark run and use a dedicated worker for the official
evaluator. [GitHub runner specifications](https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/choose-the-runner-for-a-job)

## Worker requirements

Use an authorized disposable x86-64 VM with glibc 2.34 or newer, CPython
3.12.13, Git, Docker Engine with a local Linux socket, cgroup v2, and network
access to the approved Python, dataset, and image registries during staging.
Start planning one task with 4 vCPU, 16 GB RAM and 80 GB free disk. These are
planning allowances. Measure the selected task's requirements and stop if the
authorization or resources are insufficient. Record kernel, Docker client and
server, CPU, RAM, free disk before and after, and image digests.

Use separate evaluator and agent workers or separately provisioned disposable
VMs with independent access controls. The evaluator stores the dataset, oracle,
reports, and signing key. The agent receives only the reviewed issue, pre-fix
repository, and permitted tools. Pin and review the evaluator and agent's source,
dependency closures and images before use. Do not mount the host Docker socket,
credentials, or evaluator directories inside task containers. Use approved,
limited registry access during staging and verify network restrictions during
task execution. Keep signing keys separate from task output and logs.

## Validate the source checkout

Run from the extracted source on the Linux worker. Create the environment with
a reviewed Python and uv installation.

```sh
uv venv --python 3.12.13 .venv
uv pip sync --only-binary=:all: --require-hashes --python .venv/bin/python requirements-linux-x86_64-py312.lock
uv pip check --python .venv/bin/python
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m scripts.dependency_evidence advisories requirements-linux-x86_64-py312.lock
uname -m
free -m
df -h /
docker version
```

For the authored container test, have a reviewer select a Docker Hub Python
manifest digest for a compatible amd64 image. Pass its `python@sha256:…` reference
to the manual workflow or the `PYTHON_IMAGE` build argument. Record the resolved
local image ID. Run `bash scripts/container-preflight.sh sha256:LOCAL_IMAGE_ID`,
then run the fixture controls in `docs/REPOSITORY_EVALUATION.md`. The image's
Git installation uses apt and is a development dependency. Record its resolved
version. For an independently reproducible research image, pin a reviewed
package snapshot as well as the base and final image digests.

## Prepare the official evaluation

On the authorized evaluator worker, verify the acquisition rights and the selected
repository's license and terms. Use a fresh owner-private directory and
`umask 077` before fetching the pinned dev file. Verify the Parquet checksum
before parsing it. Keep the full file and extracted oracle fields evaluator-only.
Record one selected task and its exact pre-fix revision. The separate
[evaluator report](EVALUATOR_CONTROL_REPORT.md) defines the four controls.
The [v0.5 execution guide](docs/V05_EXECUTION_GUIDE.md) covers the current
operator CLI. Reproduce from a fresh worker after all four control outcomes
are independently checked.
