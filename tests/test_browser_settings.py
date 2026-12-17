from pathlib import Path
from unittest.mock import Mock
from threading import Thread
import json, os
import pytest
from src.core import browser_settings as prefs
from src.core.workbench import Workbench
from src.adapters.playwright_web import PlaywrightWeb


def test_options_and_isolation(tmp_path, monkeypatch):
    monkeypatch.setenv("DISPLAY", ":10")
    assert not prefs.defaults()["headless"]
    a = tmp_path / "a"
    b = tmp_path / "b"
    chosen = prefs.save(
        a,
        dict(headless=False, slow_mo=450, maximize=True, keep_failure=True),
        "playwright",
    )
    assert prefs.load(a) == chosen and prefs.load(b)["slow_mo"] == 0
    launch, ctx = prefs.launch_options(chosen, tmp_path)
    assert launch["args"] == ["--start-maximized"] and ctx == dict(no_viewport=True)
    for invalid in (
        dict(browser="invalid"),
        dict(slow_mo=-2),
        dict(width=0),
        dict(timeout=0),
        dict(keep_finished=True),
        dict(headless="false"),
    ):
        with pytest.raises(ValueError):
            prefs.normalize(invalid)
    with pytest.raises(ValueError):
        prefs.normalize(dict(browser="webkit"), "patchright")


@pytest.mark.parametrize("name", ["chromium", "firefox", "webkit"])
def test_visible_launch(name, monkeypatch, tmp_path):
    import playwright.sync_api as pw

    runtime = Mock()
    monkeypatch.setattr(pw, "sync_playwright", lambda: Mock(start=lambda: runtime))
    w = PlaywrightWeb(
        12,
        settings=dict(
            headless=False,
            slow_mo=500,
            browser=name,
            width=1920,
            height=1080,
            keep_failure=True,
            video=True,
        ),
        output=tmp_path,
    )
    opts = getattr(runtime, name).launch.call_args.kwargs
    assert opts["headless"] is False and opts["slow_mo"] == 500
    assert ("executable_path" in opts) == (name == "chromium")
    context = w.browser.new_context.call_args.kwargs
    assert context["viewport"] == {"width": 1920, "height": 1080} and context[
        "record_video_dir"
    ] == str(tmp_path)
    w.context.set_default_timeout.assert_called_with(12000)
    w.output_dir = tmp_path
    w.context.pages = [w.page]

    def release(ms):
        assert json.loads((tmp_path / "holding.json").read_text())["failed"]
        (tmp_path / "release").touch()

    w.page.wait_for_timeout.side_effect = release
    w.hold(False)
    w.page.wait_for_timeout.assert_not_called()
    w.hold(True)
    w.page.wait_for_timeout.assert_called_once()
    assert not (tmp_path / "holding.json").exists()
    w.quit_driver()


def test_studio_options(page, tmp_path):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    with Workbench(("127.0.0.1", 0), tmp_path) as wb:
        th = Thread(target=wb.serve_forever, daemon=True)
        th.start()
        try:
            page.goto(f"http://127.0.0.1:{wb.server_port}")
            page.click("[data-act=x-config]")
            page.click("#watchPreset")
            assert (
                not page.is_checked("#headless")
                and page.input_value("#slow_mo") == "500"
            )
            page.check("#maximize")
            assert page.is_disabled("#width")
            page.select_option("#browser", "firefox")
            assert page.is_disabled("#maximize") and not page.is_checked("#maximize")
            page.select_option("#browser", "chromium")
            page.check("#keep_failure")
            if os.getenv("PREVIEW16"):
                page.screenshot(path=os.environ["PREVIEW16"])
            page.click("#browserForm [type=submit]")
            page.wait_for_selector("#modal", state="hidden")
            page.reload()
            page.click("[data-act=x-config]")
            assert page.is_checked("#keep_failure") and not page.is_checked("#headless")
            page.check("#headless")
            assert not page.is_checked("#keep_failure") and page.is_disabled(
                "#keep_finished"
            )
            page.fill("#slow_mo", "15")
            page.fill("#timeout", "8")
            page.fill("#width", "1100")
            if os.getenv("UT_VIDEO_TEST"):
                page.check("#video")
            page.click("#browserForm [type=submit]")
            page.click("#run")
            page.wait_for_selector(".passed", timeout=25000)
            job = next(iter(wb.jobs.values()))
            folder = tmp_path / job["id"]
            snapshot = json.loads((folder / "run.json").read_text())["browser_settings"]
            assert (
                snapshot == prefs.load(tmp_path)
                and snapshot["width"] == 1100
                and snapshot["timeout"] == 8
            )
            if os.getenv("UT_VIDEO_TEST"):
                video = page.locator('a[href$=".webm"]').first.get_attribute("href")
                response = page.request.get(
                    f"http://127.0.0.1:{wb.server_port}" + video
                )
                assert response.status == 200 and len(response.body()) > 500
            assert not errors
        finally:
            wb.shutdown()
            th.join()


def test_screenshot_without_trace(tmp_path):
    if not os.getenv("USERTEST_CHROMIUM"):
        pytest.skip("Chromium required")
    from main import main
    import shutil

    source = Path("examples/draft")
    config = json.loads((source / "flow.json").read_text())
    config["cases"][0]["steps"][-1]["result"]["value"] = "deliberate failure"
    config["datasets"]["drafts"] = config["datasets"]["drafts"][:1]
    shutil.copyfile(source / "elements.json", tmp_path / "elements.json")
    (tmp_path / "flow.json").write_text(json.dumps(config))
    (tmp_path / "settings.json").write_text(
        json.dumps({"headless": True, "timeout": 1, "screenshot": True})
    )
    code = main(
        [
            "--config",
            str(tmp_path / "flow.json"),
            "--engine",
            "playwright",
            "--browser-settings",
            str(tmp_path / "settings.json"),
            "--output-dir",
            str(tmp_path),
        ]
    )
    assert code == 1
    assert list(tmp_path.glob("failure-*.png"))
    assert not (tmp_path / "trace.zip").exists() and not list(tmp_path.glob("*.webm"))


def test_studio_release(page, tmp_path):
    with Workbench(("127.0.0.1", 0), tmp_path) as wb:
        folder = tmp_path / "demo"
        folder.mkdir()
        (folder / "holding.json").write_text('{"failed":false}')
        wb.jobs["demo"] = dict(
            id="demo", project="default", started=100, mode="web", state="running"
        )
        th = Thread(target=wb.serve_forever, daemon=True)
        th.start()
        try:
            page.goto(f"http://127.0.0.1:{wb.server_port}")
            page.click('nav [data-arg="2"]')
            with page.expect_response("**/api/release") as response:
                page.click("[data-act=x-release]")
            assert response.value.ok and (folder / "release").exists()
        finally:
            wb.shutdown()
            th.join()
