"""Key process attributes (issue #6): kpas.yaml, risk and study links, rule QBD015."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from openqbd.checks import run_checks
from openqbd.loader import load_model
from openqbd.model import KPA, RiskLink
from openqbd.views import traceability_mermaid

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "synthetic-conjugate"


@pytest.fixture
def model():
    m = load_model(EXAMPLE)
    m.kpas = [KPA(id="KPA-01", attribute="Conjugation yield", category="yield")]
    return m


def found(model):
    return sorted((f.rule, f.severity, f.element) for f in run_checks(model, EXAMPLE))


def test_unmeasured_key_kpa_warns(model):
    assert found(model) == [("QBD015", "warn", "KPA-01")]


def test_measured_kpa_is_clean(model):
    model.studies[0].responses.append("KPA-01")
    assert found(model) == []


def test_non_key_kpa_needs_no_study(model):
    model.kpas[0].classification = "non-key"
    assert found(model) == []


def test_kpa_is_never_a_qbd001_gap(model):
    # No control element covers the KPA, and that is not a finding.
    model.studies[0].responses.append("KPA-01")
    assert not [f for f in run_checks(model, EXAMPLE) if f.rule == "QBD001"]


def test_risk_link_can_target_a_kpa(model):
    model.studies[0].responses.append("KPA-01")
    model.risk.append(RiskLink(id="RL-K1", factor="PP-01-03", kpa="KPA-01", method="other"))
    assert found(model) == []
    assert "PP_01_03 --> KPA_01" in traceability_mermaid(model)


def test_dangling_kpa_references(model):
    model.studies[0].responses.append("KPA-99")
    model.risk.append(RiskLink(id="RL-K1", factor="PP-01-03", kpa="KPA-98", method="other"))
    msgs = {f.message for f in run_checks(model, EXAMPLE) if f.rule == "QBD007"}
    assert "responses refers to unknown CQA or KPA 'KPA-99'" in msgs
    assert "kpa refers to unknown KPA 'KPA-98'" in msgs


def test_kpa_ids_count_for_duplicates(model):
    model.kpas.append(KPA(id="CQA-01", attribute="clash", category="other", classification="non-key"))
    assert ("QBD007", "error", "CQA-01") in found(model)


def test_kpa_rationale_needs_a_source(model):
    model.studies[0].responses.append("KPA-01")
    model.kpas[0].rationale = "because"
    assert found(model) == [("QBD004", "warn", "KPA-01")]


def test_risk_link_cannot_target_cqa_and_kpa():
    with pytest.raises(ValidationError, match="not both"):
        RiskLink(id="RL-1", factor="PP-1", cqa="CQA-01", kpa="KPA-01", method="other")


def test_a_vax_yield_is_a_measured_kpa():
    m = load_model(ROOT / "examples" / "a-vax")
    assert [k.id for k in m.kpas] == ["KPA-01"]
    assert "KPA-01" in m.studies[0].responses
    assert not [f for f in run_checks(m, ROOT / "examples" / "a-vax") if f.rule == "QBD015"]
