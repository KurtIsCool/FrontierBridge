"""Verify signed evaluator controls against a separately retained plan."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Final, TypedDict

from .attestation import verify
from .controls import ControlSummary, control_verdict
from .lab import digest, fields, read_json, require, valid_id
from .repository import EvaluationReport, sha, validate_patch

CONTROL_LABELS: Final = ("gold", "wrong", "empty")
EMPTY_SHA256: Final = sha(b"")
MAX_CONTROL_PREDICTION_BYTES: Final = 8_000_000


@dataclass(frozen=True, slots=True)
class ControlEvidence:
    """Evaluator-side inputs with separate trusted and returned artifacts."""

    prepared: Path
    signed: Path
    public_key: Path


class ControlVerdict(ControlSummary):
    signatures_verified: bool


class ExpectedPlan(TypedDict):
    kind: str
    argv: list[str]
    manifest_digest: str
    prediction_sha256: str
    dataset_sha256: str
    run_id: str
    evaluator_revision: str
    certified: bool
    warning: str


def _expected_patches(
    path: Path, label: str, expected_prediction_sha256: str,
) -> dict[str, str]:
    """Load retained predictions and bind every patch to the plan digest."""
    require(path.stat().st_size <= MAX_CONTROL_PREDICTION_BYTES, "oversized control predictions")
    raw = path.read_bytes()
    require(sha(raw) == expected_prediction_sha256, "control predictions differ from plan")
    rows = raw.decode("utf-8").splitlines()
    require(1 <= len(rows) <= 5, "control set must cover 1–5 development tasks")
    patches: dict[str, str] = {}
    for line in rows:
        row = json.loads(line)
        fields(row, "instance_id model_name_or_path model_patch")
        instance_id = row["instance_id"]
        require(valid_id(instance_id) and instance_id not in patches, "invalid control task set")
        require(row["model_name_or_path"] == label, "control label differs from plan")
        patch = validate_patch(row["model_patch"], allow_empty=label == "empty")
        require(label != "empty" or patch == "", "empty control has a patch")
        patches[instance_id] = sha(patch.encode("utf-8"))
    return patches


def verify_control_evidence(evidence: ControlEvidence) -> ControlVerdict:
    """Bind all three signed reports to the same evaluator, dataset and task set."""
    plans: dict[str, ExpectedPlan] = read_json(evidence.prepared / "plans.json")
    fields(plans, "gold wrong empty")
    runs: set[str] = set()
    common_inputs: set[tuple[str, str, str]] = set()
    expected_patches: dict[str, dict[str, str]] = {}
    reports: dict[str, EvaluationReport] = {}
    for label in CONTROL_LABELS:
        plan = plans[label]
        fields(
            plan,
            "kind argv manifest_digest prediction_sha256 dataset_sha256 "
            "run_id evaluator_revision certified warning",
        )
        require(plan["kind"] == "external_evaluator_plan", "unexpected control plan")
        run_id = plan["run_id"]
        require(valid_id(run_id) and run_id not in runs, "invalid or repeated control run ID")
        runs.add(run_id)
        evaluator = plan["evaluator_revision"]
        common_inputs.add((evaluator, plan["manifest_digest"], plan["dataset_sha256"]))
        patches = _expected_patches(
            evidence.prepared / f"{label}.jsonl", label, plan["prediction_sha256"],
        )
        expected_patches[label] = patches
        report = verify(
            read_json(evidence.signed / f"{label}.json"),
            public_key=evidence.public_key,
            run_id=run_id,
            evaluator_revision=evaluator,
            plan_digest=digest(plan),
        )["report"]
        observed = {record["instance_id"]: record["patch_sha256"] for record in report["records"]}
        require(observed == patches, "signed control patch or task set differs from plan")
        for record in report["records"]:
            if record["status"] in ("resolved", "unresolved"):
                require(
                    record["report_sha256"] not in (None, EMPTY_SHA256)
                    and record["test_output_sha256"] not in (None, EMPTY_SHA256),
                    "signed control verdict lacks test evidence",
                )
            if record["status"] == "empty_patch":
                require(
                    record["report_sha256"] is None and record["test_output_sha256"] is None,
                    "empty prediction should have no evaluated artifacts",
                )
        reports[label] = report

    require(len(common_inputs) == 1, "control plans use different manifests, datasets or evaluators")
    verdict = control_verdict(reports)
    gold, wrong = expected_patches["gold"], expected_patches["wrong"]
    require(all(gold[task] != wrong[task] for task in gold), "wrong control patch equals gold")
    return {
        "passed": verdict["passed"],
        "instances": verdict["instances"],
        "statuses": verdict["statuses"],
        "signatures_verified": True,
        "certified": False,
        "warning": "The empty prediction checks accounting. Evaluator provenance still requires "
        "independent custody of the plans and key.",
    }
