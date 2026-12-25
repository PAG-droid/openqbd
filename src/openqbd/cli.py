"""Command line: `openqbd check <folder>` and `openqbd trace <folder>`."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from openqbd.checks import default_stage, run_checks
from openqbd.loader import LoadError, load_model
from openqbd.schemes import load_scheme
from openqbd.views import traceability_mermaid


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="openqbd", description="Quality by Design as code.")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="report breaks in a model's QbD chain")
    check.add_argument("folder")
    check.add_argument("--format", choices=["text", "json"], default="text")
    check.add_argument("--stage", help="lifecycle stage to check (default: the last one declared)")
    trace = sub.add_parser("trace", help="print a Mermaid traceability diagram")
    trace.add_argument("folder")
    args = parser.parse_args(argv)

    try:
        model = load_model(args.folder)
    except LoadError as exc:
        print("Model could not be loaded:", file=sys.stderr)
        for p in exc.problems:
            print(f"  {p}", file=sys.stderr)
        return 2

    if args.command == "trace":
        folder = Path(args.folder)
        try:
            scheme = load_scheme(model.product.scoring_scheme, [folder, folder / "schemes"])
        except (FileNotFoundError, ValueError):
            scheme = None  # the diagram still renders, without derived ranks
        sys.stdout.write(traceability_mermaid(model, scheme))
        return 0

    try:
        findings = run_checks(model, args.folder, stage=args.stage)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    errors = sum(f.severity == "error" for f in findings)
    warns = sum(f.severity == "warn" for f in findings)
    skipped = sum(f.severity == "info" for f in findings)
    stage = args.stage or default_stage(model)
    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        if stage:
            print(f"Lifecycle stage: {stage} (of {', '.join(model.product.lifecycle)})")
        for f in findings:
            print(f.as_text())
        summary = f"{errors} error(s), {warns} warning(s)"
        if skipped:
            summary += f", {skipped} rule(s) skipped (model declared incomplete)"
        print(summary)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
