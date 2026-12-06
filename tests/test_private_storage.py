"""Regression tests for evaluator storage and restricted Windows tokens."""

import os
import stat
import unittest
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import patch
from uuid import uuid4

from frontierbridge.private_storage import (
    PrivateStorageUnavailable,
    create_private_directory,
)
from tests.fixture_workspace import public_test_directory


class PrivateStorageTests(unittest.TestCase):
    def test_native_private_creation_or_explicit_permission_error(self) -> None:
        target = Path(gettempdir()) / f"frontierbridge-private-probe-{uuid4().hex}"
        try:
            create_private_directory(target)
        except PrivateStorageUnavailable as error:
            if os.name != "nt":
                raise
            self.assertIn("private evaluator directory", str(error))
            self.assertIsInstance(error.__cause__, PermissionError)
        else:
            try:
                self.assertTrue(target.is_dir())
                if os.name == "posix":
                    self.assertEqual(stat.S_IMODE(target.stat().st_mode) & 0o077, 0)
            finally:
                target.rmdir()

    def test_existing_folder_is_never_reused(self) -> None:
        with public_test_directory() as directory, self.assertRaises(FileExistsError):
            create_private_directory(directory)

    def test_private_acl_denial_never_uses_inherited_permissions(self) -> None:
        target = Path("private-evaluator")
        with (
            patch.object(Path, "mkdir", autospec=True) as make,
            patch("frontierbridge.private_storage.os.scandir", side_effect=PermissionError),
            patch.object(Path, "rmdir", autospec=True) as remove,
            self.assertRaises(PrivateStorageUnavailable),
        ):
            create_private_directory(target)
        make.assert_called_once_with(target, mode=0o700)
        remove.assert_called_once_with(target)
