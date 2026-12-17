import os
from threading import Thread

import pytest

from src.core import studio
from src.core.workbench import Workbench, validate_request
from src.adapters.lookup import lookup


def test_snapshot_conflict(tmp_path):
    data = studio.project(tmp_path)
    data.update(mode="web", engine="patchright")
    validate_request(data)
    first = studio.save(tmp_path, data)
    with pytest.raises(ValueError):
        studio.save(tmp_path, data)
    first["catalog"]["elements"]["save"]["name"] = "Test"
    second = studio.save(tmp_path, first)
    assert second["history"][0]["keys"] == ["save"]
    old = studio.project(tmp_path, first["revision"])
    assert old["catalog"]["elements"]["save"]["name"] == "Lưu nháp"
    assert old["revision"] == second["revision"]


def test_reject_external_workbench_path(tmp_path):
    data = studio.project(tmp_path)
    data["config"]["elements_file"] = "../other.json"
    with pytest.raises(ValueError):
        validate_request(dict(data, mode="web",engine="playwright"))


def test_ai_guard(page, monkeypatch):
    page.set_content("""<div role="dialog"><button id="save" onclick="this.textContent='OK'">Save draft</button></div>""")
    spec = dict(key="save",role="button",name="Save",scope='[role="dialog"]',
                prompt="save",allow_ai=True,aliases=["Save draft"])
    monkeypatch.setattr("src.adapters.lookup.model_choice", lambda goal, labels: 0)
    events = []
    for mode, aliases in [("suggest", ["Save draft"]), ("auto", [])]:
        with pytest.raises(ValueError, match="review"):
            lookup(page,dict(spec, aliases=aliases),.1,mode,events=events)
    assert [e["score"] for e in events] == [100, 70]
    assert page.locator("button").inner_text() == "Save draft"
    target, source = lookup(page,spec,.1,"auto",events=events)
    target.click()
    assert page.locator("button").inner_text() == "OK"
    assert events[-1]["decision"] == "auto"
    monkeypatch.setattr("src.adapters.lookup.model_choice", lambda goal, labels: 77)
    with pytest.raises(ValueError,match="no suggestion"):
        lookup(page,spec,.1,"auto")


def test_studio_ui(tmp_path, page):
    errors = []
    page.on("pageerror",lambda e:errors.append(str(e)))
    with Workbench(("127.0.0.1",0), tmp_path) as server:
        thread = Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            page.goto(f"http://127.0.0.1:{server.server_port}")
            page.wait_for_selector(".step")
            if os.getenv("STUDIO_PREVIEW"):
                page.screenshot(path=os.environ["STUDIO_PREVIEW"])
            page.locator(".tools [data-arg=click]").drag_to(page.locator(".drop"))
            assert page.locator(".step").count() == 5
            page.locator(".step").last.drag_to(page.locator(".step").first)
            assert page.locator(".step").first.inner_text().find("Nhấn") >= 0
            page.click("[data-act=delete]")
            page.click("#save")
            page.wait_for_selector("text=Đã lưu phiên bản")
            page.click("#run")
            page.wait_for_selector(".passed",timeout=25000)
            page.click('[data-act=apply][data-arg=save]')
            page.click("#save")
            page.wait_for_selector("text=Đã lưu phiên bản")
            page.click("nav [data-arg='3']")
            assert page.locator("article").count() == 2
            page.on("dialog",lambda dialog:dialog.accept())
            page.locator("[data-act=restore]").last.click()
            page.click("nav [data-arg='1']")
            page.click("[data-act=element][data-arg=save]")
            assert page.input_value("#selectors") == "#old"
            page.click("#files")
            page.click("[data-act=fresh]")
            page.fill("#freshURL", "https://example.test")
            page.fill("#freshTitle", "Hello")
            page.click("[data-act=makeFresh]")
            assert page.locator(".step").count() == 2
            page.click("#validate")
            page.wait_for_selector("text=Cấu hình hợp lệ")
            page.click("#files")
            page.set_input_files("#filesInput", [str(studio.DEMO / name) for name in ("flow.json", "elements.json")])
            page.click("[data-act=import]")
            page.wait_for_selector(".step:nth-child(4)")
            assert not errors
        finally:
            server.shutdown()
            thread.join()


def test_genai_sdk_mock_transport(monkeypatch):
    pytest.importorskip("google.genai")
    import httpx
    from src.adapters.lookup import model_choice

    def fake_send(client, request, **kwargs):
        assert "Save draft" in request.content.decode()
        return httpx.Response(200, request=request, json={
            "candidates": [{"content": {"parts": [{"text": "0"}], "role": "model"},
                            "finishReason": "STOP"}]})

    monkeypatch.setattr(httpx._client, "get_environment_proxies", lambda: {})
    monkeypatch.setenv("GEMINI_API_KEY", "example-test-only")
    monkeypatch.setenv("GEMINI_MODEL", "mock-model")
    monkeypatch.setattr(httpx.Client, "send", fake_send)
    assert model_choice("Save draft", ["Lưu nháp"]) == 0
