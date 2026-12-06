"""Reviewed container adapter. It receives a patch and one input, never an oracle."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path("/opt/frontierbridge")
WORK = Path("/work")


def main() -> int:
    os.umask(0o077)
    payload = json.load(sys.stdin)
    source = WORK / "repo"
    shutil.copytree(ROOT / "target", source)
    entrypoint = (ROOT / "entrypoint").read_text(encoding="utf-8").strip()
    environment = {
        "PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp", "LANG": "C.UTF-8",
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
    }
    if payload["patch"]:
        patch = WORK / "candidate.diff"
        patch.write_bytes(payload["patch"].encode())
        for mode in (["--check"], []):
            result = subprocess.run(
                ["git", "apply", *mode, "--", str(patch)], cwd=source, env=environment, check=False,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            )
            if result.returncode:
                sys.stderr.buffer.write(result.stdout)
                return 11
    result = subprocess.run(
        [sys.executable, "-E", "-s", "-B", entrypoint], cwd=source, env=environment,
        input=json.dumps(payload["input"], allow_nan=False).encode(), check=False,
    )
    return 12 if result.returncode else 0


if __name__ == "__main__":
    raise SystemExit(main())
