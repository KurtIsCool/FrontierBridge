"""Commands for manual coding experiment intake and isolated evaluation."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from .manual import INSTRUCTIONS, export_task, import_output, read_metadata, write_json
from .manual_evaluation import evaluate_control, evaluate_submission, stage_image


def register_manual_commands(subparsers: argparse._SubParsersAction) -> None:
    export = subparsers.add_parser("manual-export", help="export an agent package and evaluator receipt")
    export.add_argument("task", type=Path)
    export.add_argument("package", type=Path)
    export.add_argument("receipt", type=Path)
    export.add_argument("--treatment", choices=INSTRUCTIONS, required=True)
    export.add_argument("--run-id", required=True)

    intake = subparsers.add_parser("manual-import", help="record a manually supplied model patch")
    for name in ("task", "package", "receipt", "patch", "model", "output"):
        intake.add_argument(name, type=Path)
    intake.add_argument("--sha256", required=True)

    stage = subparsers.add_parser("manual-stage-image", help="stage the public snapshot on a Linux evaluator")
    stage.add_argument("task", type=Path)
    stage.add_argument("output", type=Path)
    stage.add_argument("--base-image", required=True)
    stage.add_argument("--dedicated-vm", action="store_true")

    evaluate = subparsers.add_parser("manual-evaluate", help="evaluate an imported candidate in isolation")
    for name in ("task", "package", "receipt", "patch", "submission", "image", "output"):
        evaluate.add_argument(name, type=Path)
    evaluate.add_argument("--dedicated-vm", action="store_true")

    control = subparsers.add_parser("manual-control", help="evaluate an authored pilot control")
    for name in ("task", "image", "output"):
        control.add_argument(name, type=Path)
    control.add_argument("--control", choices=("original", "reference"), required=True)
    control.add_argument("--dedicated-vm", action="store_true")


def run_manual(args: argparse.Namespace) -> dict:
    if args.command == "manual-export":
        return export_task(args.task, args.treatment, args.run_id, args.package, args.receipt)
    if args.output.exists():
        raise FileExistsError(args.output)
    try:
        match args.command:
            case "manual-import":
                record = import_output(args.task, args.package, args.receipt, args.patch, args.sha256, args.model)
            case "manual-stage-image":
                record = stage_image(args.task, args.base_image, dedicated_vm=args.dedicated_vm)
            case "manual-evaluate":
                record = evaluate_submission(
                    args.task, args.package, args.receipt, args.patch, read_metadata(args.submission),
                    read_metadata(args.image), dedicated_vm=args.dedicated_vm,
                )
            case "manual-control":
                record = evaluate_control(args.task, read_metadata(args.image), args.control,
                                          dedicated_vm=args.dedicated_vm)
            case _:
                raise ValueError("unknown manual command")
    except subprocess.SubprocessError as error:
        raise ValueError(f"isolated worker command failed: {error}") from error
    write_json(args.output, record)
    return record
