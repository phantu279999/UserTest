import json, io, sqlite3
from pathlib import Path
from threading import Thread
import pytest
from src.core.advanced import AdvancedRunner, validate_step
from src.core.data_sources import dataset, decode, fake
from src.core.workbench import Workbench
from src.core.recorder import Recording
from src.adapters.lookup import lookup
from usertest import TestRunner, UserTest, keyword


def run(tmp_path, *steps):
    r = AdvancedRunner({"run": ["case"], "case": {"action": steps}}, tmp_path, 0.3)
    results = r.app_run()
    return r.vars, results


def test_flow(tmp_path):
    v, r = run(
        tmp_path,
        dict(type="setup", steps=[dict(type="set_variable", var="ready", value=True)]),
        dict(
            type="while",
            condition=dict(type="truthy", left="${vars.ready}"),
            steps=[dict(type="set_variable", var="ready", value=False)],
        ),
        dict(
            type="for_each",
            items=["A", "B", "C"],
            var="it",
            steps=[
                dict(
                    type="if",
                    condition=dict(type="equals", left="${vars.it}", right="A"),
                    then=[dict(type="continue")],
                ),
                dict(type="set_variable", var="saved", value="${vars.it}"),
                dict(type="break"),
            ],
        ),
        dict(
            type="try_catch",
            steps=[
                dict(
                    type="retry",
                    limit=2,
                    steps=[
                        dict(
                            type="assert_value",
                            condition=dict(type="truthy", left=False),
                        )
                    ],
                )
            ],
            catch=[dict(type="set_variable", var="error_seen", value=True)],
        ),
        dict(
            type="teardown", steps=[dict(type="set_variable", var="done", value=True)]
        ),
    )
    assert v["saved"] == "B" and v["done"] and v["error_seen"] and not v["ready"]
    assert all(row["status"] for row in r)
    assert sum(row["state"] == "RECOVERED" for row in r) == 2


def test_bounded(tmp_path):
    v, r = run(
        tmp_path,
        dict(
            type="while",
            limit=1,
            condition=dict(type="truthy", left=True),
            steps=[dict(type="continue")],
        ),
        dict(
            type="teardown", steps=[dict(type="set_variable", var="done", value=True)]
        ),
    )
    assert not r[0]["status"] and v["done"]
    with pytest.raises(ValueError):
        validate_step(dict(type="break"))
    with pytest.raises(ValueError):
        validate_step(dict(type="retry", steps=[dict(type="click", locator="a")]))


def test_keyword(tmp_path):
    @keyword("qa_sum")
    def add(a, b):
        return a + b

    v, r = run(
        tmp_path,
        dict(type="keyword", keyword="qa_sum", args=dict(a=2, b=3), var="total"),
    )
    assert v["total"] == 5


def test_sources(tmp_path):
    from openpyxl import Workbook

    book = Workbook()
    book.active.append(["name", "n"])
    book.active.append(["QA", 2])
    f = io.BytesIO()
    book.save(f)
    assert decode("data.xlsx", f.getvalue()) == [{"name": "QA", "n": 2}]
    assert decode("data.json", b'[{"n":1}]')[0]["n"] == 1
    assert fake(3, {"x": "city"}) == fake(3, {"x": "city"})
    with sqlite3.connect(tmp_path / "local.db") as db:
        db.execute("create table products (name text)")
        db.execute("insert into products values ('Tea')")
    assert dataset(dict(sqlite="local.db", table="products"), tmp_path) == [
        {"name": "Tea"}
    ]


def test_inspect_frame_shadow_select(page):
    page.route(
        "http://localhost:7771/**",
        lambda r: r.fulfill(
            content_type="text/html",
            body=(
                '<iframe id="f" src="/sub"></iframe><div id="host"></div><script>host.attachShadow({mode:"open"}).innerHTML="<button id=shadow>OK</button>"</script><select id="list"><option>A</option><option>B</option></select>'
                if r.request.url.endswith("/")
                else '<button id="inside">OK</button>'
            ),
        ),
    )
    rec = Recording("http://localhost:7771/")
    rec.attach(page)
    page.locator("#shadow").click(modifiers=["Shift"])
    page.frame_locator("#f").locator("button").click()
    page.locator("select").press("End")
    page.wait_for_timeout(200)
    assert len(rec.elements) == 3 and len(rec.steps) == 3
    assert rec.steps[-1]["type"] == "select"
    spec = rec.elements[rec.steps[1]["target"]]
    assert spec["frames"]
    assert lookup(page, dict(spec, key="x"), 1)[0].inner_text() == "OK"
    assert (
        lookup(page, dict(next(iter(rec.elements.values())), key="x"), 1)[
            0
        ].inner_text()
        == "OK"
    )


def test_fingerprint(page):
    page.set_content('<button id="new">Save</button>')
    s = dict(
        key="save",
        selectors=["#old"],
        fingerprint=dict(tag="button", parent="body", label="Save"),
    )
    events = []
    with pytest.raises(ValueError):
        lookup(page, s, 0, events=events)
    assert events[0]["decision"] == "review"
    assert lookup(page, dict(s, trust_fingerprint=True), 0)[1] == "fingerprint"
    page.set_content('<button id="a">Save</button><button id="b">Save</button>')
    with pytest.raises(ValueError):
        lookup(page, dict(s, trust_fingerprint=True), 0)


def test_sdk_demo(tmp_path):
    import os

    if not os.getenv("USERTEST_CHROMIUM"):
        pytest.skip("local Chromium required")
    assert (
        TestRunner("examples/advanced", output=tmp_path).run_suite(
            "Smoke", evidence=True
        )
        == 0
    )
    assert (tmp_path / "trace.zip").stat().st_size
    with UserTest("examples/draft", output=tmp_path) as t:
        t.open(
            json.loads(Path("examples/draft/flow.json").read_text())["environments"][
                "default"
            ]["url"]
        )
        t.fill("body", "QA")
        t.click("save")
        t.expect("result").to_have_text("QA")


def test_debug_ui(page, tmp_path):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    with Workbench(("127.0.0.1", 0), tmp_path) as server:
        th = Thread(target=server.serve_forever, daemon=True)
        th.start()
        try:
            page.goto(f"http://127.0.0.1:{server.server_port}")
            page.click("[data-act=v-tools]")
            page.click("[data-act=v-data]")
            page.click("[data-act=v-fake]")
            page.wait_for_selector("[data-act=v-attach]")
            page.click("dialog [data-act=close]")
            page.click("[data-act=v-tools]")
            page.check("#debugMode")
            page.check("#evidenceMode")
            page.click("dialog [data-act=close]")
            page.click("#run")
            page.click("[data-act=v-step]", timeout=20000)
            page.wait_for_selector('[data-act=v-resume][data-arg="2"]', timeout=15000)
            page.click("[data-act=v-resume]")
            page.wait_for_selector(".passed", timeout=25000)
            page.wait_for_selector('a[href$="trace.zip"]')
            assert not errors
        finally:
            server.shutdown()
            th.join()


def test_advanced_actions(page, tmp_path):
    from src.adapters.playwright_web import PlaywrightWeb
    from playwright.sync_api import expect

    w = PlaywrightWeb.__new__(PlaywrightWeb)
    w.page = page
    w.context = page.context
    w.expect = expect
    w.timeout = 1
    w.fixture_dir = tmp_path / "fixtures"
    w.fixture_dir.mkdir()
    w.output_dir = tmp_path
    (w.fixture_dir / "input.txt").write_text("QA")
    page.set_content(
        """<select><option>A</option><option>B</option></select><input type=file>
      <canvas onclick="this.id='ok'"></canvas><button onclick="alert('OK')">OK</button>
      <a download="qa.txt" href="data:text/plain,qa">Get</a>"""
    )

    def action(k, css, value):
        w.process_action(dict(type=k, locator=css, locator_type="css", value=value))

    action("select", "select", "B")
    assert page.locator("select").input_value() == "B"
    action("upload", "input", "input.txt")
    assert page.locator("input").evaluate("e=>e.files[0].name") == "input.txt"
    action("canvas", "canvas", {"x": 5, "y": 10})
    assert page.locator("#ok").count() == 1
    action("dialog", "", "dismiss")
    action("click", "button", "")
    action("download", "a", "qa.txt")
    assert (tmp_path / "downloads/qa.txt").read_text() == "qa"
    other = page.context.new_page()
    action("tab", "", 1)
    assert w.page == other
    other.close()


def test_advanced_failure(tmp_path):
    import os

    if not os.getenv("USERTEST_CHROMIUM"):
        pytest.skip("requires local Chromium")
    base = Path("examples/draft")
    doc = json.loads((base / "flow.json").read_text())
    doc["cases"][0]["steps"][-1]["result"]["value"] = "wrong"
    doc["datasets"]["drafts"] = doc["datasets"]["drafts"][:1]
    (tmp_path / "flow.json").write_text(json.dumps(doc))
    (tmp_path / "elements.json").write_bytes((base / "elements.json").read_bytes())
    from main import main

    assert (
        main(
            [
                "--config",
                str(tmp_path / "flow.json"),
                "--engine",
                "playwright",
                "--output-dir",
                str(tmp_path),
                "--timeout",
                "0.6",
                "--evidence",
            ]
        )
        == 1
    )
    assert list(tmp_path.glob("failure-*.png")) and list(tmp_path.glob("dom-*.json"))
    assert json.loads((tmp_path / "results.json").read_text())[-1]["hint"]


def test_api_dataset_and_ollama_mock(monkeypatch):
    from src.adapters import intelligence as ai
    from src.adapters.http import HttpAdapter

    monkeypatch.setattr(
        HttpAdapter,
        "send",
        lambda *a: dict(status=200, body={"products": [{"sku": "demo"}]}),
    )
    assert dataset({"api": "https://example.test", "path": "products"}) == [
        {"sku": "demo"}
    ]
    monkeypatch.setenv("USERTEST_AI_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "local")
    calls = []

    def fake_post(req, timeout):
        calls.append(req)
        return io.BytesIO(b'{"response":"0"}')

    monkeypatch.setattr(ai, "urlopen", fake_post)
    assert ai.ask("demo") == ai.ask("demo") == "0"
    assert len(calls) == 1


def test_vision_review_only(page, monkeypatch):
    from src.adapters import intelligence

    page.set_content('<div role="dialog"><button id="save">Save</button></div>')

    def vision(prompt, picture):
        assert picture.startswith(b"\x89PNG")
        return "0"

    monkeypatch.setenv("USERTEST_VISION", "1")
    monkeypatch.setattr(intelligence, "ask", vision)
    spec = dict(
        key="save",
        name="Old",
        role="button",
        aliases=["Save"],
        scope="[role=dialog]",
        vision=True,
        allow_ai=True,
        prompt="save",
    )
    events = []
    with pytest.raises(ValueError, match="review"):
        lookup(page, spec, 0, "auto", events=events)
    assert events[-1]["decision"] == "review"


def test_group_and_loop_ui(page, tmp_path):
    with Workbench(("127.0.0.1", 0), tmp_path) as server:
        th = Thread(target=server.serve_forever, daemon=True)
        th.start()
        try:
            page.goto(f"http://127.0.0.1:{server.server_port}")
            page.locator(".step").nth(1).click()
            page.click("[data-act=v-tools]")
            page.select_option("#endStep", "3")
            page.select_option("#blockKind", "for_each")
            page.click("[data-act=v-wrap]")
            assert page.locator(".step").count() == 2
            page.click("#run")
            page.wait_for_selector(".passed", timeout=25000)
            job = next(iter(server.jobs.values()))
            assert (
                len(json.loads((tmp_path / job["id"] / "results.json").read_text()))
                == 14
            )
        finally:
            server.shutdown()
            th.join()
