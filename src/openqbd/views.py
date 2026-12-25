"""Views of a model. v0.1: a Mermaid traceability diagram, QTPP -> CQA -> factor -> control."""

from __future__ import annotations

import re

from openqbd.model import QbDModel
from openqbd.schemes import Scheme


def _node(i: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", i)


def _label(text: str) -> str:
    return text.replace('"', "'")


def traceability_mermaid(model: QbDModel, scheme: Scheme | None = None) -> str:
    lines = ["flowchart LR"]
    factors = {p.id: p.name for p in model.parameters()} | {m.id: m.name for m in model.materials()}

    lines.append('  subgraph QTPP["QTPP"]')
    for q in model.qtpp:
        lines.append(f'    {_node(q.id)}["{q.id}: {_label(q.element)}"]')
    lines.append("  end")
    lines.append('  subgraph CQAs["CQAs"]')
    for c in model.cqas:
        lines.append(f'    {_node(c.id)}["{c.id}: {_label(c.attribute)}"]')
    lines.append("  end")
    if model.kpas:
        lines.append('  subgraph KPAs["Key process attributes"]')
        for k in model.kpas:
            lines.append(f'    {_node(k.id)}["{k.id}: {_label(k.attribute)}"]')
        lines.append("  end")
    used = ({r.factor for r in model.risk if r.cqa or r.kpa}
            | {f for el in model.control_strategy for f in el.controls_factors})
    lines.append('  subgraph Factors["Process inputs"]')
    for fid in sorted(used & factors.keys()):
        lines.append(f'    {_node(fid)}["{fid}: {_label(factors[fid])}"]')
    lines.append("  end")
    lines.append('  subgraph Controls["Control strategy"]')
    for el in model.control_strategy:
        lines.append(f'    {_node(el.id)}["{el.id}: {el.type}"]')
    lines.append("  end")

    for c in model.cqas:
        for q in c.linked_qtpp:
            lines.append(f"  {_node(q)} --> {_node(c.id)}")
        for up in c.linked_cqas:
            lines.append(f"  {_node(c.id)} -.feeds.-> {_node(up)}")
    for r in model.risk:
        target = r.cqa or r.kpa
        if not target:
            continue  # effect-only lines (e.g. FMEA process effects) are not drawn
        rank = r.rank or (scheme.risk.label(r.scores) if scheme else None) or ""
        arrow = f"-- {rank} -->" if rank else "-->"
        lines.append(f"  {_node(r.factor)} {arrow} {_node(target)}")
    for el in model.control_strategy:
        for c in el.controls_cqas:
            lines.append(f"  {_node(el.id)} -.controls.-> {_node(c)}")
        for f in el.controls_factors:
            lines.append(f"  {_node(el.id)} -.controls.-> {_node(f)}")
    return "\n".join(lines) + "\n"
