"""Pluggable scoring schemes: scales, how scores combine, and the thresholds that label them."""

from __future__ import annotations

import math
from importlib import resources
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, model_validator

# Bundled schemes live in the repository's top-level schemes/ folder. A wheel ships
# them inside the package as openqbd/_schemes (see pyproject.toml, force-include);
# a source checkout or editable install reads the repository folder directly.
_PACKAGED = Path(str(resources.files("openqbd") / "_schemes"))
_CHECKOUT = Path(__file__).resolve().parents[2] / "schemes"


def bundled_scheme_dirs() -> list[Path]:
    """Folders holding the bundled schemes, packaged copy first."""
    return [d for d in (_PACKAGED, _CHECKOUT) if d.is_dir()]


class Threshold(BaseModel):
    model_config = ConfigDict(extra="forbid")
    min: float
    label: str


class Axis(BaseModel):
    """How one kind of element (CQAs, or risk links) is scored."""

    model_config = ConfigDict(extra="forbid")
    factors: list[str]
    scales: dict[str, list[float]]
    combine: Literal["product", "sum"]
    thresholds: list[Threshold]
    escalate: list[str]

    @model_validator(mode="after")
    def _consistent(self) -> "Axis":
        if set(self.scales) != set(self.factors):
            raise ValueError("scales must define exactly the listed factors")
        mins = [t.min for t in self.thresholds]
        if mins != sorted(mins, reverse=True):
            raise ValueError("thresholds must be listed from highest min to lowest")
        labels = {t.label for t in self.thresholds}
        if not set(self.escalate) <= labels:
            raise ValueError("escalate labels must be threshold labels")
        return self

    def score_problems(self, scores: dict[str, float]) -> list[str]:
        out = []
        missing = [f for f in self.factors if f not in scores]
        extra = [k for k in scores if k not in self.factors]
        if missing:
            out.append(f"missing score(s): {', '.join(missing)}")
        if extra:
            out.append(f"score(s) not in this scheme: {', '.join(extra)}")
        for f in self.factors:
            if f in scores and scores[f] not in self.scales[f]:
                out.append(f"{f}={scores[f]:g} is not on the scale {self.scales[f]}")
        return out

    def label(self, scores: dict[str, float]) -> str | None:
        """The derived label, or None when the scores are incomplete or off-scale."""
        if self.score_problems(scores):
            return None
        values = [scores[f] for f in self.factors]
        total = math.prod(values) if self.combine == "product" else sum(values)
        for t in self.thresholds:
            if total >= t.min:
                return t.label
        return None


class Scheme(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    status: Literal["illustrative", "verified"]
    source: str | None = None
    cqa: Axis
    risk: Axis

    @model_validator(mode="after")
    def _verified_needs_source(self) -> "Scheme":
        if self.status == "verified" and not self.source:
            raise ValueError("a verified scheme must state its source")
        return self


def load_scheme(scheme_id: str, search: list[Path] | None = None) -> Scheme:
    """Find `<scheme_id>.yaml` in the given folders, then in the bundled schemes."""
    for folder in (search or []) + bundled_scheme_dirs():
        path = Path(folder) / f"{scheme_id}.yaml"
        if path.exists():
            return Scheme.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    raise FileNotFoundError(f"scoring scheme '{scheme_id}' not found")
