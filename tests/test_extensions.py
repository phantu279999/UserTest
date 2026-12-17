import json
import os
from threading import Thread
from xml.etree import ElementTree as ET

import pytest

from src.core import author, studio
from src.core.recorder import Recording
from src.core.metrics import dashboard, junit
from src.core.workbench import Workbench
from src.core.catalog import bind
from src.core.schema import compile_config


def test_generation_and_rejection(monkeypatch):
    payload = dict(
        text="Mở trang\nNhập Nội dung = Bài QA\nNhấn save\nKiểm tra result = Bài QA",
        targets=dict(body="Nội dung", save="Lưu nháp", result=""),
    )
    steps = author.generate(payload)["steps"]
    assert steps[1]["target"] == "body" and steps[-1]["result"]["type"] == "xpath_text"
    with pytest.raises(ValueError):
        author.generate(dict(payload, text="Nhấn chưa_có"))
    monkeypatch.setattr(
        author, "gemini", lambda *_: [dict(action="click", target="save")]
    )
    assert author.generate(dict(payload, gemini=True))["steps"][0]["target"] == "save"
    monkeypatch.setattr(author, "gemini", lambda *_: [dict(action="other")])
    with pytest.raises(ValueError):
        author.generate(dict(payload, gemini=True))


def test_projects_isolated(tmp_path):
    data = studio.project(tmp_path)
    key = studio.create(tmp_path, dict(data, name="QA"))["key"]
    assert studio.project(studio.workspace(tmp_path, key))["revision"]
    assert not studio.project(tmp_path)["revision"]
    with pytest.raises(ValueError):
        studio.workspace(tmp_path, "../bad")
    with pytest.raises(ValueError):
        studio.create(tmp_path, dict(data, name="QA"))


def test_metrics_and_xml(tmp_path):
    folder = tmp_path / "one"
    folder.mkdir()
    row = dict(
        case_test="C",
        name_step="Save",
        message="ValueError: ambiguous",
        status=False,
        state="FAILED",
        duration_seconds=1.5,
    )
    rows = [row, dict(row, state="SKIPPED")]
    studio.write(folder / "results.json", rows)
    junit(rows, folder / "junit.xml")
    assert ET.parse(folder / "junit.xml").getroot().attrib["failures"] == "1"
    data = dashboard(
        tmp_path, [dict(id="one", mode="web", state="failed", started=10)], "default"
    )
    assert data["errors"] == {"Trùng phần tử": 1}


@pytest.fixture
def server(tmp_path):
    with Workbench(("127.0.0.1", 0), tmp_path) as wb:
        thread = Thread(target=wb.serve_forever, daemon=True)
        thread.start()
        try:
            yield wb, f"http://127.0.0.1:{wb.server_port}"
        finally:
            wb.shutdown()
            thread.join()


def test_record_and_replay(page, server, tmp_path):
    wb, url = server
    html = """<input id="body"><input type="password"><button onclick="document.querySelector('output').innerText=document.querySelector('#body').value">Save</button><output></output>"""
    page.route(url + "/demo", lambda r: r.fulfill(content_type="text/html", body=html))
    rec = Recording(url + "/demo")
    rec.attach(page)
    page.locator("#body").press_sequentially("Demo")
    page.locator("input[type=password]").fill("excluded")
    page.locator("button").click()
    page.locator("output").click(modifiers=["Alt"])
    page.wait_for_timeout(150)
    assert [s["type"] for s in rec.steps] == [
        "get_domain",
        "clear_and_input",
        "click",
        "verify",
    ]
    assert "excluded" not in json.dumps(rec.steps)
    from src.adapters.playwright_web import PlaywrightWeb

    adapter = PlaywrightWeb.__new__(PlaywrightWeb)
    from playwright.sync_api import expect

    adapter.expect, adapter.page, adapter.timeout, adapter.ai = expect, page, 2, False
    adapter.events, adapter.notes = [], []
    plan = bind(
        dict(run=["case"], case={"action": rec.steps[1:]}), {"elements": rec.elements}
    )
    page.reload()
    for step in compile_config(plan)["case"]["action"]:
        adapter.process_action(step)
    assert page.locator("output").inner_text() == "Demo"


def test_project_ui(page, server, tmp_path):
    wb, url = server
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.click("[data-act=x-project]")
    page.fill("#projectName", "QA Demo")
    page.click("[data-act=x-create]")
    page.wait_for_url("**/?project=*")
    page.click("[data-act=x-write]")
    page.click("[data-act=x-generate]")
    page.click("[data-act=x-add]")
    page.wait_for_selector(".step:nth-child(4)")
    page.click("[data-act=x-config]")
    page.fill("#envName", "UAT")
    page.click("[data-act=x-env]")
    page.click("[data-act=x-config]")
    page.fill("#suiteName", "Smoke")
    page.click("[data-act=x-suite]")
    page.click("#save")
    page.wait_for_selector("text=Đã lưu phiên bản")
    page.click("#run")
    page.wait_for_selector(".passed", timeout=30000)
    page.click('nav [data-arg="4"]')
    page.wait_for_selector("#history td")
    assert "Smoke" in page.inner_text("#history") and "UAT" in page.inner_text(
        "#history"
    )
    job = next(iter(wb.jobs.values()))
    assert ET.parse(tmp_path / job["id"] / "junit.xml").getroot().attrib["tests"] == "1"
    assert not errors


def test_record_ui_and_run(page, server, monkeypatch):
    from playwright.sync_api import BrowserType

    launch = BrowserType.launch

    def headless(self, **kwargs):
        return launch(self, **dict(kwargs, headless=True))

    monkeypatch.setattr(BrowserType, "launch", headless)
    attach = Recording.attach

    def act(self, tab):
        attach(self, tab)
        tab.fill("textarea", "Thử ghi")
        tab.click("#save")
        tab.locator("#result").click(modifiers=["Alt"])
        tab.wait_for_timeout(100)

    monkeypatch.setattr(Recording, "attach", act)
    wb, url = server
    page.goto(url)
    page.click("[data-act=x-record]")
    page.click("[data-act=x-start]")
    page.wait_for_selector("text=Đang ghi · 4 bước", timeout=15000)
    page.click("[data-act=x-stop]")
    page.click("[data-act=x-add]")
    page.wait_for_selector("text=Ghi thao tác", state="attached")
    page.wait_for_selector(".list button:nth-child(2)")
    page.click("#run")
    page.wait_for_selector(".passed", timeout=20000)
    job = next(iter(wb.jobs.values()))
    rows = studio.read(wb.output / job["id"] / "results.json")
    assert len(rows) == 4 and all(r["status"] for r in rows)
