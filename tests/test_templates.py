"""Platform templates: every entry must be a valid attribute with a rationale and a source."""

from pathlib import Path

import pytest
import yaml

from openqbd.model import CQA

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
FILES = sorted(TEMPLATES.glob("*/cqas.yaml"))


def entries():
    for path in FILES:
        for item in yaml.safe_load(path.read_text(encoding="utf-8")) or []:
            yield pytest.param(path, item, id=f"{path.parent.name}:{item.get('id')}")


def test_templates_exist():
    assert FILES, "no templates/*/cqas.yaml found"


@pytest.mark.parametrize("path,item", list(entries()))
def test_template_entry_is_sourced(path, item):
    cqa = CQA.model_validate(item)
    assert cqa.rationale, f"{cqa.id}: rationale is required in templates"
    assert cqa.sources, f"{cqa.id}: at least one source is required"
    assert all(s.locator for s in cqa.sources), f"{cqa.id}: every source needs a locator"
    assert not cqa.scores and not cqa.criticality, f"{cqa.id}: templates carry no scores or criticality"
    assert not cqa.linked_qtpp, f"{cqa.id}: QTPP links belong in a product model, not a template"


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.parent.name)
def test_template_ids_are_unique(path):
    ids = [item["id"] for item in yaml.safe_load(path.read_text(encoding="utf-8"))]
    assert len(ids) == len(set(ids))
