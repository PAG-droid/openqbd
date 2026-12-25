"""Site and tech-transfer variants (issue #13): applying changes, rule QBD014, the comparability view."""

from pathlib import Path

import pytest
import yaml

from openqbd.cli import main
from openqbd.loader import LoadError
from openqbd.variants import compare, load_variant, review_changes

ROOT = Path(__file__).resolve().parents[1]
BASE = (ROOT / "examples" / "synthetic-conjugate").as_posix()
SRC = [{"type": "synthetic", "ref": "test"}]


def write_variant(tmp_path, changes, **extra):
    data = {"id": "VAR-T", "name": "Test transfer", "base": BASE, "site": "Test site",
            "data_class": "synthetic", "changes": changes, **extra}
    (tmp_path / "variant.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    return tmp_path


def change(**kw):
    return {"id": "CH-01", "category": "other", "reason": "test", "sources": SRC, **kw}


def review(lv):
    return sorted((f.rule, f.severity, f.element) for f in review_changes(lv))


def test_no_changes_means_identical_findings(tmp_path):
    lv = load_variant(write_variant(tmp_path, []))
    cmp = compare(lv)
    assert cmp.new == [] and cmp.resolved == [] and not cmp.failed


def test_modify_replaces_fields_and_keeps_the_base_untouched(tmp_path):
    lv = load_variant(write_variant(tmp_path, [
        change(category="operating-range", target="PP-01-03", set={"normal_operating_range": "2-4 h"})]))
    by_id = {p.id: p for p in lv.model.parameters()}
    assert by_id["PP-01-03"].normal_operating_range == "2-4 h"
    assert {p.id: p for p in lv.base.parameters()}["PP-01-03"].normal_operating_range is None
    assert lv.model.origin["PP-01-03"] == "variant.yaml"
    assert lv.edits[0].before == {"normal_operating_range": None}


def test_removing_the_only_control_of_a_critical_cqa_breaks_the_control_strategy(tmp_path):
    lv = load_variant(write_variant(tmp_path, [change(action="remove", target="CS-02")]))
    cmp = compare(lv)
    assert [(f.rule, f.severity, f.element) for f in cmp.new] == [("QBD001", "error", "CQA-02")]
    assert cmp.failed
    assert review(lv) == [("QBD014", "warn", "CH-01")]       # sensitive, no evidence


def test_adding_a_control_can_resolve_a_finding(tmp_path):
    base_gap = change(id="CH-01", action="remove", target="CS-03")
    fix = change(id="CH-02", action="add", section="control_strategy",
                 element={"id": "CS-T1", "type": "in-process-control", "controls_cqas": ["CQA-03"],
                          "description": "Size by SEC in process."})
    cmp = compare(load_variant(write_variant(tmp_path, [base_gap, fix])))
    assert cmp.new == [] and not cmp.failed


def test_add_to_a_unit_operation(tmp_path):
    lv = load_variant(write_variant(tmp_path, [
        change(action="add", section="parameters", unit_operation="UO-02",
               element={"id": "PP-02-09", "name": "Transmembrane pressure", "classification": "KPP"})]))
    assert "PP-02-09" in {p.id for p in lv.model.parameters()}


def test_change_to_a_cpp_needs_evidence_and_evidence_must_exist(tmp_path):
    no_ev = change(id="CH-01", target="PP-01-01", set={"normal_operating_range": "6.5-7.5"})
    bad_ev = change(id="CH-02", target="PP-01-02", set={"normal_operating_range": "1:1"},
                    evidence=["ST-99"])
    good = change(id="CH-03", target="PP-02-01", set={"normal_operating_range": "10 DV"},
                  evidence=["ST-01"])
    assert review(load_variant(write_variant(tmp_path, [no_ev, bad_ev, good]))) == [
        ("QBD014", "error", "CH-02"), ("QBD014", "warn", "CH-01")]


def test_change_needs_reason_and_source(tmp_path):
    ch = {"id": "CH-01", "category": "scale", "target": "PP-01-03", "set": {"note": "x"}}
    assert review(load_variant(write_variant(tmp_path, [ch]))) == [
        ("QBD014", "error", "CH-01"), ("QBD014", "warn", "CH-01")]


@pytest.mark.parametrize("bad, expected", [
    (change(target="PP-77", set={"note": "x"}), "not in the base model"),
    (change(target="PP-01-01"), "needs `set`"),
    (change(action="add", section="studies", element={"id": "ST-01", "type": "doe"}), "already exists"),
    (change(action="add", section="parameters", unit_operation="UO-9",
            element={"id": "PP-X", "name": "x"}), "unknown unit operation"),
    (change(target="PP-01-01", set={"colour": "red"}), "changed model is invalid"),
    (change(target="PP-01-01", set={"id": "PP-X"}), "cannot rename"),
])
def test_bad_changes_are_load_errors(tmp_path, bad, expected):
    with pytest.raises(LoadError) as exc:
        load_variant(write_variant(tmp_path, [bad]))
    assert expected in str(exc.value)


def test_duplicate_change_ids_are_load_errors(tmp_path):
    with pytest.raises(LoadError, match="used 2 times"):
        load_variant(write_variant(tmp_path, [change(target="PP-01-03", set={"note": "a"}),
                                              change(target="PP-01-03", set={"note": "b"})]))


def test_variant_data_class_is_checked(tmp_path):
    lv = load_variant(write_variant(tmp_path, [], data_class="confidential"))
    assert ("QBD010", "error") in {(f.rule, f.severity) for f in compare(lv).new}


def test_a_vax_transfer_example():
    lv = load_variant(ROOT / "examples" / "a-vax-transfer")
    cmp = compare(lv)
    assert [(f.rule, f.element) for f in cmp.new] == [("QBD001", "CQA-14")]
    assert review(lv) == [("QBD014", "warn", "CH-05"), ("QBD014", "warn", "CH-06")]
    assert cmp.resolved == []


def test_cli_compare_and_check_on_a_variant(capsys):
    folder = str(ROOT / "examples" / "a-vax-transfer")
    assert main(["compare", folder]) == 1
    out = capsys.readouterr().out
    assert "Control strategy does not hold at the receiving site: 1 new error(s)." in out
    assert main(["check", folder]) == 1
    out = capsys.readouterr().out
    assert "Variant: VAR-01" in out and "QBD014" in out and "CQA-14" in out


def test_cli_compare_needs_a_variant_folder(capsys):
    assert main(["compare", BASE]) == 2
