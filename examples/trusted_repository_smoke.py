"""Run the reviewed repository regression fixture and its two authored patches."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Final, TypedDict

FIXTURE: Final = Path(__file__).resolve().parent / "repository_fixture"
EXPECTED_FILES: Final = {
    "target/frontierbridge/__init__.py",
    "target/frontierbridge/ledger.py",
    "verifier/test_ledger.py",
    "known_fix.diff",
    "incomplete_fix.diff",
}
EXPECTED_FAILURE: Final = "__main__.LedgerRegression.test_nonstring_id_cannot_settle_string_reservation"
CONTROLS: Final = (
    ("original", None),
    ("incomplete", "incomplete_fix.diff"),
    ("corrected", "known_fix.diff"),
)


class RegressionRecord(TypedDict):
    arm: str
    passed: bool
    expected: bool
    exit_code: int
    tests: int
    failures: list[str]
    errors: int
    skipped: int
    log: str


class SmokeReport(TypedDict):
    kind: str
    records: list[RegressionRecord]
    certified: bool
    warning: str


@contextmanager
def _workspace(workdir: Path | None) -> Generator[Path, None, None]:
    """Reserve a fresh local directory for the bundled public fixture."""
    if workdir is None:
        with tempfile.TemporaryDirectory() as directory:
            yield Path(directory)
        return
    workdir = workdir.resolve()
    workdir.mkdir()
    yield workdir


def _check_fixture() -> None:
    """Ensure only the reviewed files and patch bytes reach this host-only runner."""
    approved = json.loads((FIXTURE / "trusted_hashes.json").read_text(encoding="utf-8"))
    if set(approved) != EXPECTED_FILES:
        raise ValueError("unexpected trusted file manifest")
    for relative, expected in approved.items():
        if hashlib.sha256((FIXTURE / relative).read_bytes()).hexdigest() != expected:
            raise ValueError(f"trusted fixture changed: {relative}")
    target_files = {
        path.relative_to(FIXTURE).as_posix()
        for path in (FIXTURE / "target").rglob("*")
        if path.is_file()
    }
    if target_files != {path for path in EXPECTED_FILES if path.startswith("target/")}:
        raise ValueError("unexpected target files")


def _run_control(directory: Path, label: str, patch_name: str | None) -> RegressionRecord:
    """Apply the authored patch and require the precise assertion outcome."""
    repo = directory / "repo"
    databases = directory / "databases"
    databases.mkdir(parents=True)
    shutil.copytree(FIXTURE / "target", repo)
    env = {
        "PATH": os.environ.get("PATH", os.defpath),
        "GIT_CEILING_DIRECTORIES": str(directory),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "PYTHONPATH": str(repo),
        "PYTHONDONTWRITEBYTECODE": "1",
        "FRONTIERBRIDGE_FIXTURE_DATABASES": str(databases),
    }
    if os.name == "nt" and "SystemRoot" in os.environ:
        env["SystemRoot"] = os.environ["SystemRoot"]
    if patch_name is not None:
        patch_path = str(FIXTURE / patch_name)
        for flags in (["--check"], []):
            subprocess.run(
                ["git", "apply", *flags, "--", patch_path],
                cwd=repo, env=env, check=True, timeout=10, capture_output=True,
            )
    result = subprocess.run(
        [sys.executable, "-P", str(FIXTURE / "verifier/test_ledger.py")],
        cwd=repo, env=env, capture_output=True, text=True, timeout=15, check=False,
    )
    summary = json.loads(result.stdout)
    expected = label == "corrected"
    expected_failures = [] if expected else [EXPECTED_FAILURE]
    expected_exit = 0 if expected else 10
    if summary != {"tests": 3, "failures": expected_failures, "errors": 0, "skipped": 0}:
        raise RuntimeError(f"unexpected assertion outcomes for {label}: {summary}")
    if result.returncode != expected_exit:
        raise RuntimeError(f"unexpected verifier exit for {label}: {result.returncode}")
    return {
        "arm": label, "expected": expected, "passed": result.returncode == 0,
        "exit_code": result.returncode, "tests": summary["tests"], "failures": summary["failures"],
        "errors": summary["errors"], "skipped": summary["skipped"], "log": result.stderr,
    }


def smoke(*, workdir: Path | None = None) -> SmokeReport:
    """Run the public fixture. A supplied fresh work directory is retained."""
    _check_fixture()
    with _workspace(workdir) as directory:
        records = [
            _run_control(directory / label, label, patch_name) for label, patch_name in CONTROLS
        ]
    return {
        "kind": "trusted_authored_repository_regression",
        "records": records,
        "certified": False,
        "warning": "Host-only reviewed fixture with authored patches.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workdir", type=Path, help="fresh directory for public fixture outputs")
    arguments = parser.parse_args()
    print(json.dumps(smoke(workdir=arguments.workdir), indent=2))
