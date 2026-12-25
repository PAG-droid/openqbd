"""Typed objects for an OpenQbD product model (format v0.1, see docs/model-format.md)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ALLOWED_DATA_CLASSES = ("public-case-study", "synthetic")


class _Strict(BaseModel):
    # Unknown keys are an error: a typo in a field name must never pass silently.
    model_config = ConfigDict(extra="forbid")


class Source(_Strict):
    type: Literal["doi", "url", "guideline", "case-study", "synthetic"]
    ref: str
    locator: str | None = None


class Product(_Strict):
    id: str
    name: str
    modality: str
    stage: Literal["early-development", "late-development", "commercial"]
    scoring_scheme: str
    # Validated by rule QBD010 rather than here, so the problem is reported as a
    # finding alongside the others instead of stopping the load.
    data_class: str | None = None
    # Parts deliberately not modelled yet (e.g. an early-stage product, or a worked
    # example built in stages). Rules that depend on them are skipped and reported
    # as skipped, never silently.
    not_yet_modelled: list[Literal["process", "risk", "studies", "control_strategy"]] = Field(
        default_factory=list)
    # Lifecycle stages, in order (e.g. [early, late-stage, final]). Names are free text.
    # Attributes can be reclassified at a later stage and control elements can belong to
    # one stage; the checker evaluates one stage at a time (the last, by default).
    # Distinct from `stage` above, which says where the product is today.
    lifecycle: list[str] = Field(default_factory=list)


class QTPPElement(_Strict):
    id: str
    element: str
    target: str
    rationale: str | None = None
    sources: list[Source] = Field(default_factory=list)


class Reclassification(_Strict):
    """A change of criticality from a lifecycle stage onwards, with its reason and source."""

    stage: str
    criticality: str
    reason: str | None = None
    sources: list[Source] = Field(default_factory=list)


class CQA(_Strict):
    id: str
    attribute: str
    category: Literal[
        "identity", "potency", "purity", "impurity", "safety", "quantity",
        "structure-function", "stability", "other",
    ]
    group: str | None = None          # the heading the source uses, kept verbatim
    test_method: str | None = None
    linked_qtpp: list[str] = Field(default_factory=list)
    # For intermediate or in-process attributes: the attribute(s) they feed, e.g. a
    # drug-substance attribute that "impacts potency CQA".
    linked_cqas: list[str] = Field(default_factory=list)
    scores: dict[str, float] = Field(default_factory=dict)
    criticality: str | None = None
    criticality_override_reason: str | None = None
    # Criticality from a later lifecycle stage onwards; scores keep their original stage.
    reclassified: list[Reclassification] = Field(default_factory=list)
    rationale: str | None = None
    sources: list[Source] = Field(default_factory=list)


class Parameter(_Strict):
    id: str
    name: str
    step: str | None = None           # process step within the unit operation
    classification: Literal["CPP", "KPP", "non-critical", "unclassified"] = "unclassified"
    normal_operating_range: str | None = None
    proven_acceptable_range: str | None = None
    note: str | None = None
    sources: list[Source] = Field(default_factory=list)


class Material(_Strict):
    id: str
    name: str
    classification: Literal["CMA", "non-critical", "unclassified"] = "unclassified"


class UnitOperation(_Strict):
    id: str
    name: str
    parameters: list[Parameter] = Field(default_factory=list)
    materials: list[Material] = Field(default_factory=list)


class Process(_Strict):
    unit_operations: list[UnitOperation] = Field(default_factory=list)


class RiskLink(_Strict):
    """One line of a risk assessment: a process input and what it could affect.

    Target either a modelled quality attribute (`cqa`), or, as FMEAs often do, a
    failure effect stated in words (`effect`), or both.
    """

    id: str
    factor: str
    cqa: str | None = None
    effect: str | None = None
    cause: str | None = None
    current_controls: str | None = None
    recommended_actions: str | None = None
    method: Literal["fmea", "matrix", "ishikawa-derived", "other"]
    scores: dict[str, float] = Field(default_factory=dict)
    rank: str | None = None
    rank_override_reason: str | None = None
    rationale: str | None = None
    evidence: list[str] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)

    @model_validator(mode="after")
    def _has_target(self) -> "RiskLink":
        if not self.cqa and not self.effect:
            raise ValueError("a risk link needs a `cqa`, an `effect`, or both")
        return self

    @property
    def target(self) -> str:
        return self.cqa or f"effect '{self.effect}'"


class Study(_Strict):
    id: str
    type: Literal["doe", "ofat", "prior-knowledge", "literature", "platform-data"]
    design: str | None = None
    factors: list[str] = Field(default_factory=list)
    responses: list[str] = Field(default_factory=list)
    outcome: str | None = None
    results_file: str | None = None
    sources: list[Source] = Field(default_factory=list)


class ControlElement(_Strict):
    id: str
    type: Literal[
        "release-specification",
        "in-process-control",
        "parameter-control",
        "raw-material-specification",
        "procedural",
        "process-validation",
        "stability",
        "characterization",
    ]
    controls_cqas: list[str] = Field(default_factory=list)
    controls_factors: list[str] = Field(default_factory=list)
    description: str
    acceptance_criterion: str | None = None
    rationale: str | None = None
    # Lifecycle stage this element belongs to; None means every stage.
    stage: str | None = None
    sources: list[Source] = Field(default_factory=list)


class QbDModel(_Strict):
    """A whole product model, as loaded from one folder."""

    product: Product
    qtpp: list[QTPPElement] = Field(default_factory=list)
    cqas: list[CQA] = Field(default_factory=list)
    process: Process = Field(default_factory=Process)
    risk: list[RiskLink] = Field(default_factory=list)
    studies: list[Study] = Field(default_factory=list)
    control_strategy: list[ControlElement] = Field(default_factory=list)

    # Set by the loader: which file each element came from, for error messages.
    origin: dict[str, str] = Field(default_factory=dict, exclude=True)

    def parameters(self) -> list[Parameter]:
        return [p for uo in self.process.unit_operations for p in uo.parameters]

    def materials(self) -> list[Material]:
        return [m for uo in self.process.unit_operations for m in uo.materials]
