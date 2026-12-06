"""Create evaluator workspaces with OS-enforced private access."""

from __future__ import annotations

import os
import stat
import sys
from pathlib import Path


class PrivateStorageUnavailable(PermissionError):
    """The current platform or process cannot use owner-private storage."""


def create_private_directory(path: Path) -> None:
    """Create a fresh private directory and fail before using an inaccessible one."""
    if os.name == "nt":
        version = sys.version_info[:3]
        minimum = (3, 11, 10) if version[:2] == (3, 11) else (3, 12, 5)
        if sys.implementation.name != "cpython" or version < minimum:
            raise PrivateStorageUnavailable(
                "A patched CPython with Windows private-directory ACL support is required",
            )

    path.mkdir(mode=0o700)
    try:
        # Probe the Windows ACL before creating any data. POSIX also verifies mode bits.
        with os.scandir(path):
            if os.name == "posix" and stat.S_IMODE(path.stat().st_mode) & 0o077:
                raise PermissionError("Group or other principals can access the directory")
    except PermissionError as error:
        message = f"Cannot access the private evaluator directory {path}"
        try:
            path.rmdir()
        except OSError:
            message += "; an empty directory may require administrator cleanup"
        raise PrivateStorageUnavailable(message) from error
