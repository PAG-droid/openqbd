"""The A-VAX worked example must load, use the verified scheme, and reproduce A-VAX's bands."""

from pathlib import Path

from openqbd.checks import Context, run_checks
from openqbd.loader import load_model
from openqbd.schemes import load_scheme

AVAX = Path(__file__).resolve().parents[1] / "examples" / "a-vax"


def test_a_vax_findings_at_final_stage():
    # Default stage is the last in the lifecycle, "final". VLP structure (CQA-08) and
    # adsorption (CQA-18) are reclassified less critical there, with reasons (Figure 3-2).
    model = load_model(AVAX)
    findings = run_checks(model, AVAX)
    got = sorted((f.rule, f.severity, f.element) for f in findings)
    assert got == [
        ("QBD001", "error", "CQA-09"),   # Ps/VLP/adjuvant ratio: only in Table 3-15, no reason given
        ("QBD001", "warn", "CQA-10"),    # VLP epitopes: characterization only (Table 3-14)
    ]


def test_a_vax_findings_at_late_stage_are_the_original_three():
    # At the late-stage milestone (Table 2-10 scores), no reclassification applies yet.
    model = load_model(AVAX)
    got = sorted((f.rule, f.severity, f.element) for f in run_checks(model, AVAX, stage="late-stage"))
    assert got == [
        ("QBD001", "error", "CQA-08"),   # VLP structure
        ("QBD001", "error", "CQA-09"),   # Ps/VLP/adjuvant ratio
        ("QBD001", "warn", "CQA-10"),    # VLP epitopes
    ]


def test_characterization_alone_is_a_warning_not_a_control():
    model = load_model(AVAX)
    cs09 = next(c for c in model.control_strategy if c.id == "CS-09")
    cs09.type = "release-specification"
    elements = {f.element for f in run_checks(model, AVAX) if f.rule == "QBD001"}
    assert "CQA-10" not in elements


def test_a_vax_fmea_ranks_follow_table_4_10():
    model = load_model(AVAX)
    ctx = Context(model, load_scheme("a-vax-2012"))
    ranks = {r.id: ctx.risk_label(r) for r in model.risk}
    assert ranks["RL-11"] == "CPP"            # inactivation criterion, 81
    assert ranks["RL-04"] == "CPP"            # RM 2, 27
    assert ranks["RL-14"] == "potential-CPP"  # incubation temperature, 9
    assert ranks["RL-12"] == "not-CPP"        # phenol: text overrides the table's 27, with reason
    assert sum(v == "not-CPP" for v in ranks.values()) == 11


def test_phenol_override_without_reason_is_caught():
    model = load_model(AVAX)
    phenol = next(r for r in model.risk if r.id == "RL-12")
    phenol.rank_override_reason = None
    assert "QBD008" in {f.rule for f in run_checks(model, AVAX)}


def test_cpp_risk_without_study_is_caught():
    model = load_model(AVAX)
    next(r for r in model.risk if r.id == "RL-11").evidence = []
    assert "QBD002" in {f.rule for f in run_checks(model, AVAX)}


def test_risk_link_needs_a_target():
    import pytest
    from pydantic import ValidationError
    from openqbd.model import RiskLink
    with pytest.raises(ValidationError):
        RiskLink(id="RL-x", factor="PP-01", method="fmea")


def test_a_vax_criticality_matches_published_bands():
    model = load_model(AVAX)
    scheme = load_scheme("a-vax-2012")
    assert scheme.status == "verified"
    ctx = Context(model, scheme)
    labels = {c.id: ctx.cqa_label(c) for c in model.cqas}
    assert labels["CQA-03"] == "borderline"            # peptidoglycan, 8 x 3 = 24
    assert sum(v == "critical" for v in labels.values()) == 18


def test_a_vax_matrix_reproduces_table_2_7():
    # Every cell of the Table 2-7 matrix (p. 37) and its colour.
    scheme = load_scheme("a-vax-2012")
    expected = {
        2: ["less-critical"] * 5,
        8: ["less-critical", "borderline", "borderline", "critical", "critical"],
        25: ["critical"] * 5,
    }
    for impact, row in expected.items():
        for uncertainty, label in zip([1, 2, 3, 4, 5], row):
            assert scheme.cqa.label({"impact": impact, "uncertainty": uncertainty}) == label


def test_a_vax_fmea_bands_match_table_4_10():
    scheme = load_scheme("a-vax-2012")
    label = lambda s, o, d: scheme.risk.label({"severity": s, "occurrence": o, "detection": d})
    assert label(9, 3, 3) == "CPP"            # 81, inactivation criterion (p. 103)
    assert label(9, 1, 3) == "CPP"            # 27, RM 2 addition
    assert label(9, 1, 1) == "potential-CPP"  # 9
    assert label(3, 1, 1) == "not-CPP"        # 3


def test_declared_part_with_content_is_flagged():
    model = load_model(AVAX)
    model.product.not_yet_modelled = ["control_strategy", "risk"]
    findings = run_checks(model)
    assert "QBD012" in {f.rule for f in findings}
    # QBD001 is skipped (info) rather than reported once control_strategy is declared missing
    assert ("QBD001", "info") in {(f.rule, f.severity) for f in findings}
