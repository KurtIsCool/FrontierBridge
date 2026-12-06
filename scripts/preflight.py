# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
# Run from the project root with the selected environment: python -m scripts.preflight

"""Check the local environment without making provider calls or writing secrets."""

from __future__ import annotations

import argparse
import importlib
import json
import os
import platform
import shutil
import sqlite3
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Final
from uuid import uuid4

from frontierbridge.acquisition import URL
from frontierbridge.ledger import Ledger

PACKAGES: Final = (
    "cryptography",
    "pyarrow",
    "swebench",
    "minisweagent",
    "pytest",
    "ruff",
    "basedpyright",
)
ARTIFACTS: Final = Path(".phase-a/artifacts")


def command(*args: str) -> str:
    """Return output from a successful, bounded probe without exposing stderr."""
    try:
        result = subprocess.run(
            args, capture_output=True, text=True, errors="replace", timeout=20, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def check_import(module: str) -> str:
    """Distinguish missing modules from import failures."""
    try:
        importlib.import_module(module)
    except ModuleNotFoundError as error:
        return "missing" if error.name == module else "dependency_missing"
    except (ImportError, OSError, RuntimeError):
        return "import_failed"
    return "imported"


def private_temp_works() -> bool:
    """Check that a private temporary directory supports write and cleanup."""
    try:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "probe"
            path.write_bytes(b"probe")
            return path.read_bytes() == b"probe"
    except OSError:
        return False


def signing_works() -> bool:
    """Use a memory-only Ed25519 key and verify rejection of tampered data."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    message = b"FrontierBridge Phase A"
    key = Ed25519PrivateKey.generate()
    signature = key.sign(message)
    public_key = key.public_key()
    public_key.verify(signature, message)
    try:
        public_key.verify(signature, message + b"!")
    except InvalidSignature:
        return True
    return False


def storage_checks() -> tuple[bool, bool]:
    """Round-trip a content digest and verify a ledger persists after reopening."""
    if not command("git", "check-ignore", "--no-index", str(ARTIFACTS / "probe")):
        return False, False
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    payload = b"FrontierBridge public storage probe"
    key = uuid4().hex
    artifact = ARTIFACTS / f"preflight-{key}.bin"
    database = ARTIFACTS / f"preflight-{key}.sqlite"
    try:
        artifact.write_bytes(payload)
        artifact_ok = sha256(artifact.read_bytes()).digest() == sha256(payload).digest()
        ledger = Ledger(database, 100)
        ledger.reserve("probe", 15)
        restarted = Ledger(database, 100)
        pending_ok = restarted.snapshot()["pending"] == 15
        restarted.settle("probe", 7)
        ledger_ok = pending_ok and Ledger(database, 100).snapshot()["spent"] == 7
    finally:
        artifact.unlink(missing_ok=True)
        database.unlink(missing_ok=True)
    return artifact_ok, ledger_ok


def main() -> int:
    """Print safe JSON evidence and return a failure code for essential local checks."""
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument("--check-dataset-connection", action="store_true")
    check_dataset_connection = arguments.parse_args().check_dataset_connection is True
    imports = {module: check_import(module) for module in PACKAGES}
    artifact_ok, sqlite_ok = storage_checks()
    docker_os = command("docker", "version", "--format", "{{.Server.Os}}")
    dataset_http = ""
    if check_dataset_connection:
        dataset_http = command(
            "curl", "--silent", "--head", "--location", "--max-time", "12",
            "--output", os.devnull, "--write-out", "%{http_code}", URL,
        )
    git_head = command("git", "rev-parse", "--verify", "HEAD")
    private_temp = private_temp_works()
    signing = signing_works() if imports["cryptography"] == "imported" else None
    report = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "virtual_environment": sys.prefix != sys.base_prefix,
        "sqlite_version": sqlite3.sqlite_version,
        "cpu_logical": os.cpu_count(),
        "storage_free_bytes": shutil.disk_usage(".").free,
        "git_checkpoint": git_head or None,
        "private_temp": private_temp,
        "imports": imports,
        "docker_cli": bool(shutil.which("docker")),
        "docker_server_os": docker_os or None,
        "container_checks": "run scripts/container-preflight.sh on a dedicated Linux VM",
        "dataset_http_status": dataset_http or None,
        "dataset_connection_attempted": check_dataset_connection,
        "ed25519_sign_verify_and_reject_tampering": signing,
        "sqlite_restart_persistence": sqlite_ok,
        "artifact_round_trip": artifact_ok,
        "provider_key_present": {
            name: bool(os.environ.get(name)) for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY")
        },
        "model_requests": 0,
    }
    print(json.dumps(report, indent=2))
    return 0 if all((sys.prefix != sys.base_prefix, git_head, private_temp, artifact_ok, sqlite_ok,
                     signing is not False)) else 1


if __name__ == "__main__":
    sys.exit(main())
