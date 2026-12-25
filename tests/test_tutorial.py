"""docs/tutorial.md ends with examples/tutorial-subunit checking clean; keep it that way."""

from pathlib import Path

from openqbd.checks import run_checks
from openqbd.loader import load_model

TUTORIAL = Path(__file__).resolve().parents[1] / "examples" / "tutorial-subunit"


def test_tutorial_final_model_is_clean():
    model = load_model(TUTORIAL)
    assert run_checks(model, TUTORIAL) == []


def test_tutorial_step5_shows_the_two_uncontrolled_cqas():
    # Step 5 of the tutorial: model declared complete, control strategy not yet written.
    model = load_model(TUTORIAL)
    model.control_strategy = []
    got = sorted((f.rule, f.element) for f in run_checks(model, TUTORIAL))
    assert got == [("QBD001", "CQA-01"), ("QBD001", "CQA-02")]
