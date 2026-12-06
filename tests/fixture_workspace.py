"""Scratch space for test-created, non-sensitive fixtures."""

from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from shutil import rmtree
from tempfile import gettempdir
from uuid import uuid4


@contextmanager
def public_test_directory() -> Generator[Path, None, None]:
    """Allocate only for synthetic fixtures, never for evaluator data or real keys."""
    directory = Path(gettempdir()) / f"frontierbridge-public-test-{uuid4().hex}"
    directory.mkdir()
    try:
        yield directory
    finally:
        rmtree(directory)
