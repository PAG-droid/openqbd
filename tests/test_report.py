"""`openqbd report` (issue #3): a one-page Markdown report."""

from pathlib import Path

from openqbd.cli import main
from openqbd.report import _cell

ROOT = Path(__file__).resolve().parents[1]


def run(capsys, example):
    assert main(["report", str(ROOT / "examples" / example)]) == 0
    return capsys.readouterr().out


def test_a_vax_report_key_rows(capsys):
    out = run(capsys, "a-vax")
    assert out.startswith("# A-VAX")
    for heading in ("## Quality target product profile", "## Quality attributes",
                    "## Risk assessment", "## Control strategy by attribute", "## Checker findings"):
        assert heading in out
    # Criticality derived from the A-VAX scheme, as `trace` and `check` do.
    assert "| CQA-01 | Potency, serotypes 1-4 (correlation) | potency | impact 25, uncertainty 2 | critical |" in out
    # Risk ranks derived from the scheme; the FMEA's CPP row.
    assert "| RL-11 | PP-11 (Inactivation criterion (glycerol concentration)) | CQA-21 |" in out
    # Shown at the last lifecycle stage, as `check` evaluates it (issue #7).
    assert "Lifecycle stage shown: final (of " in out
    # The control-strategy gaps show as "none", matching the checker findings.
    assert "| CQA-09 | Ps/VLP/adjuvant ratio | critical | **none** |" in out
    assert "## Checker findings (1 error(s), 1 warning(s))" in out
    assert "| error | QBD001 | CQA-09 |" in out
    # CQA-08 is reclassified by Figure 3-2, so the tables must not flag it either.
    assert "| error | QBD001 | CQA-08 |" not in out
    assert "| CQA-08 | VLP structure | critical | **none** |" not in out
    assert "(reclassified at final)" in out


def test_report_stage_option_matches_check(capsys):
    folder = str(ROOT / "examples" / "a-vax")
    for stage in ("late-stage", "final"):
        assert main(["report", folder, "--stage", stage]) == 0
        report = capsys.readouterr().out
        main(["check", folder, "--stage", stage])
        summary = capsys.readouterr().out.strip().splitlines()[-1]
        assert f"## Checker findings ({summary})" in report
        assert f"Lifecycle stage shown: {stage} " in report


def test_report_rejects_unknown_stage(capsys):
    assert main(["report", str(ROOT / "examples" / "a-vax"), "--stage", "phase-9"]) == 2
    assert "not in the product's lifecycle" in capsys.readouterr().err


def test_clean_example_reports_no_findings(capsys):
    out = run(capsys, "synthetic-conjugate")
    assert "## Checker findings (0 error(s), 0 warning(s))" in out
    assert "No findings." in out
    assert "Controls on process inputs only:" in out      # CS-04 controls parameters only


def test_report_exits_0_even_with_findings(capsys):
    # A report is a view; `check` is the gate.
    run(capsys, "a-vax")


def test_cells_are_table_safe():
    assert _cell("a | b\n c") == "a \\| b c"
    assert _cell(None) == "-" and _cell([]) == "-"
    assert _cell(["X", "Y"]) == "X, Y"
