from pathlib import Path

from openqbd.cli import main

EXAMPLE = str(Path(__file__).resolve().parents[1] / "examples" / "synthetic-conjugate")


def test_check_clean_example_exits_zero(capsys):
    assert main(["check", EXAMPLE]) == 0
    assert "0 error(s), 0 warning(s)" in capsys.readouterr().out


def test_trace_prints_mermaid(capsys):
    assert main(["trace", EXAMPLE]) == 0
    out = capsys.readouterr().out
    assert out.startswith("flowchart LR")
    assert "PP_01_02 -- high --> CQA_01" in out   # 8 x 5 x 3 = 120, derived by the scheme
    assert "MA_01_01 -- medium --> CQA_02" in out
    assert "CS_01 -.controls.-> CQA_01" in out


def test_missing_folder_exits_two(capsys, tmp_path):
    assert main(["check", str(tmp_path / "nope")]) == 2
