"""Site and tech-transfer variants: one base model plus the changes a receiving site makes.

A variant lives in its own folder holding a single `variant.yaml`. It names a base model
folder and lists changes (modify, add or remove an element), each with a category, a
reason, sources and, where it matters, the studies that show comparability.

`load_variant` applies the changes to the base and returns both models, so the checker can
run on each and the comparability view can show what the transfer changed. A variant is a
separate layer, not a lifecycle stage: either model can be checked at any declared stage.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator, Literal

import yaml
from pydantic import Field, ValidationError, model_validator

from openqbd.checks import Context, Finding, default_stage, run_checks
from openqbd.loader import LoadError, load_model
from openqbd.model import QbDModel, Source, _Strict
from openqbd.schemes import load_scheme

VARIANT_FILE = "variant.yaml"

# Top-level sections an `add` can target, plus the two that live inside a unit operation.
_LIST_SECTIONS = ("qtpp", "cqas", "risk", "studies", "control_strategy")
_UO_SECTIONS = ("parameters", "materials")


class Change(_Strict):
    id: str
    category: Literal[
        "scale", "equipment", "supplier", "operating-range", "test-method",
        "specification", "facility", "other",
    ]
    action: Literal["modify", "add", "remove"] = "modify"
    target: str | None = None                 # modify / remove: the element id
    set: dict[str, Any] = Field(default_factory=dict)   # modify: fields to replace
    section: Literal["qtpp", "cqas", "risk", "studies", "control_strategy",
                     "parameters", "materials"] | None = None   # add
    unit_operation: str | None = None         # add to parameters / materials
    element: dict[str, Any] | None = None     # add: the new element
    reason: str | None = None
    evidence: list[str] = Field(default_factory=list)   # study ids showing comparability
    sources: list[Source] = Field(default_factory=list)

    @model_validator(mode="after")
    def _shape(self) -> "Change":
        if self.action in ("modify", "remove") and not self.target:
            raise ValueError(f"a '{self.action}' change needs a `target`")
        if self.action == "modify" and not self.set:
            raise ValueError("a 'modify' change needs `set`")
        if self.action == "modify" and "id" in self.set:
            raise ValueError("a change cannot rename an element; remove it and add a new one")
        if self.action == "add":
            if not self.section or not self.element:
                raise ValueError("an 'add' change needs `section` and `element`")
            if self.section in _UO_SECTIONS and not self.unit_operation:
                raise ValueError(f"adding to '{self.section}' needs `unit_operation`")
        return self

    @property
    def subject(self) -> str:
        return self.target or str((self.element or {}).get("id", "?"))


class Variant(_Strict):
    id: str
    name: str
    base: str                                 # path to the base model folder, relative to this file
    site: str
    data_class: str | None = None             # applies to the variant model (rule QBD010)
    description: str | None = None
    changes: list[Change] = Field(default_factory=list)


@dataclass
class Edit:
    """What one change did: the element, and each field's value before and after."""

    change: Change
    kind: str                                 # e.g. 'parameter', 'control element'
    before: dict[str, Any] = field(default_factory=dict)
    after: dict[str, Any] = field(default_factory=dict)


@dataclass
class LoadedVariant:
    variant: Variant
    base: QbDModel
    model: QbDModel                           # the base with the changes applied
    base_folder: Path
    edits: list[Edit]


_KIND = {"qtpp": "QTPP element", "cqas": "CQA", "risk": "risk link", "studies": "study",
         "control_strategy": "control element", "parameters": "parameter", "materials": "material"}


def _locate(data: dict[str, Any], element_id: str) -> tuple[list[dict[str, Any]], int, str] | None:
    """Find an element by id in the dumped model: (its list, its index, its section)."""
    for section in _LIST_SECTIONS:
        for i, el in enumerate(data[section]):
            if el["id"] == element_id:
                return data[section], i, section
    for uo in data["process"]["unit_operations"]:
        for section in _UO_SECTIONS:
            for i, el in enumerate(uo[section]):
                if el["id"] == element_id:
                    return uo[section], i, section
    return None


def _apply(base: QbDModel, variant: Variant) -> tuple[dict[str, Any], list[Edit], list[str]]:
    data = base.model_dump()
    edits: list[Edit] = []
    problems: list[str] = []
    for dup, n in Counter(c.id for c in variant.changes).items():
        if n > 1:
            problems.append(f"{VARIANT_FILE}: change id '{dup}' is used {n} times")
    for ch in variant.changes:
        where = f"{VARIANT_FILE} {ch.id}"
        if ch.action == "add":
            if _locate(data, ch.subject):
                problems.append(f"{where}: adds '{ch.subject}', which already exists")
                continue
            if ch.section in _UO_SECTIONS:
                uos = [u for u in data["process"]["unit_operations"] if u["id"] == ch.unit_operation]
                if not uos:
                    problems.append(f"{where}: unknown unit operation '{ch.unit_operation}'")
                    continue
                uos[0][ch.section].append(dict(ch.element))
            else:
                data[ch.section].append(dict(ch.element))
            edits.append(Edit(ch, _KIND[ch.section], after=dict(ch.element)))
            continue
        found = _locate(data, ch.target)
        if not found:
            problems.append(f"{where}: target '{ch.target}' is not in the base model")
            continue
        items, i, section = found
        if ch.action == "remove":
            edits.append(Edit(ch, _KIND[section], before=dict(items[i])))
            del items[i]
        else:
            old = items[i]
            edits.append(Edit(ch, _KIND[section],
                              before={k: old.get(k) for k in ch.set}, after=dict(ch.set)))
            items[i] = {**old, **ch.set}
    return data, edits, problems


def load_variant(folder: str | Path) -> LoadedVariant:
    folder = Path(folder)
    path = folder / VARIANT_FILE
    if not path.exists():
        raise LoadError([f"{folder}: {VARIANT_FILE} is required"])
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        variant = Variant.model_validate(raw)
    except yaml.YAMLError as exc:
        raise LoadError([f"{VARIANT_FILE}: not valid YAML: {exc}"]) from exc
    except ValidationError as exc:
        raise LoadError([f"{VARIANT_FILE}: {'.'.join(str(p) for p in e['loc']) or '(file)'}: {e['msg']}"
                         for e in exc.errors()]) from exc

    base_folder = (folder / variant.base).resolve()
    try:
        base = load_model(base_folder)
    except LoadError as exc:
        raise LoadError([f"base model {variant.base}: {p}" for p in exc.problems]) from exc

    data, edits, problems = _apply(base, variant)
    if problems:
        raise LoadError(problems)
    data["product"]["data_class"] = variant.data_class
    try:
        model = QbDModel.model_validate(data)
    except ValidationError as exc:
        raise LoadError([f"{VARIANT_FILE}: the changed model is invalid: "
                         f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}"
                         for e in exc.errors()]) from exc
    model.origin = dict(base.origin)
    for e in edits:
        model.origin[e.change.subject] = VARIANT_FILE
    return LoadedVariant(variant, base, model, base_folder, edits)


def review_changes(lv: LoadedVariant, stage: str | None = None) -> list[Finding]:
    """Rule QBD014: every change needs a reason and a source, and a change that touches
    what keeps a critical attribute under control needs comparability evidence (ICH Q5E)."""
    m = lv.model
    try:
        scheme = load_scheme(m.product.scoring_scheme, [lv.base_folder, lv.base_folder / "schemes"])
    except (FileNotFoundError, ValueError):
        scheme = None
    ctx = Context(m, scheme, stage if stage is not None else default_stage(m))
    base_ctx = Context(lv.base, scheme, ctx.stage)
    return list(_qbd014(lv, ctx, base_ctx))


def _qbd014(lv: LoadedVariant, ctx: Context, base_ctx: Context) -> Iterator[Finding]:
    def f(sev, ch: Change, msg: str) -> Finding:
        return Finding("QBD014", sev, ch.id, VARIANT_FILE, msg)

    def critical_ids(c: Context) -> set[str]:
        if not c.scheme:
            return set()
        return {q.id for q in c.model.cqas if c.cqa_label(q) in c.scheme.cqa.escalate}

    critical = critical_ids(base_ctx) | critical_ids(ctx)
    studies = {s.id for s in ctx.model.studies}
    sensitive: dict[str, str] = {}
    for model in (lv.base, ctx.model):
        for p in model.parameters():
            if p.classification == "CPP":
                sensitive.setdefault(p.id, "a CPP")
        for x in model.materials():
            if x.classification == "CMA":
                sensitive.setdefault(x.id, "a CMA")
        for el in model.control_strategy:
            hit = sorted(set(el.controls_cqas) & critical)
            if hit and base_ctx.applies(el.stage):
                sensitive.setdefault(el.id, f"a control element for critical {', '.join(hit)}")
                for factor in el.controls_factors:
                    sensitive.setdefault(factor, f"controlled for critical {', '.join(hit)} by {el.id}")
        for q in model.cqas:
            if q.id in critical:
                sensitive.setdefault(q.id, "a critical attribute")

    for ch in lv.variant.changes:
        if not (ch.reason or "").strip():
            yield f("error", ch, f"{ch.action} of {ch.subject} has no stated reason")
        if not ch.sources:
            yield f("warn", ch, f"{ch.action} of {ch.subject} has no source")
        for ref in ch.evidence:
            if ref not in studies:
                yield f("error", ch, f"evidence refers to unknown study '{ref}'")
        why = sensitive.get(ch.subject)
        if why and not ch.evidence:
            yield f("warn", ch, f"{ch.action} of {ch.subject} ({why}) cites no comparability evidence")


@dataclass
class Comparison:
    stage: str | None
    review: list[Finding]
    new: list[Finding]
    resolved: list[Finding]
    unchanged: int

    @property
    def new_errors(self) -> int:
        return sum(x.severity == "error" for x in self.new)

    @property
    def failed(self) -> bool:
        return bool(self.new_errors or any(x.severity == "error" for x in self.review))


def _key(x: Finding) -> tuple[str, str, str, str]:
    # The file is left out: a changed element moves to variant.yaml but is the same finding.
    return (x.rule, x.severity, x.element, x.message)


def compare(lv: LoadedVariant, stage: str | None = None) -> Comparison:
    """Run the checker on the base and on the variant, at the same stage, and diff the findings."""
    if stage is None:
        stage = default_stage(lv.model)
    base_findings = run_checks(lv.base, lv.base_folder, stage=stage)
    var_findings = run_checks(lv.model, lv.base_folder, stage=stage)
    base_keys = {_key(x) for x in base_findings}
    var_keys = {_key(x) for x in var_findings}
    return Comparison(
        stage=stage,
        review=review_changes(lv, stage),
        new=[x for x in var_findings if _key(x) not in base_keys],
        resolved=[x for x in base_findings if _key(x) not in var_keys],
        unchanged=sum(_key(x) in base_keys for x in var_findings),
    )


def _fmt(value: Any) -> str:
    return "(none)" if value is None else repr(value) if isinstance(value, str) else str(value)


def comparability_text(lv: LoadedVariant, cmp: Comparison) -> str:
    v = lv.variant
    out = [f"Variant {v.id}: {v.name}",
           f"Site: {v.site}",
           f"Base: {v.base} ({lv.base.product.name})"]
    if cmp.stage:
        out.append(f"Lifecycle stage: {cmp.stage} (of {', '.join(lv.model.product.lifecycle)})")
    out += ["", f"Changes ({len(lv.edits)}):"]
    for e in lv.edits:
        ch = e.change
        out.append(f"  {ch.id} [{ch.category}] {ch.action} {e.kind} {ch.subject}")
        if ch.action == "modify":
            for k, new in e.after.items():
                out.append(f"      {k}: {_fmt(e.before.get(k))} -> {_fmt(new)}")
        if ch.reason:
            out.append(f"      reason: {ch.reason}")
        if ch.evidence:
            out.append(f"      evidence: {', '.join(ch.evidence)}")
    out += ["", "Change review (QBD014):"]
    out += [f"  {x.as_text()}" for x in cmp.review] or ["  no problems"]
    out += ["", "Checker, base vs variant:", "  New in the variant:"]
    out += [f"    {x.as_text()}" for x in cmp.new] or ["    none"]
    out.append("  Resolved in the variant:")
    out += [f"    {x.as_text()}" for x in cmp.resolved] or ["    none"]
    out.append(f"  Unchanged: {cmp.unchanged} finding(s)")
    out.append("")
    if cmp.new_errors:
        out.append(f"Control strategy does not hold at the receiving site: {cmp.new_errors} new error(s).")
    else:
        out.append("Control strategy holds: the transfer introduces no new errors.")
    return "\n".join(out) + "\n"
