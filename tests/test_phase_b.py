"""Regression checks for Phase B evaluator evidence."""

from __future__ import annotations

import base64
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from examples.trusted_repository_smoke import smoke
from frontierbridge import attestation
from frontierbridge.control_evidence import (
    ControlEvidence,
    ControlVerdict,
    verify_control_evidence,
)
from frontierbridge.lab import digest
from frontierbridge.repository import (
    evaluation_plan,
    export_predictions,
    import_reports,
    import_swebench,
    sha,
)

INSTANCE = "example__project-1"
PATCH = "diff --git a/demo.py b/demo.py\n"
WRONG = "diff --git a/example.py b/example.py\n"
EVALUATOR = "c" * 40
LABELS = ("gold", "wrong", "empty")


class EvaluatorEvidenceTests(unittest.TestCase):
    def setUp(self) -> None:
        # These directories contain public test fixtures. Test keys remain in memory.
        self.root = Path(tempfile.gettempdir()) / f"frontierbridge-fixture-{uuid4().hex}"
        self.root.mkdir()
        self.addCleanup(shutil.rmtree, self.root)
        self.raw = self.root / "dataset.json"
        self.raw.write_text(
            json.dumps([{
                "instance_id": INSTANCE, "repo": "example/project",
                "base_commit": "a" * 40, "problem_statement": "Public fixture.",
            }]), encoding="utf-8",
        )
        self.manifest = import_swebench(
            self.raw, {
                "dataset_id": "fixture", "dataset_revision": "b" * 40,
                "dataset_license": "fixture", "source_url": "https://example.invalid",
                "evaluator_revision": EVALUATOR,
            }, {"example/project": {
                "family": "example", "split": "development", "repository_license": "fixture",
            }},
        )
        self.plans = {}
        self.receipts = {}
        for label, patch in zip(LABELS, (PATCH, WRONG, ""), strict=True):
            predictions = self.root / f"{label}.jsonl"
            receipt = export_predictions(
                self.manifest, {INSTANCE: patch}, predictions, split="development", model=label,
            )
            self.receipts[label] = receipt
            self.plans[label] = evaluation_plan(
                self.manifest, receipt, predictions, dataset_path=self.raw, run_id=f"smoke-{label}",
            )
        (self.root / "plans.json").write_text(json.dumps(self.plans), encoding="utf-8")

    def test_empty_wrong_test_output_is_an_infrastructure_error(self) -> None:
        logs = self.root / "logs"
        output = logs / "smoke-wrong" / "wrong" / INSTANCE
        output.mkdir(parents=True)
        (output / "report.json").write_text(json.dumps({
            INSTANCE: {"resolved": False, "patch_successfully_applied": True},
        }), encoding="utf-8")
        (output / "patch.diff").write_bytes(WRONG.encode())
        (output / "test_output.txt").touch()

        result = import_reports(
            self.manifest, self.receipts["wrong"], self.root / "wrong.jsonl",
            self.raw, logs, run_id="smoke-wrong",
        )

        self.assertEqual(result["records"][0]["status"], "infrastructure_error")

    @unittest.skipUnless(importlib.util.find_spec("cryptography"), "optional crypto unavailable")
    def test_signed_controls_match_exact_plans_and_predictions(self) -> None:
        result = self.verify_signed_suite()
        self.assertTrue(result["passed"])
        self.assertTrue(result["signatures_verified"])
        self.assertFalse(result["certified"])

    @unittest.skipUnless(importlib.util.find_spec("cryptography"), "optional crypto unavailable")
    def test_checkpoint_rejects_a_signed_control_with_the_wrong_verdict(self) -> None:
        self.verify_signed_suite(wrong_resolves=True)

        result = subprocess.run(
            [sys.executable, "-m", "frontierbridge.checkpoint", "verify-controls",
             str(self.root), str(self.root / "signed"), str(self.root / "public.pem")],
            text=True, capture_output=True, timeout=15, check=False,
        )

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertFalse(json.loads(result.stdout)["passed"])

    def test_trusted_repository_smoke_checks_exact_assertion(self) -> None:
        report = smoke(workdir=self.root / "repo-fixture")
        self.assertEqual(
            [(row["arm"], row["tests"] - len(row["failures"])) for row in report["records"]],
            [("original", 2), ("incomplete", 2), ("corrected", 3)],
        )
        self.assertTrue(all(row["errors"] == row["skipped"] == 0 for row in report["records"]))

    @unittest.skipUnless(importlib.util.find_spec("cryptography"), "optional crypto unavailable")
    def test_valid_signature_cannot_substitute_another_patch(self) -> None:
        with self.assertRaisesRegex(ValueError, "patch"):
            self.verify_signed_suite(alter_patch=True)

    @unittest.skipUnless(importlib.util.find_spec("cryptography"), "optional crypto unavailable")
    def test_valid_signature_cannot_substitute_another_plan(self) -> None:
        with self.assertRaisesRegex(ValueError, "plan"):
            self.verify_signed_suite(alter_plan=True)

    @unittest.skipUnless(importlib.util.find_spec("cryptography"), "optional crypto unavailable")
    def test_wrong_control_with_no_test_output_fails_verification(self) -> None:
        with self.assertRaisesRegex(ValueError, "test evidence"):
            self.verify_signed_suite(alter_log=True)

    def verify_signed_suite(
        self, *, alter_patch: bool = False, alter_plan: bool = False, alter_log: bool = False,
        wrong_resolves: bool = False,
    ) -> ControlVerdict:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        key = Ed25519PrivateKey.generate()
        public = self.root / "public.pem"
        public.write_bytes(key.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
        ))
        signed = self.root / "signed"
        signed.mkdir()
        controls = zip(LABELS, (PATCH, WRONG, ""), ("resolved", "unresolved", "empty_patch"), strict=True)
        for label, patch, status in controls:
            wrong = label == "wrong"
            if wrong and wrong_resolves:
                status = "resolved"
            plan_digest = "f" * 64 if wrong and alter_plan else digest(self.plans[label])
            tested_patch = PATCH if wrong and alter_patch else patch
            log_bytes = b"" if wrong and alter_log else b"nonempty test output"
            payload = {
                "kind": "evaluation_attestation_v1", "run_id": f"smoke-{label}",
                "evaluator_revision": EVALUATOR, "plan_digest": plan_digest,
                "report": {"kind": "external_report_import", "plan_digest": plan_digest,
                           "certified": False, "records": [{
                    "instance_id": INSTANCE, "status": status,
                    "patch_sha256": sha(tested_patch.encode()),
                    "report_sha256": sha(b"report") if patch else None,
                    "test_output_sha256": sha(log_bytes) if patch else None,
                }]},
            }
            signature = key.sign(attestation.DOMAIN + attestation.canonical(payload))
            (signed / f"{label}.json").write_text(json.dumps({
                "payload": payload, "signature": base64.b64encode(signature).decode("ascii"),
            }), encoding="utf-8")
        return verify_control_evidence(ControlEvidence(self.root, signed, public))

