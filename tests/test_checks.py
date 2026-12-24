"""Each rule gets a test that breaks the clean synthetic example in exactly one way."""

from pathlib import Path

import pytest

from openqbd.checks import run_checks
from openqbd.loader import LoadError, load_model
from openqbd.model import CQA, Parameter, Source, Study

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "synthetic-conjugate"


@pytest.fixture
def model():
    return load_model(EXAMPLE)


def rules_hit(model):
    return sorted({f.rule for f in run_checks(model)})


def test_example_is_clean_except_known_warning(model):
    # RL-03 is ranked medium, so it needs no evidence; the example has no errors.
    findings = run_checks(model)
    assert [f for f in findings if f.severity == "error"] == []
    assert findings == []


def test_qbd001_critical_cqa_without_control(model):
    model.control_strategy = [c for c in model.control_strategy if "CQA-02" not in c.controls_cqas]
    assert rules_hit(model) == ["QBD001"]


def test_qbd002_high_risk_without_evidence(model):
    model.risk[0].evidence = []
    assert rules_hit(model) == ["QBD002"]


def test_qbd003_score_without_rationale(model):
    model.cqas[0].rationale = None
    assert rules_hit(model) == ["QBD003"]


def test_qbd004_rationale_without_source(model):
    model.qtpp[0].sources = []
    assert rules_hit(model) == ["QBD004"]


def test_qbd005_cpp_not_in_risk(model):
    model.process.unit_operations[0].parameters.append(
        Parameter(id="PP-01-04", name="Temperature", classification="CPP"))
    assert rules_hit(model) == ["QBD005"]


def test_qbd006_cqa_without_qtpp(model):
    model.cqas[3].linked_qtpp = []
    assert rules_hit(model) == ["QBD006"]


def test_qbd007_dangling_reference(model):
    model.risk[0].evidence = ["ST-99"]
    assert rules_hit(model) == ["QBD007"]


def test_qbd007_duplicate_id(model):
    dup = model.cqas[3].model_copy(deep=True)
    model.cqas.append(dup)
    assert "QBD007" in rules_hit(model)


def test_qbd008_override_without_reason(model):
    model.cqas[3].criticality = "critical"  # scheme derives non-critical (3 x 2 = 6)
    hit = rules_hit(model)
    assert "QBD008" in hit
    # Treated as critical with no control, QBD001 rightly fires too.
    assert set(hit) == {"QBD008", "QBD001"}


def test_qbd008_override_with_reason_is_accepted(model):
    model.cqas[3].criticality = "non-critical"
    model.cqas[3].criticality_override_reason = "matches derived label anyway"
    assert rules_hit(model) == []


def test_qbd009_study_without_responses(model):
    model.studies.append(Study(id="ST-03", type="literature", factors=["PP-01-01"]))
    assert rules_hit(model) == ["QBD009"]


def test_qbd010_data_class(model):
    model.product.data_class = "confidential"
    assert rules_hit(model) == ["QBD010"]


def test_qbd011_score_off_scale(model):
    model.cqas[0].scores = {"impact": 9, "uncertainty": 3}
    assert "QBD011" in rules_hit(model)


def test_unknown_scheme_reported(model):
    model.product.scoring_scheme = "does-not-exist"
    assert "QBD000" in rules_hit(model)


def test_loader_rejects_unknown_field(tmp_path):
    (tmp_path / "product.yaml").write_text(
        "id: x\nname: x\nmodality: m\nstage: early-development\n"
        "scoring_scheme: illustrative-impact-x-uncertainty\ndata_class: synthetic\ncolour: red\n",
        encoding="utf-8")
    with pytest.raises(LoadError) as exc:
        load_model(tmp_path)
    assert "colour" in str(exc.value)


def test_loader_names_file_and_item(tmp_path):
    (tmp_path / "product.yaml").write_text((EXAMPLE / "product.yaml").read_text(encoding="utf-8"),
                                           encoding="utf-8")
    (tmp_path / "cqas.yaml").write_text("- {id: CQA-01, attribute: a, category: tastiness}\n",
                                        encoding="utf-8")
    with pytest.raises(LoadError) as exc:
        load_model(tmp_path)
    assert "cqas.yaml item 1 (CQA-01)" in str(exc.value)
