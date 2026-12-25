"""Command line: `openqbd check`, `openqbd trace` and `openqbd compare`.

`check` and `trace` take a model folder or a variant folder (one holding variant.yaml);
for a variant they work on the base model with the variant's changes applied.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from openqbd.checks import default_stage, run_checks
from openqbd.loader import LoadError, load_model
from openqbd.model import QbDModel
from openqbd.schemes import load_scheme
from openqbd.variants import VARIANT_FILE, LoadedVariant, compare, comparability_text, load_variant, review_changes
from openqbd.views import traceability_mermaid


def _load(folder: str) -> tuple[QbDModel, Path, LoadedVariant | None]:
    """The model to work on, the folder its scheme is searched from, and the variant if any."""
    if (Path(folder) / VARIANT_FILE).exists():
        lv = load_variant(folder)
        return lv.model, lv.base_folder, lv
    return load_model(folder), Path(folder), None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="openqbd", description="Quality by Design as code.")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="report breaks in a model's QbD chain")
    check.add_argument("folder")
    check.add_argument("--format", choices=["text", "json"], default="text")
    check.add_argument("--stage", help="lifecycle stage to check (default: the last one declared)")
    trace = sub.add_parser("trace", help="print a Mermaid traceability diagram")
    trace.add_argument("folder")
    comp = sub.add_parser("compare", help="comparability view of a site variant against its base model")
    comp.add_argument("folder", help="a variant folder (holding variant.yaml)")
    comp.add_argument("--stage", help="lifecycle stage to compare at (default: the last one declared)")
    args = parser.parse_args(argv)

    if args.command == "compare" and not (Path(args.folder) / VARIANT_FILE).exists():
        print(f"{args.folder}: {VARIANT_FILE} is required for compare", file=sys.stderr)
        return 2
    try:
        model, scheme_folder, variant = _load(args.folder)
    except LoadError as exc:
        print("Model could not be loaded:", file=sys.stderr)
        for p in exc.problems:
            print(f"  {p}", file=sys.stderr)
        return 2

    if args.command == "trace":
        try:
            scheme = load_scheme(model.product.scoring_scheme, [scheme_folder, scheme_folder / "schemes"])
        except (FileNotFoundError, ValueError):
            scheme = None  # the diagram still renders, without derived ranks
        sys.stdout.write(traceability_mermaid(model, scheme))
        return 0

    try:
        if args.command == "compare":
            cmp = compare(variant, stage=args.stage)
            sys.stdout.write(comparability_text(variant, cmp))
            return 1 if cmp.failed else 0
        findings = run_checks(model, scheme_folder, stage=args.stage)
        if variant:
            findings += review_changes(variant, args.stage)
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
        if variant:
            print(f"Variant: {variant.variant.id} ({variant.variant.site}), base {variant.variant.base}")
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
