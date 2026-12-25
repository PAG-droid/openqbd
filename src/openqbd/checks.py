"""Gap checker: rules that find breaks in the QbD chain.

Each rule is one function taking a Context and yielding Findings. Add a rule by
writing a function and registering it in RULES; give it its own test.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator, Literal

from openqbd.model import ALLOWED_DATA_CLASSES, CQA, QbDModel, RiskLink
from openqbd.schemes import Scheme, load_scheme

Severity = Literal["error", "warn", "info"]


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: Severity
    element: str
    file: str
    message: str

    def as_text(self) -> str:
        return f"{self.severity.upper():5} {self.rule} {self.file} {self.element}: {self.message}"


@dataclass
class Context:
    model: QbDModel
    scheme: Scheme | None
    # Lifecycle stage being checked; None when the product declares no lifecycle.
    stage: str | None = None

    def file_of(self, element_id: str) -> str:
        return self.model.origin.get(element_id, "?")

    def finding(self, rule: str, severity: Severity, element_id: str, message: str) -> Finding:
        return Finding(rule, severity, element_id, self.file_of(element_id), message)

    def cqa_label(self, cqa: CQA) -> str | None:
        """Effective criticality at the checked stage.

        The latest reclassification at or before the stage wins; otherwise the stated
        criticality, else the one the scheme derives from the scores.
        """
        order = self.model.product.lifecycle
        if self.stage in order:
            here = order.index(self.stage)
            applicable = [r for r in cqa.reclassified if r.stage in order and order.index(r.stage) <= here]
            if applicable:
                return max(applicable, key=lambda r: order.index(r.stage)).criticality
        if cqa.criticality:
            return cqa.criticality
        return self.scheme.cqa.label(cqa.scores) if self.scheme else None

    def applies(self, element_stage: str | None) -> bool:
        """Whether a stage-scoped element counts at the checked stage."""
        return element_stage is None or self.stage is None or element_stage == self.stage

    def at_stage(self) -> str:
        return f" at stage '{self.stage}'" if self.stage else ""

    def risk_label(self, link: RiskLink) -> str | None:
        if link.rank:
            return link.rank
        return self.scheme.risk.label(link.scores) if self.scheme else None


Rule = Callable[[Context], Iterator[Finding]]


def qbd001_critical_cqa_without_control(ctx: Context) -> Iterator[Finding]:
    if not ctx.scheme:
        return
    controlled: set[str] = set()
    reported: set[str] = set()
    for el in ctx.model.control_strategy:
        if ctx.applies(el.stage):
            (reported if el.type == "characterization" else controlled).update(el.controls_cqas)
    for cqa in ctx.model.cqas:
        label = ctx.cqa_label(cqa)
        if label not in ctx.scheme.cqa.escalate or cqa.id in controlled:
            continue
        if cqa.id in reported:
            yield ctx.finding("QBD001", "warn", cqa.id,
                              f"'{cqa.attribute}' is {label}{ctx.at_stage()} but is only characterized "
                              "(results reported, no acceptance criterion)")
        else:
            yield ctx.finding("QBD001", "error", cqa.id,
                              f"'{cqa.attribute}' is {label}{ctx.at_stage()} but no control element covers it")


def qbd002_high_risk_without_evidence(ctx: Context) -> Iterator[Finding]:
    if not ctx.scheme:
        return
    for link in ctx.model.risk:
        if ctx.risk_label(link) in ctx.scheme.risk.escalate and not link.evidence:
            yield ctx.finding("QBD002", "warn", link.id,
                              f"{link.factor} -> {link.target} is ranked {ctx.risk_label(link)} with no supporting study")


def qbd003_score_without_rationale(ctx: Context) -> Iterator[Finding]:
    for el in [*ctx.model.cqas, *ctx.model.risk]:
        judged = el.scores or (el.criticality if isinstance(el, CQA) else el.rank)
        if judged and not (el.rationale or "").strip():
            yield ctx.finding("QBD003", "error", el.id, "scored or classified with no rationale")


def qbd004_rationale_without_source(ctx: Context) -> Iterator[Finding]:
    m = ctx.model
    for el in [*m.qtpp, *m.cqas, *m.risk, *m.control_strategy]:
        if (el.rationale or "").strip() and not el.sources:
            yield ctx.finding("QBD004", "warn", el.id, "rationale given with no source")


def qbd005_cpp_not_in_risk(ctx: Context) -> Iterator[Finding]:
    assessed = {link.factor for link in ctx.model.risk}
    for p in ctx.model.parameters():
        if p.classification == "CPP" and p.id not in assessed:
            yield ctx.finding("QBD005", "warn", p.id,
                              f"'{p.name}' is classed CPP but no risk link assesses it")


def qbd006_cqa_without_qtpp(ctx: Context) -> Iterator[Finding]:
    for cqa in ctx.model.cqas:
        if not cqa.linked_qtpp and not cqa.linked_cqas:
            yield ctx.finding("QBD006", "error", cqa.id,
                              f"'{cqa.attribute}' is linked to no QTPP element and no other attribute")


def qbd007_id_integrity(ctx: Context) -> Iterator[Finding]:
    m = ctx.model
    all_ids = ([m.product.id] + [e.id for e in m.qtpp] + [e.id for e in m.cqas]
               + [u.id for u in m.process.unit_operations]
               + [p.id for p in m.parameters()] + [x.id for x in m.materials()]
               + [e.id for e in m.risk] + [e.id for e in m.studies] + [e.id for e in m.control_strategy])
    for dup, n in Counter(all_ids).items():
        if n > 1:
            yield ctx.finding("QBD007", "error", dup, f"id is used {n} times")

    qtpp = {e.id for e in m.qtpp}
    cqas = {e.id for e in m.cqas}
    factors = {p.id for p in m.parameters()} | {x.id for x in m.materials()}
    studies = {s.id for s in m.studies}

    def dangling(owner: str, field: str, refs: list[str], valid: set[str], kind: str):
        for ref in refs:
            if ref not in valid:
                yield ctx.finding("QBD007", "error", owner, f"{field} refers to unknown {kind} '{ref}'")

    for c in m.cqas:
        yield from dangling(c.id, "linked_qtpp", c.linked_qtpp, qtpp, "QTPP element")
        yield from dangling(c.id, "linked_cqas", c.linked_cqas, cqas, "CQA")
    for r in m.risk:
        yield from dangling(r.id, "factor", [r.factor], factors, "parameter or material")
        if r.cqa:
            yield from dangling(r.id, "cqa", [r.cqa], cqas, "CQA")
        yield from dangling(r.id, "evidence", r.evidence, studies, "study")
    for s in m.studies:
        yield from dangling(s.id, "factors", s.factors, factors, "parameter or material")
        yield from dangling(s.id, "responses", s.responses, cqas, "CQA")
    for el in m.control_strategy:
        yield from dangling(el.id, "controls_cqas", el.controls_cqas, cqas, "CQA")
        yield from dangling(el.id, "controls_factors", el.controls_factors, factors, "parameter or material")


def qbd008_override_without_reason(ctx: Context) -> Iterator[Finding]:
    if not ctx.scheme:
        return
    for cqa in ctx.model.cqas:
        derived = ctx.scheme.cqa.label(cqa.scores)
        if cqa.criticality and derived and cqa.criticality != derived and not cqa.criticality_override_reason:
            yield ctx.finding("QBD008", "error", cqa.id,
                              f"criticality '{cqa.criticality}' contradicts the scheme ('{derived}') with no stated reason")
    for link in ctx.model.risk:
        derived = ctx.scheme.risk.label(link.scores)
        if link.rank and derived and link.rank != derived and not link.rank_override_reason:
            yield ctx.finding("QBD008", "error", link.id,
                              f"rank '{link.rank}' contradicts the scheme ('{derived}') with no stated reason")


def qbd009_study_without_factor_or_response(ctx: Context) -> Iterator[Finding]:
    for s in ctx.model.studies:
        if not s.factors or not s.responses:
            missing = " and ".join(x for x, v in (("factors", s.factors), ("responses", s.responses)) if not v)
            yield ctx.finding("QBD009", "warn", s.id, f"study names no {missing}")


def qbd010_data_class(ctx: Context) -> Iterator[Finding]:
    dc = ctx.model.product.data_class
    if dc not in ALLOWED_DATA_CLASSES:
        yield ctx.finding("QBD010", "error", ctx.model.product.id,
                          f"data_class is {dc!r}; must be one of {', '.join(ALLOWED_DATA_CLASSES)}. "
                          "Real product data does not belong in a shared model.")


def qbd011_scores_off_scheme(ctx: Context) -> Iterator[Finding]:
    if not ctx.scheme:
        return
    for cqa in ctx.model.cqas:
        if cqa.scores:
            for problem in ctx.scheme.cqa.score_problems(cqa.scores):
                yield ctx.finding("QBD011", "error", cqa.id, problem)
    for link in ctx.model.risk:
        if link.scores:
            for problem in ctx.scheme.risk.score_problems(link.scores):
                yield ctx.finding("QBD011", "error", link.id, problem)


RULES: list[Rule] = [
    qbd001_critical_cqa_without_control,
    qbd002_high_risk_without_evidence,
    qbd003_score_without_rationale,
    qbd004_rationale_without_source,
    qbd005_cpp_not_in_risk,
    qbd006_cqa_without_qtpp,
    qbd007_id_integrity,
    qbd008_override_without_reason,
    qbd009_study_without_factor_or_response,
    qbd010_data_class,
    qbd011_scores_off_scheme,
]


def qbd012_declared_part_present(ctx: Context) -> Iterator[Finding]:
    m = ctx.model
    present = {"process": bool(m.process.unit_operations), "risk": bool(m.risk),
               "studies": bool(m.studies), "control_strategy": bool(m.control_strategy)}
    for part in m.product.not_yet_modelled:
        if present[part]:
            yield ctx.finding("QBD012", "warn", m.product.id,
                              f"'{part}' is declared not yet modelled but has content; remove it from not_yet_modelled")


RULES.append(qbd012_declared_part_present)


def qbd013_lifecycle_integrity(ctx: Context) -> Iterator[Finding]:
    """Reclassifications need a reason, a source and a known stage and label; stages must be declared."""
    m = ctx.model
    order = m.product.lifecycle
    for dup, n in Counter(order).items():
        if n > 1:
            yield ctx.finding("QBD013", "error", m.product.id, f"lifecycle stage '{dup}' is listed {n} times")

    def unknown_stage(owner: str, stage: str):
        if not order:
            return f"uses stage '{stage}' but the product declares no lifecycle"
        if stage not in order:
            return f"uses stage '{stage}', which is not in the lifecycle {order}"
        return None

    labels = {t.label for t in ctx.scheme.cqa.thresholds} if ctx.scheme else None
    for cqa in m.cqas:
        for r in cqa.reclassified:
            problem = unknown_stage(cqa.id, r.stage)
            if problem:
                yield ctx.finding("QBD013", "error", cqa.id, f"reclassification {problem}")
            if not r.reason:
                yield ctx.finding("QBD013", "error", cqa.id,
                                  f"reclassified to '{r.criticality}' at '{r.stage}' with no stated reason")
            if not r.sources:
                yield ctx.finding("QBD013", "warn", cqa.id,
                                  f"reclassification at '{r.stage}' has no source")
            if labels is not None and r.criticality not in labels:
                yield ctx.finding("QBD013", "error", cqa.id,
                                  f"reclassified to '{r.criticality}', which is not a criticality "
                                  f"in the scheme ({', '.join(sorted(labels))})")
    for el in m.control_strategy:
        if el.stage:
            problem = unknown_stage(el.id, el.stage)
            if problem:
                yield ctx.finding("QBD013", "error", el.id, f"control element {problem}")


RULES.append(qbd013_lifecycle_integrity)

# Rules that only make sense once a part of the model exists.
REQUIRES: dict[Rule, str] = {
    qbd001_critical_cqa_without_control: "control_strategy",
    qbd002_high_risk_without_evidence: "studies",
    qbd005_cpp_not_in_risk: "risk",
}


def default_stage(model: QbDModel) -> str | None:
    """The stage checked when none is requested: the last declared lifecycle stage."""
    return model.product.lifecycle[-1] if model.product.lifecycle else None


def run_checks(model: QbDModel, model_folder: str | Path | None = None,
               stage: str | None = None) -> list[Finding]:
    """Run every rule. A missing scheme is itself reported, and scheme-based rules are skipped.

    Rules needing a part the product declares `not_yet_modelled` are skipped, and each
    skip is reported as an `info` finding so an incomplete model is never mistaken for a clean one.

    `stage` selects the lifecycle stage to evaluate (default: the last declared one).
    It must be one of the product's `lifecycle` stages.
    """
    if stage is None:
        stage = default_stage(model)
    elif stage not in model.product.lifecycle:
        raise ValueError(f"stage '{stage}' is not in the product's lifecycle {model.product.lifecycle}")
    findings: list[Finding] = []
    search = [Path(model_folder), Path(model_folder) / "schemes"] if model_folder else []
    try:
        scheme = load_scheme(model.product.scoring_scheme, search)
    except (FileNotFoundError, ValueError) as exc:
        scheme = None
        findings.append(Finding("QBD000", "error", model.product.id, "product.yaml",
                                f"scoring scheme unusable: {exc}"))
    ctx = Context(model, scheme, stage)
    pending = set(model.product.not_yet_modelled)
    for rule in RULES:
        needed = REQUIRES.get(rule)
        if needed in pending:
            code = rule.__name__.split("_")[0].upper()
            findings.append(Finding(code, "info", model.product.id, "product.yaml",
                                    f"skipped: '{needed}' is declared not yet modelled"))
            continue
        findings.extend(rule(ctx))
    return findings
