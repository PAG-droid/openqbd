"""A one-page Markdown report of a model, for people who will not read YAML (issue #3)."""

from __future__ import annotations

from openqbd.checks import Context, Finding
from openqbd.model import QbDModel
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


def report_markdown(model: QbDModel, scheme: Scheme | None, findings: list[Finding]) -> str:
    ctx = Context(model, scheme)
    p = model.product
    out = [f"# {p.name}", ""]
    out += _table(["Product", "Modality", "Stage", "Scoring scheme", "Data class"],
                  [[p.id, p.modality, p.stage, p.scoring_scheme + ("" if scheme else " (not found)"),
                    p.data_class]])
    if p.not_yet_modelled:
        out += ["", f"Not yet modelled: {', '.join(p.not_yet_modelled)}."]

    out += ["", "## Quality target product profile", ""]
    out += _table(["Id", "Element", "Target"], [[q.id, q.element, q.target] for q in model.qtpp])

    out += ["", "## Quality attributes", ""]
    out += _table(["Id", "Attribute", "Category", "Scores", "Criticality", "Linked to"],
                  [[c.id, c.attribute, c.category, _scores(c.scores), ctx.cqa_label(c),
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
        for cid in el.controls_cqas:
            by_cqa.setdefault(cid, []).append(el)
        if not el.controls_cqas:
            factor_only.append(el)
    rows = []
    for c in model.cqas:
        els = by_cqa[c.id]
        if not els:
            rows.append([c.id, c.attribute, ctx.cqa_label(c), "**none**", "-", "-"])
        for el in els:
            rows.append([c.id, c.attribute, ctx.cqa_label(c), el.id, el.type, el.acceptance_criterion])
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
