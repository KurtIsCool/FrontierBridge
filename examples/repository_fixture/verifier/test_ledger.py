"""Independent regression checks for v0.3's SQLite ledger identifier bug."""
import json
import os
import tempfile
import unittest
from pathlib import Path

from frontierbridge.ledger import Ledger


class LedgerRegression(unittest.TestCase):
    database: Path

    def setUp(self) -> None:
        public_fixture_dir = os.environ.get("FRONTIERBRIDGE_FIXTURE_DATABASES")
        if public_fixture_dir:
            self.database = Path(public_fixture_dir) / f"{self._testMethodName}.sqlite"
        else:
            directory = tempfile.TemporaryDirectory()
            self.addCleanup(directory.cleanup)
            self.database = Path(directory.name) / "ledger.sqlite"

    def test_nonstring_id_cannot_settle_string_reservation(self) -> None:
        ledger=Ledger(self.database,100)
        ledger.reserve('7',20)
        with self.assertRaises(ValueError):
            ledger.settle(7,10)
        self.assertEqual(ledger.snapshot(), {
            "cap": 100, "spent": 0, "pending": 20, "unsettled": 1, "halted": False,
        })

    def test_valid_string_id_settles(self) -> None:
        ledger=Ledger(self.database,100)
        ledger.reserve('7',20)
        ledger.settle('7',10)
        self.assertEqual(ledger.snapshot(), {
            "cap": 100, "spent": 10, "pending": 0, "unsettled": 0, "halted": False,
        })

    def test_unknown_string_id_rejected(self) -> None:
        ledger=Ledger(self.database,100)
        with self.assertRaises(ValueError): ledger.settle('missing',10)


if __name__ == "__main__":
    result = unittest.main(exit=False).result
    print(json.dumps({
        "tests": result.testsRun,
        "failures": [test.id() for test, _ in result.failures],
        "errors": len(result.errors),
        "skipped": len(result.skipped),
    }))
    if result.errors or result.skipped or result.testsRun != 3:
        raise SystemExit(12)
    raise SystemExit(0 if result.wasSuccessful() else 10)
