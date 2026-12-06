# Phase A setup instructions

The approved [Master Blueprint](../MASTER_BLUEPRINT.md) governs development and
external evaluation. Start from the directory containing `pyproject.toml`.

## Windows development

Use Git and uv. The verified toolchain uses CPython 3.12.13 and uv 0.12.5 on
Windows x64. The core package also declares Python 3.11 support, but the installed
CFFI wheel in this session was for 3.12.

```powershell
uv python install 3.12.13
uv venv --python 3.12.13 .venv312
$fbPython = '.venv312\Scripts\python.exe'
uv pip sync requirements-phase-a-win-amd64-py312.lock --python $fbPython --require-hashes --only-binary ':all:'
uv pip check --python $fbPython
& $fbPython -m scripts.preflight --check-dataset-connection
& $fbPython -m unittest discover -s tests -v
```

Use `--offline --cache-dir .uv-cache` with uv when that cache has the locked
wheels. When a Python process can create and reopen its private temp directories,
an editable install can be built with the locked setuptools:

```powershell
uv pip install --python $fbPython --no-build-isolation --no-deps -e .
```

The checkout's CLI works as `& $fbPython -m frontierbridge` from its root.
The preflight reports private temp access separately and exits with status 1 if
an essential host check fails. Its dataset connection flag attempts an HTTP HEAD
against the pinned file URL.

Use fresh ignored work paths for each recorded run:

```powershell
New-Item -ItemType Directory -Force .phase-a/artifacts | Out-Null
& $fbPython -m examples.development_demo --workdir .phase-a/artifacts/demo-01
& $fbPython -m frontierbridge smoke-probes --journal .phase-a/artifacts/smoke-01.sqlite --run-id smoke-01
```

The authored Git regression and the worker pipe tests run in a POSIX
environment. For Windows virtualization, check `wsl --version`, `wsl --status`,
`wsl --list --verbose` and `docker version` from an authorized session. Use
[Microsoft's WSL installation instructions](https://learn.microsoft.com/en-us/windows/wsl/install)
and [Docker's current Windows requirements](https://docs.docker.com/desktop/setup/install/windows-install/).

## Linux development and disposable evaluation workers

Run on a supported Linux VM. Use the same Python and uv versions where available.
The Windows lock was produced with Windows dependency markers. Resolve, review,
and retain a separate Linux lock before relying on the Linux environment:

```bash
uv python install 3.12.13
uv venv --python 3.12.13 .venv
uv pip compile requirements-phase-a.in --python .venv/bin/python \
  --only-binary :all: --generate-hashes -o requirements-phase-a-linux.lock
uv pip sync requirements-phase-a-linux.lock --python .venv/bin/python \
  --only-binary :all: --require-hashes
.venv/bin/python -m scripts.preflight --check-dataset-connection
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m examples.trusted_repository_smoke
```

Keep the operator's evaluator VM and agent VM separate. Use a Linux Docker
daemon on the local Unix socket and cgroup v2. On a dedicated VM, run the
following with the reviewed, locally available Python smoke image ID. The image
must include `/usr/local/bin/python` and support UID/GID 65532. The script
checks loopback-only networking, CPU and memory limits, the unprivileged
identity, read-only root, writable tmpfs, absence of mounts other than tmpfs,
and cleanup. Use the bundled [repository evaluation guide](REPOSITORY_EVALUATION.md)
for the trusted patch smoke after the container preflight passes.

```bash
bash scripts/container-preflight.sh 'sha256:REPLACE_WITH_REVIEWED_LOCAL_IMAGE_ID'
```

The candidate external package versions are PyArrow 23.0.1, SWE-bench 4.1.0
and Mini-SWE-Agent 2.0.0. These are starting points for source and API review.
Pin full reviewed Git revisions for both upstream checkouts and lock each VM's
transitive dependencies and artifacts before installation and use. Check the
documented module and entry points, then complete the original
[v0.5 runbook](V05_EXECUTION_GUIDE.md). Harbor is a blueprint baseline option.
The current v0.5 SWE-bench adapter invokes the official harness directly.

## Dataset and credentials

The [dataset plan](PHASE_A_DATASET.md) records the exact snapshot and separation
rules. Use the checkpoint fetch command on the evaluator VM after dataset and
source rights review. Retain the original file there and transfer only the
public task view approved for the agent VM. The project's POSIX private-file
mode settings are intended for those evaluator-side paths.

Keep provider keys in an operator-managed secret store outside the checkout.
`.env.example` documents the supported names. The application does not load a
dotenv file automatically. Leave provider credentials unset for all Phase A
commands. The existing Mini job requires an explicit positive `--budget-cents`.
A future paid run also requires separate spend authorization, a verified pricing
manifest, a provider-side cap, and usage reconciliation. Keep keys and evaluator
material out of images, containers, logs, and uploaded artifacts.

## Upstream documentation

- [uv locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)
- [SWE-bench evaluation](https://www.swebench.com/SWE-bench/guides/evaluation/)
- [Mini-SWE-Agent quick start](https://mini-swe-agent.com/latest/quickstart/)
- [Harbor quick start](https://docs.harborframework.com/getting-started/quick-start)
- [PyArrow installation](https://arrow.apache.org/docs/python/install.html)
- [Docker run reference](https://docs.docker.com/reference/cli/docker/container/run/)
