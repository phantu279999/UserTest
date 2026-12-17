import json
import shutil
from pathlib import Path
from unittest.mock import Mock

import pytest

from main import main
from src.adapters.lookup import lookup
from src.core.catalog import load_suite
from src.core.schema import compile_config

DEMO = Path(__file__).resolve().parents[1] / "examples/draft"


def test_compile_external():
    suite = load_suite(DEMO / "flow.json")
    data = compile_config(suite)
    steps = data["DRAFT[1]"]["action"]
    assert steps[2]["_element"]["key"] == "save"
    assert steps[3]["result"]["_element"]["key"] == "result"
    assert len(data["run"]) == 2
    with pytest.raises(ValueError, match="requires"):
        load_suite(DEMO / "flow.json", "selenium")


def test_ambiguous():
    page = Mock()
    page.locator.return_value.count.return_value = 2
    with pytest.raises(ValueError, match="ambiguous"):
        lookup(page, {"key":"save", "selectors":["button", "#next"]}, .01)
    page.locator.return_value.click.assert_not_called()


def test_suggestion_cannot_click(monkeypatch):
    page = Mock()
    page.locator.return_value.count.return_value = 0
    suggest = Mock(return_value="review button")
    monkeypatch.setattr("src.adapters.lookup.suggest", suggest)
    spec = dict(key="save", selectors=["#old"], allow_ai=True, prompt="Save")
    with pytest.raises(ValueError, match="no unique"):
        lookup(page, spec, 0)
    suggest.assert_not_called()
    with pytest.raises(ValueError, match="review button"):
        lookup(page, spec, 0, ai=True)
    page.locator.return_value.click.assert_not_called()


@pytest.mark.parametrize("engine", ["playwright", "patchright"])
def test_browser(tmp_path, engine):
    import os
    if not os.getenv("USERTEST_CHROMIUM"):
        pytest.skip("set USERTEST_CHROMIUM for local browser integration")
    pytest.importorskip(engine)
    shutil.copytree(DEMO, tmp_path / "case")
    source = tmp_path / "case/elements.json"
    before = source.read_bytes()
    args = ["--config", str(tmp_path / "case/flow.json"), "--engine", engine,
            "--output-dir", str(tmp_path), "--timeout", "3"]
    assert main(args) == 0
    assert source.read_bytes() == before
    rows = json.loads((tmp_path / "results.json").read_text())
    assert len(rows) == 8
    assert "save: role" in rows[2]["message"]
    assert "selector 2" in rows[3]["message"]
    assert main(args + ["--update-elements"]) == 0
    assert json.loads(source.read_text())["elements"]["save"]["selectors"] == [
        '[data-testid="save"]', "#old"]
    assert main(args) == 0
    assert json.loads((tmp_path / "suggestions.json").read_text()) == {}


def test_checklist(tmp_path):
    import csv
    from src.core.checklist import export, cell
    output = tmp_path / "steps.csv"
    export(DEMO / "flow.json", output)
    with output.open(encoding="utf-8-sig") as handle:
        rows = list(csv.reader(handle))
    assert len(rows) == 9
    assert rows[3][4] == "save"
    assert "QA 02" in rows[-1][6]
    assert cell("=1+2").startswith("'")
