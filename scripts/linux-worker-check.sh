#!/usr/bin/env bash
# Run from the operator's FrontierBridge source tree on an authorized Linux VM.
set -euo pipefail
[[ ${OSTYPE:-} == linux* && $(uname -m) == x86_64 ]]
python_version=3.12.13
env_dir=.venv-research-linux
lock=requirements-linux-x86_64-py312.lock
uv venv --python "$python_version" "$env_dir"
uv pip sync --require-hashes --only-binary=:all: --python "$env_dir/bin/python" "$lock"
uv pip check --python "$env_dir/bin/python"
PATH="$PWD/$env_dir/bin:$PATH"
python --version
python -m scripts.dependency_evidence inventory "$lock"
python -m unittest discover -s tests -v
bash scripts/linux-private-preflight.sh
