"""Offline task export and custody records for externally supplied Git diffs."""

from __future__ import annotations

import io
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Final, TypedDict
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from .lab import digest, fields, require, valid_hash, valid_id
from .repository import MAX_PATCH, sha
from .worker import PATH, patch_paths

INSTRUCTIONS: Final = {
    "baseline": "",
    "reproduce": "\nBefore editing, reproduce the reported defect on the supplied checkout.\n",
    "criteria": "\nBefore editing, write down the explicit acceptance criteria from the issue.\n",
    "dependencies": "\nBefore editing, inspect the relevant dependencies and their contracts.\n",
    "regressions": "\nBefore completing the task, verify the corrected behavior and check for regressions.\n",
}
BASE_INSTRUCTIONS: Final = """Implement the requested change in ISSUE.md using only the supplied repository.
Run with CPython 3.12.13 and the standard library. Work in the repo/ directory.
Return a UTF-8 LF Git unified diff modifying only the existing editable paths in task.json.
Do not return an explanation in the diff. An empty diff is recorded as an empty submission.
"""
MAX_METADATA: Final = 256_000


class Task(TypedDict):
    task_id: str
    repository: str
    category: str
    files: dict[str, str]
    editable_paths: list[str]
    python: str
    entrypoint: str
    issue_sha256: str
    snapshot_sha256: str


class Assignment(TypedDict):
    schema_version: int
    kind: str
    run_id: str
    treatment: str
    task_id: str
    snapshot_sha256: str
    package_sha256: str
    instructions_sha256: str


class ModelDeclaration(TypedDict):
    model: str
    provider: str | None
    harness: str
    session_id: str
    configuration: dict[str, str | int | bool | None]
    input_tokens: int | None
    output_tokens: int | None
    cost_usd: str | None


class Submission(TypedDict):
    schema_version: int
    output_origin: str
    identity_status: str
    model: ModelDeclaration
    assignment: Assignment
    patch_sha256: str
    patch_bytes: int
    modified_paths: list[str]
    imported_at_utc: str
    status: str
    record_digest: str


def bounded_bytes(path: Path, limit: int = MAX_METADATA) -> bytes:
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, f"file exceeds size limit: {path.name}")
    return data


def read_metadata(path: Path) -> dict:
    return decode_metadata(bounded_bytes(path))


def decode_metadata(data: bytes) -> dict:
    def unique(pairs: list[tuple]) -> dict:
        result = dict(pairs)
        require(len(result) == len(pairs), "duplicate JSON key")
        return result

    value = json.loads(data, object_pairs_hook=unique)
    require(isinstance(value, dict), "expected JSON object")
    return value


def write_json(path: Path, data: dict) -> None:
    payload = (json.dumps(data, indent=2, allow_nan=False) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(payload)


def task_material(root: Path) -> tuple[Task, bytes, dict[str, bytes]]:
    metadata = read_metadata(root / "task.json")
    fields(metadata, "task_id repository category files editable_paths python entrypoint issue_sha256 snapshot_sha256")
    require(valid_id(metadata["task_id"]) and valid_id(metadata["repository"])
            and isinstance(metadata["category"], str) and metadata["python"] == "3.12.13",
            "unsupported task manifest")
    inventory = metadata["files"]
    require(isinstance(inventory, dict) and 0 < len(inventory) <= 40, "invalid file inventory")
    require(all(PATH.fullmatch(name) and not any(part.startswith(".") for part in name.split("/"))
                and valid_hash(checksum) for name, checksum in inventory.items()), "invalid source inventory")
    editable = metadata["editable_paths"]
    require(isinstance(editable, list) and editable and len(set(editable)) == len(editable)
            and all(name in inventory and name.endswith(".py") for name in editable), "invalid editable paths")
    require(metadata["entrypoint"] in inventory and metadata["entrypoint"].endswith(".py"),
            "missing entrypoint")
    require(digest(inventory) == metadata["snapshot_sha256"], "invalid snapshot digest")
    issue = bounded_bytes(root / "issue.md")
    require(sha(issue) == metadata["issue_sha256"], "issue bytes differ from task manifest")
    source = root / "source"
    source_files = {}
    for name, checksum in inventory.items():
        path = source / name
        require(path.resolve() == source.resolve() / name, "source entry resolves outside its declared path")
        content = bounded_bytes(path)
        require(sha(content) == checksum, f"source bytes differ from task manifest: {name}")
        source_files[name] = content
    return metadata, issue, source_files


def package_bytes(task: Task, issue: bytes, source: dict[str, bytes], treatment: str) -> tuple[bytes, str]:
    require(treatment in INSTRUCTIONS, "unknown treatment")
    instructions = (BASE_INSTRUCTIONS + INSTRUCTIONS[treatment]).encode()
    archive = io.BytesIO()
    with ZipFile(archive, mode="w") as package:
        members = {
            "ISSUE.md": issue, "INSTRUCTIONS.md": instructions,
            "task.json": (json.dumps(task, sort_keys=True, indent=2) + "\n").encode(),
            **{f"repo/{name}": content for name, content in source.items()},
        }
        for name, content in sorted(members.items()):
            member = ZipInfo(name)
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            package.writestr(member, content, compress_type=ZIP_STORED)
    return archive.getvalue(), sha(instructions)


def export_task(root: Path, treatment: str, run_id: str, package: Path, receipt: Path) -> Assignment:
    require(valid_id(run_id), "invalid assignment run ID")
    task, issue, source = task_material(root)
    data, instructions_sha = package_bytes(task, issue, source, treatment)
    assignment: Assignment = {
        "schema_version": 1, "kind": "manual_assignment", "run_id": run_id,
        "treatment": treatment, "task_id": task["task_id"], "snapshot_sha256": task["snapshot_sha256"],
        "package_sha256": sha(data), "instructions_sha256": instructions_sha,
    }
    require(package.resolve() != receipt.resolve() and not receipt.exists(), "receipt path already in use")
    with package.open("xb") as stream:
        stream.write(data)
    try:
        write_json(receipt, assignment)
    except OSError:
        package.unlink()
        raise
    return assignment


def model_declaration(data: dict) -> ModelDeclaration:
    fields(data, "model provider harness session_id configuration input_tokens output_tokens cost_usd")
    for name in ("model", "provider", "harness", "session_id"):
        value = data[name]
        if name == "provider" and value is None:
            continue
        require(isinstance(value, str) and 0 < len(value) <= 200 and value.strip() == value
                and value.isprintable(), f"invalid declared {name}")
    config = data["configuration"]
    require(isinstance(config, dict) and len(config) <= 30
            and all(valid_id(key) and (value is None or type(value) in (str, int, bool))
                    for key, value in config.items()), "invalid model configuration")
    for name in ("input_tokens", "output_tokens"):
        value = data[name]
        require(value is None or (type(value) is int and value >= 0), f"invalid {name}")
    cost = data["cost_usd"]
    if cost is not None:
        require(isinstance(cost, str) and re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,12})?", cost),
                "cost_usd must be a nonnegative decimal string or null")
    return data


def assignment_and_patch(root: Path, package: Path, receipt: Path,
                         patch: Path) -> tuple[Assignment, bytes, list[str]]:
    task, issue, source = task_material(root)
    assignment = read_metadata(receipt)
    fields(assignment, "schema_version kind run_id treatment task_id snapshot_sha256 package_sha256 instructions_sha256")
    require(assignment["kind"] == "manual_assignment" and type(assignment["schema_version"]) is int
            and assignment["schema_version"] == 1 and valid_id(assignment["run_id"])
            and assignment["task_id"] == task["task_id"]
            and assignment["snapshot_sha256"] == task["snapshot_sha256"], "assignment and task mismatch")
    expected, instructions_sha = package_bytes(task, issue, source, assignment["treatment"])
    require(assignment["instructions_sha256"] == instructions_sha
            and sha(expected) == assignment["package_sha256"]
            and bounded_bytes(package, len(expected)) == expected, "assigned package integrity check failed")
    data = bounded_bytes(patch, MAX_PATCH)
    paths = patch_paths(data.decode("utf-8"), task["editable_paths"]) if data else []
    return assignment, data, paths


def import_output(root: Path, package: Path, receipt: Path, patch: Path,
                  expected_patch_sha: str, config: Path) -> Submission:
    assignment, data, paths = assignment_and_patch(root, package, receipt, patch)
    require(sha(data) == expected_patch_sha, "patch bytes differ from the expected checksum")
    record = {
        "schema_version": 1, "output_origin": "manually_imported_model_output",
        "identity_status": "operator_declared", "model": model_declaration(read_metadata(config)),
        "assignment": assignment, "patch_sha256": sha(data), "patch_bytes": len(data),
        "modified_paths": paths, "imported_at_utc": datetime.now(UTC).isoformat(),
        "status": "imported_pending_evaluation" if data else "empty_submission",
    }
    return {**record, "record_digest": digest(record)}


def verify_submission(root: Path, package: Path, receipt: Path, patch: Path,
                      record: Submission) -> tuple[bytes, list[str]]:
    assignment, data, paths = assignment_and_patch(root, package, receipt, patch)
    fields(record, "schema_version output_origin identity_status model assignment patch_sha256 patch_bytes modified_paths imported_at_utc status record_digest")
    require(record["record_digest"] == digest({k: v for k, v in record.items() if k != "record_digest"})
            and type(record["schema_version"]) is int and record["schema_version"] == 1
            and record["output_origin"] == "manually_imported_model_output"
            and record["identity_status"] == "operator_declared" and record["assignment"] == assignment
            and record["patch_sha256"] == sha(data) and record["patch_bytes"] == len(data)
            and record["modified_paths"] == paths
            and record["status"] == ("imported_pending_evaluation" if data else "empty_submission"),
            "submission integrity check failed")
    model_declaration(record["model"])
    return data, paths
