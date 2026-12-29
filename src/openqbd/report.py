"""A one-page Markdown report of a model, for people who will not read YAML (issue #3)."""

from __future__ import annotations

from openqbd.checks import Context, Finding, default_stage
from openqbd.model import CQA, QbDModel
from openqbd.schemes import Scheme


def _cell(value: object) -> str:
    """Text safe for one Markdown table cell."""
    if value is None or value == "" or value == []:
        return "-"
    text = ", ".join(map(str, value)) if isinstance(value, list) else str(value)
    return " ".join(text.split()).replace("|", "\\|")


def _scores(scores: dict[str, float]) -> str:
    return ", ".join(f"{k} {v:g}" for k, v in scores.items()) if scores else "-"


def _table(header: list[str], rows: list[list[object]]) -> list[str]:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(_cell(c) for c in row) + " |" for row in rows]
    return out


def _criticality(ctx: Context, cqa: CQA) -> str | None:
    """Criticality at the report's stage, saying so when a reclassification decided it."""
    label = ctx.cqa_label(cqa)
    order = ctx.model.product.lifecycle
    if ctx.stage in order:
        here = order.index(ctx.stage)
        applied = [r for r in cqa.reclassified if r.stage in order and order.index(r.stage) <= here]
        if applied:
            latest = max(applied, key=lambda r: order.index(r.stage))
            return f"{label} (reclassified at {latest.stage})"
    return label


def report_markdown(model: QbDModel, scheme: Scheme | None, findings: list[Finding],
                    stage: str | None = None) -> str:
    """Render the report. Criticality and controls are shown at `stage`, as `check` evaluates
    them, so the tables and the findings agree (default: the last declared lifecycle stage)."""
    ctx = Context(model, scheme, stage if stage is not None else default_stage(model))
    p = model.product
    out = [f"# {p.name}", ""]
    out += _table(["Product", "Modality", "Stage", "Scoring scheme", "Data class"],
                  [[p.id, p.modality, p.stage, p.scoring_scheme + ("" if scheme else " (not found)"),
                    p.data_class]])
    if ctx.stage:
        out += ["", f"Lifecycle stage shown: {ctx.stage} (of {', '.join(p.lifecycle)})."]
    if p.not_yet_modelled:
        out += ["", f"Not yet modelled: {', '.join(p.not_yet_modelled)}."]

    out += ["", "## Quality target product profile", ""]
    out += _table(["Id", "Element", "Target"], [[q.id, q.element, q.target] for q in model.qtpp])

    out += ["", "## Quality attributes", ""]
    out += _table(["Id", "Attribute", "Category", "Scores", "Criticality", "Linked to"],
                  [[c.id, c.attribute, c.category, _scores(c.scores), _criticality(ctx, c),
                    c.linked_qtpp + c.linked_cqas] for c in model.cqas])

    if model.risk:
        factors = {x.id: x.name for x in [*model.parameters(), *model.materials()]}
        out += ["", "## Risk assessment", ""]
        out += _table(["Id", "Factor", "Affects", "Method", "Scores", "Rank", "Evidence"],
                      [[r.id, f"{r.factor} ({factors.get(r.factor, '?')})", r.target, r.method,
                        _scores(r.scores), ctx.risk_label(r), r.evidence] for r in model.risk])

    out += ["", "## Control strategy by attribute", ""]
    by_cqa: dict[str, list] = {c.id: [] for c in model.cqas}
    factor_only = []
    for el in model.control_strategy:
        if not ctx.applies(el.stage):
            continue  # scoped to another lifecycle stage
        for cid in el.controls_cqas:
            by_cqa.setdefault(cid, []).append(el)
        if not el.controls_cqas:
            factor_only.append(el)
    rows = []
    for c in model.cqas:
        els = by_cqa[c.id]
        crit = _criticality(ctx, c)
        if not els:
            rows.append([c.id, c.attribute, crit, "**none**", "-", "-"])
        for el in els:
            rows.append([c.id, c.attribute, crit, el.id, el.type, el.acceptance_criterion])
    out += _table(["Attribute", "Name", "Criticality", "Control", "Type", "Acceptance criterion"], rows)
    if factor_only:
        out += ["", "Controls on process inputs only:", ""]
        out += [f"- {el.id} ({el.type}): {_cell(el.controls_factors)}. {_cell(el.description)}"
                for el in factor_only]

    errors = sum(f.severity == "error" for f in findings)
    warns = sum(f.severity == "warn" for f in findings)
    out += ["", f"## Checker findings ({errors} error(s), {warns} warning(s))", ""]
    if findings:
        out += _table(["Severity", "Rule", "Element", "Finding"],
                      [[f.severity, f.rule, f.element, f.message] for f in findings])
    else:
        out.append("No findings.")
    return "\n".join(out) + "\n"
