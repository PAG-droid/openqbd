"""Lifecycle stages (issue #7): stage-aware criticality, stage-scoped controls, rule QBD013."""

from pathlib import Path

import pytest

from openqbd.checks import run_checks
from openqbd.cli import main
from openqbd.loader import load_model
from openqbd.model import Reclassification, Source

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "synthetic-conjugate"
SRC = [Source(type="synthetic", ref="test")]


@pytest.fixture
def model():
    m = load_model(EXAMPLE)
    m.product.lifecycle = ["early", "final"]
    return m


def found(model, stage=None):
    return sorted((f.rule, f.severity, f.element) for f in run_checks(model, stage=stage))


def drop_controls_of(model, cqa_id):
    model.control_strategy = [c for c in model.control_strategy if cqa_id not in c.controls_cqas]


def test_lifecycle_alone_changes_nothing(model):
    assert found(model) == []
    assert found(model, "early") == []


def test_reclassification_applies_from_its_stage_onwards(model):
    drop_controls_of(model, "CQA-02")
    model.cqas[1].reclassified = [Reclassification(stage="final", criticality="non-critical",
                                                   reason="new data", sources=SRC)]
    assert found(model) == []                                  # default = last stage, "final"
    assert found(model, "early") == [("QBD001", "error", "CQA-02")]


def test_stage_scoped_control_counts_only_at_its_stage(model):
    for c in model.control_strategy:
        if "CQA-02" in c.controls_cqas:
            c.stage = "early"
    assert found(model, "early") == []
    assert found(model) == [("QBD001", "error", "CQA-02")]


def test_qbd013_reclassification_needs_reason_and_source(model):
    model.cqas[0].reclassified = [Reclassification(stage="final", criticality="critical")]
    assert found(model) == [("QBD013", "error", "CQA-01"), ("QBD013", "warn", "CQA-01")]


def test_qbd013_reclassification_to_unknown_label(model):
    model.cqas[0].reclassified = [Reclassification(stage="final", criticality="kinda-critical",
                                                   reason="r", sources=SRC)]
    assert ("QBD013", "error", "CQA-01") in found(model)


def test_qbd013_unknown_or_undeclared_stage(model):
    model.cqas[0].reclassified = [Reclassification(stage="phase-9", criticality="critical",
                                                   reason="r", sources=SRC)]
    model.control_strategy[0].stage = "phase-9"
    # CS-01 no longer applies at "final", so CQA-01 is also reported uncontrolled.
    assert found(model) == [("QBD001", "error", "CQA-01"),
                            ("QBD013", "error", "CQA-01"), ("QBD013", "error", "CS-01")]
    model.product.lifecycle = []
    assert ("QBD013", "error", "CS-01") in found(model)


def test_qbd013_duplicate_stage(model):
    model.product.lifecycle = ["early", "final", "early"]
    assert ("QBD013", "error", "synthetic-conjugate") in found(model, "final")


def test_requesting_an_undeclared_stage_is_refused(model):
    with pytest.raises(ValueError):
        run_checks(model, stage="phase-9")


def test_cli_stage_option(capsys):
    avax = Path(__file__).resolve().parents[1] / "examples" / "a-vax"
    assert main(["check", str(avax), "--stage", "late-stage"]) == 1
    assert "Lifecycle stage: late-stage" in capsys.readouterr().out
    assert main(["check", str(avax), "--stage", "phase-9"]) == 2
