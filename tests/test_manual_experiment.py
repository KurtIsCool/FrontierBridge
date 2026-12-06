"""Offline contract tests for the manual experiment path."""
import json
import subprocess
import sys
import unittest
import zipfile

from frontierbridge.manual import (
    INSTRUCTIONS,
    export_task,
    import_output,
    verify_submission,
)
from frontierbridge.manual_evaluation import case_outcome
from frontierbridge.worker import WorkResult
from tests.fixture_workspace import public_test_directory


class ManualExperimentTests(unittest.TestCase):
    def setUp(self):
        self.root = self.enterContext(public_test_directory())
        self.task = self.root / "sample"
        source = self.task / "source"
        source.mkdir(parents=True)
        (source / "app.py").write_bytes(b"STATUS = 'late'\n")
        (self.task / "issue.md").write_text("Return the status ready.", encoding="utf-8")
        (self.task / "reference.diff").write_text("private solution", encoding="utf-8")
        (self.task / "cases.json").write_text("private cases", encoding="utf-8")
        self.config = self.root / "model.json"
        self.config.write_text(json.dumps({
            "model": "declared-model", "provider": None, "harness": "chat session",
            "configuration": {"effort": None}, "input_tokens": None,
            "output_tokens": None, "cost_usd": None, "session_id": "external-17",
        }), encoding="utf-8")
        self.patch = self.root / "output.diff"
        self.patch.write_bytes(
            b"diff --git a/app.py b/app.py\n--- a/app.py\n+++ b/app.py\n"
            b"@@ -1 +1 @@\n-STATUS = 'late'\n+STATUS = 'ready'\n",
        )
        from frontierbridge.lab import digest
        from frontierbridge.repository import sha

        task = {"task_id": "sample", "repository": "sample", "category": "business",
                "files": {"app.py": sha((source / "app.py").read_bytes())},
                "editable_paths": ["app.py"], "python": "3.12.13", "entrypoint": "app.py",
                "issue_sha256": sha((self.task / "issue.md").read_bytes())}
        (self.task / "task.json").write_text(
            json.dumps({**task, "snapshot_sha256": digest(task["files"])}), encoding="utf-8",
        )

    def assign(self, treatment="baseline"):
        package = self.root / f"{treatment}.zip"
        receipt = self.root / f"{treatment}.json"
        export_task(self.task, treatment, treatment, package, receipt)
        return package, receipt

    def test_packages_differ_only_in_one_instruction(self):
        package, _ = self.assign()
        treatment, _ = self.assign("reproduce")
        with zipfile.ZipFile(package) as base, zipfile.ZipFile(treatment) as enhanced:
            self.assertEqual(set(base.namelist()), {"task.json", "ISSUE.md", "INSTRUCTIONS.md", "repo/app.py"})
            for member in ("task.json", "ISSUE.md", "repo/app.py"):
                self.assertEqual(base.read(member), enhanced.read(member))
            self.assertEqual(enhanced.read("INSTRUCTIONS.md"),
                             base.read("INSTRUCTIONS.md") + INSTRUCTIONS["reproduce"].encode())

    def test_import_binds_expected_patch_and_declared_model(self):
        package, receipt = self.assign()
        from frontierbridge.repository import sha

        record = import_output(self.task, package, receipt, self.patch,
                               sha(self.patch.read_bytes()), self.config)
        self.assertEqual(record["output_origin"], "manually_imported_model_output")
        self.assertEqual(record["identity_status"], "operator_declared")
        self.assertIsNone(record["model"]["input_tokens"])
        self.assertIsNone(record["model"]["cost_usd"])
        verify_submission(self.task, package, receipt, self.patch, record)
        self.patch.write_bytes(self.patch.read_bytes().replace(b"ready", b"other"))
        with self.assertRaises(ValueError):
            verify_submission(self.task, package, receipt, self.patch, record)

    def test_import_rejects_wrong_hash_or_changed_package(self):
        package, receipt = self.assign()
        from frontierbridge.repository import sha

        with self.assertRaises(ValueError):
            import_output(self.task, package, receipt, self.patch, "0" * 64, self.config)
        package.write_bytes(package.read_bytes() + b"changed")
        with self.assertRaises(ValueError):
            import_output(self.task, package, receipt, self.patch,
                          sha(self.patch.read_bytes()), self.config)

    def test_import_preserves_git_diff_with_missing_final_newline(self):
        from frontierbridge.repository import sha

        package, receipt = self.assign()
        checkout = self.root / "checkout"
        checkout.mkdir()
        app = checkout / "app.py"
        original = (self.task / "source" / "app.py").read_bytes()
        (checkout / "original").mkdir()
        (checkout / "original" / "app.py").write_bytes(original)
        app.write_bytes("STATUS = 'ready\u2028now'".encode())

        git = ["git", "-c", "core.autocrlf=false"]
        result = subprocess.run([*git, "diff", "--no-index", "--no-ext-diff", "--",
                                 "original/app.py", "app.py"], cwd=checkout, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 1, result.stderr)
        patch = result.stdout.replace(b"a/original/app.py", b"a/app.py", 2)
        self.patch.write_bytes(patch)
        marker = b"\\ No newline at end of file\n"
        self.assertTrue(patch.endswith(marker))
        app.write_bytes(original)
        subprocess.run([*git, "apply", "--check", "--", str(self.patch)], cwd=checkout,
                       capture_output=True, check=True, timeout=10)
        record = import_output(self.task, package, receipt, self.patch, sha(patch), self.config)
        self.assertEqual(verify_submission(self.task, package, receipt, self.patch, record), (patch, ["app.py"]))

        invalid = patch + marker
        self.patch.write_bytes(invalid)
        with self.assertRaisesRegex(ValueError, "unexpected end-of-file marker"):
            import_output(self.task, package, receipt, self.patch, sha(invalid), self.config)

    def test_case_judgment_uses_external_expected_behavior(self):
        response = WorkResult("completed", 0, b'{"count":true}', True, 0.2)
        self.assertEqual(case_outcome(response, {"count": 1}), "test_failure")
        self.assertEqual(case_outcome(response, {"count": True}), "pass")
        self.assertEqual(case_outcome(WorkResult("completed", 0, response.log, False, 0.2),
                                      {"count": True}), "infrastructure_error")
        self.assertEqual(case_outcome(WorkResult("completed", 12, b"", True, 0.2),
                                      {"count": True}), "candidate_runtime_error")
        self.assertEqual(case_outcome(WorkResult("completed", 125, b"", True, 0.2),
                                      {"count": True}), "infrastructure_error")

    def test_source_mutation_blocks_export(self):
        (self.task / "source" / "app.py").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.assign()

    def test_cli_intake_preserves_empty_submission_without_execution(self):
        package, receipt = self.assign()
        self.patch.write_bytes(b"")
        record = self.root / "submission.json"
        image = self.root / "image.json"
        image.write_text("{}", encoding="utf-8")
        report = self.root / "report.json"

        def cli(*args):
            return subprocess.run([sys.executable, "-m", "frontierbridge", *map(str, args)],
                                  capture_output=True, check=True, timeout=10)

        from frontierbridge.repository import sha

        cli("manual-import", self.task, package, receipt, self.patch, self.config, record,
            "--sha256", sha(b""))
        cli("manual-evaluate", self.task, package, receipt, self.patch, record, image, report)
        outcome = json.loads(report.read_bytes())
        self.assertEqual(outcome["status"], "empty_submission")
        self.assertFalse(outcome["executed"])

    def test_worker_flag_does_not_fall_back_to_host(self):
        from frontierbridge.manual_evaluation import stage_image

        with self.assertRaisesRegex(ValueError, "dedicated Linux VM"):
            stage_image(self.task, "docker.io/library/python@sha256:" + "0" * 64, dedicated_vm=False)
