"""Read a product model folder into a QbDModel, with errors that name the file."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from openqbd.model import (
    CQA,
    KPA,
    ControlElement,
    Process,
    Product,
    QbDModel,
    QTPPElement,
    RiskLink,
    Study,
)

# file name -> (model field, element type, is_list)
_FILES: dict[str, tuple[str, type, bool]] = {
    "product.yaml": ("product", Product, False),
    "qtpp.yaml": ("qtpp", QTPPElement, True),
    "cqas.yaml": ("cqas", CQA, True),
    "kpas.yaml": ("kpas", KPA, True),
    "process.yaml": ("process", Process, False),
    "risk.yaml": ("risk", RiskLink, True),
    "studies.yaml": ("studies", Study, True),
    "control_strategy.yaml": ("control_strategy", ControlElement, True),
}


class LoadError(Exception):
    """A model folder could not be read. `problems` lists every problem found."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("\n".join(problems))


def _describe(err: ValidationError, filename: str, item: Any, index: int | None) -> list[str]:
    where = filename
    if index is not None:
        label = item.get("id") if isinstance(item, dict) else None
        where += f" item {index + 1}" + (f" ({label})" if label else "")
    out = []
    for e in err.errors():
        loc = ".".join(str(p) for p in e["loc"]) or "(item)"
        out.append(f"{where}: {loc}: {e['msg']}")
    return out


def load_model(folder: str | Path) -> QbDModel:
    folder = Path(folder)
    if not folder.is_dir():
        raise LoadError([f"{folder}: not a folder"])
    if not (folder / "product.yaml").exists():
        raise LoadError([f"{folder}: product.yaml is required"])

    problems: list[str] = []
    fields: dict[str, Any] = {}
    origin: dict[str, str] = {}

    for filename, (field, cls, is_list) in _FILES.items():
        path = folder / filename
        if not path.exists():
            continue
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            problems.append(f"{filename}: not valid YAML: {exc}")
            continue
        if raw is None:
            raw = [] if is_list else {}

        if is_list:
            if not isinstance(raw, list):
                problems.append(f"{filename}: expected a list of items")
                continue
            items = []
            for i, item in enumerate(raw):
                try:
                    obj = cls.model_validate(item)
                except ValidationError as exc:
                    problems.extend(_describe(exc, filename, item, i))
                    continue
                items.append(obj)
                origin[obj.id] = filename
            fields[field] = items
        else:
            try:
                obj = cls.model_validate(raw)
            except ValidationError as exc:
                problems.extend(_describe(exc, filename, raw, None))
                continue
            fields[field] = obj
            if isinstance(obj, Product):
                origin[obj.id] = filename
            if isinstance(obj, Process):
                for uo in obj.unit_operations:
                    origin[uo.id] = filename
                    for p in uo.parameters:
                        origin[p.id] = filename
                    for m in uo.materials:
                        origin[m.id] = filename

    unknown = sorted(
        p.name for p in folder.glob("*.yaml") if p.name not in _FILES
    )
    for name in unknown:
        problems.append(f"{name}: not part of format v0.1 (expected one of {', '.join(_FILES)})")

    if problems:
        raise LoadError(problems)

    model = QbDModel(**fields)
    model.origin = origin
    return model
