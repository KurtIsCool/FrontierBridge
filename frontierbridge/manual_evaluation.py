"""Run separately held black-box cases on a dedicated Linux evaluator."""

from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path
from typing import Final, TypedDict

from .lab import digest, fields, require, valid_id
from .manual import (
    Submission,
    bounded_bytes,
    decode_metadata,
    task_material,
    verify_submission,
)
from .repository import MAX_PATCH, sha
from .worker import IMAGE, WorkResult, patch_paths, run_reviewed_container

BASE_IMAGE: Final = re.compile(r"docker\.io/library/python@sha256:[a-f0-9]{64}\Z")
DOCKER: Final = ("docker", "--host", "unix:///var/run/docker.sock")
DOCKER_ENV: Final = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/nonexistent",
                     "DOCKER_CONFIG": "/nonexistent"}
DOCKERFILE: Final = """FROM {base}
RUN python -I -c "import sys; assert sys.version_info[:3] == (3, 12, 13)" && git --version
COPY target/ /opt/frontierbridge/target/
COPY adapter.py entrypoint /opt/frontierbridge/
COPY --chmod=0555 verify /opt/frontierbridge/verify
USER 65532:65532
ENTRYPOINT ["/opt/frontierbridge/verify"]
"""
VERIFY: Final = b"#!/bin/sh\nexec /usr/local/bin/python -I -B /opt/frontierbridge/adapter.py\n"


class Case(TypedDict):
    id: str
    role: str
    timeout: int
    input: dict
    expected: dict
    generated_size: int


class ImageReceipt(TypedDict):
    kind: str
    task_id: str
    source_sha256: str
    context_sha256: str
    base_image: str
    image_id: str


def _require_worker(dedicated_vm: bool) -> None:
    require(dedicated_vm and sys.platform == "linux"
            and Path("/var/run/docker.sock").is_socket()
            and Path("/sys/fs/cgroup/cgroup.controllers").is_file(),
            "requires an authorized dedicated Linux VM, cgroup v2, and local Docker socket")


def _build_context(root: Path, base: str) -> tuple[str, bytes]:
    require(isinstance(base, str) and BASE_IMAGE.fullmatch(base), "reviewed Python base digest required")
    task, _, source = task_material(root)
    adapter = Path(__file__).with_name("manual_container.py").read_bytes()
    entries = {
        "Dockerfile": DOCKERFILE.format(base=base).encode(),
        "adapter.py": adapter, "entrypoint": task["entrypoint"].encode(), "verify": VERIFY,
        **{f"target/{name}": content for name, content in source.items()},
    }
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for name, content in sorted(entries.items()):
            member = tarfile.TarInfo(name)
            member.size = len(content)
            archive.addfile(member, io.BytesIO(content))
    return task["snapshot_sha256"], buffer.getvalue()


def stage_image(root: Path, base: str, *, dedicated_vm: bool) -> ImageReceipt:
    _require_worker(dedicated_vm)
    task, _, _ = task_material(root)
    snapshot, context = _build_context(root, base)
    tag = "frontierbridge-original:" + sha(context)[:24]
    subprocess.run(
        [*DOCKER, "build", "--platform=linux/amd64", "--network=none", "--pull=false", "-t", tag, "-"],
        input=context, env=DOCKER_ENV, stdout=sys.stderr, check=True, timeout=600,
    )
    image_id = subprocess.check_output(
        [*DOCKER, "image", "inspect", "--format", "{{.Id}}", tag], env=DOCKER_ENV, timeout=15,
    ).decode().strip()
    require(IMAGE.fullmatch(image_id), "image did not resolve to a Docker image ID")
    return {"kind": "original_pilot_image", "task_id": task["task_id"], "source_sha256": snapshot,
            "context_sha256": sha(context), "base_image": base, "image_id": image_id}


def load_cases(root: Path) -> tuple[list[Case], str]:
    path = root / "cases.json"
    raw = bounded_bytes(path)
    cases = decode_metadata(raw)
    fields(cases, "cases")
    rows = cases["cases"]
    require(isinstance(rows, list) and 2 <= len(rows) <= 32, "invalid acceptance suite")
    seen = set()
    for row in rows:
        fields(row, "id role timeout input expected generated_size")
        require(valid_id(row["id"]) and row["id"] not in seen
                and row["role"] in ("acceptance", "regression")
                and type(row["timeout"]) is int and 1 <= row["timeout"] <= 120
                and isinstance(row["input"], dict) and isinstance(row["expected"], dict)
                and type(row["generated_size"]) is int and 0 <= row["generated_size"] <= 45000,
                "invalid acceptance case")
        seen.add(row["id"])
    require({row["role"] for row in rows} == {"acceptance", "regression"}, "suite needs both case roles")
    return rows, sha(raw)


def case_input(case: Case) -> dict:
    workload = case["generated_size"]
    if workload:
        values = (-3, 8, 0, -5, 7, 2, 9)
        return {**case["input"], "readings": [
            {"meter": f"meter-{workload - index:05}", "value": values[index % len(values)]}
            for index in range(workload)
        ]}
    return case["input"]


def case_outcome(run: WorkResult, expected: dict) -> str:
    if not run.cleanup_confirmed:
        return "infrastructure_error"
    if run.kind != "completed":
        return run.kind
    if run.exit_code == 11:
        return "patch_rejected"
    if run.exit_code == 12:
        return "candidate_runtime_error"
    if run.exit_code != 0:
        return "infrastructure_error"
    try:
        actual = decode_metadata(run.log)
        matches = json.dumps(actual, sort_keys=True, allow_nan=False) == json.dumps(
            expected, sort_keys=True, allow_nan=False,
        )
    except (ValueError, RecursionError):
        return "invalid_candidate_response"
    return "pass" if matches else "test_failure"


def evaluate(root: Path, image: ImageReceipt, patch: bytes, output_origin: str,
             submission_digest: str | None, *, dedicated_vm: bool) -> dict:
    _require_worker(dedicated_vm)
    task, _, _ = task_material(root)
    fields(image, "kind task_id source_sha256 context_sha256 base_image image_id")
    snapshot, context = _build_context(root, image["base_image"])
    require(image["kind"] == "original_pilot_image" and image["task_id"] == task["task_id"]
            and image["source_sha256"] == snapshot and image["context_sha256"] == sha(context)
            and IMAGE.fullmatch(image["image_id"]), "reviewed image does not match pinned task context")
    cases, cases_sha = load_cases(root)
    results = []
    for case in cases:
        payload = json.dumps(
            {"patch": patch.decode(), "input": case_input(case)}, allow_nan=False,
        ).encode()
        run = run_reviewed_container(image["image_id"], payload, case["timeout"])
        status = case_outcome(run, case["expected"])
        results.append({
            "case_id": case["id"], "role": case["role"], "status": status, "exit_code": run.exit_code,
            "elapsed_seconds": run.elapsed_seconds, "cleanup_confirmed": run.cleanup_confirmed,
            "output_sha256": sha(run.log),
        })
        if status in {"infrastructure_error", "patch_rejected"}:
            break
    report = {
        "kind": "original_pilot_container_evaluation", "output_origin": output_origin,
        "scope": "operator_local_evaluation", "task_id": task["task_id"], "image": image,
        "submission_digest": submission_digest, "patch_sha256": sha(patch),
        "acceptance_suite_sha256": cases_sha, "results": results,
        "unrun_cases": len(cases) - len(results), "certified": False,
        "independently_reproduced": False, "official_benchmark_result": False,
        "passed": len(results) == len(cases) and all(row["status"] == "pass" for row in results),
    }
    return {**report, "record_digest": digest(report)}


def evaluate_submission(root: Path, package: Path, receipt: Path, patch_path: Path,
                        submission: Submission, image: ImageReceipt, *, dedicated_vm: bool) -> dict:
    patch, _ = verify_submission(root, package, receipt, patch_path, submission)
    if not patch:
        report = {
            "kind": "original_pilot_empty_submission", "submission_digest": submission["record_digest"],
            "output_origin": submission["output_origin"], "task_id": submission["assignment"]["task_id"],
            "patch_sha256": submission["patch_sha256"], "status": "empty_submission",
            "executed": False, "passed": False, "certified": False,
        }
        return {**report, "record_digest": digest(report)}
    return evaluate(root, image, patch, submission["output_origin"], submission["record_digest"],
                    dedicated_vm=dedicated_vm)


def evaluate_control(root: Path, image: ImageReceipt, control: str, *, dedicated_vm: bool) -> dict:
    require(control in ("original", "reference"), "unsupported original pilot control")
    task, _, _ = task_material(root)
    reference = control == "reference"
    patch = bounded_bytes(root / "reference.diff", MAX_PATCH) if reference else b""
    if reference:
        patch_paths(patch.decode(), task["editable_paths"])
    return evaluate(root, image, patch, "authored_reference_repair" if reference else "original_snapshot",
                    None, dedicated_vm=dedicated_vm)
