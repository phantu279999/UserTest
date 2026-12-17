"""A short-lived, isolated, visible Chromium window for local test authoring."""

import json
import os
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4


def origin(url):
    u = urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password:
        raise ValueError("Cần URL HTTP(S) của trang thử nghiệm")
    return u.scheme + "://" + u.netloc.lower()


class Recording:
    def __init__(self, url):
        self.url = url
        self.origin = origin(url)
        self.steps = [
            dict(id="open", name="Mở trang", type="get_domain", value="${env.url}")
        ]
        self.elements = {}
        self.keys = {}
        self.tab = 0
        self.title = ""
        self.state = "starting"
        self.error = ""
        self.stop = threading.Event()
        self.done = threading.Event()
        self.identity = uuid4().hex

    def receive(self, source, event):
        frame = source["frame"]
        if len(self.steps) >= 300 or origin(frame.url) != self.origin:
            return
        kind = event.get("type")
        css = event.get("css")
        frames = event.get("frames", [])
        if not isinstance(css, str) or not css or len(css) > 600 or "${" in css:
            return
        if not isinstance(frames, list) or any(
            not isinstance(x, str) or not x for x in frames
        ):
            return
        allowed = {
            "click",
            "move",
            "inspect",
            "enter",
            "verify",
            "press",
            "clear_and_input",
            "canvas",
            "drag",
            "select",
            "upload",
            "download",
        }
        if kind not in allowed:
            return
        value = event.get("value")
        if len(json.dumps(event)) > 16000 or "${" in json.dumps(event):
            return
        page = source.get("page")
        if page and page in page.context.pages:
            tab = page.context.pages.index(page)
            if tab != self.tab:
                self.steps.append(
                    dict(
                        type="tab",
                        id="s_" + uuid4().hex[:8],
                        value=tab,
                        name=f"Tab {tab+1}",
                    )
                )
                self.tab = tab

        def register(sel, meta):
            target = self.keys.setdefault(
                (tuple(frames), sel), "rec_" + uuid4().hex[:8]
            )
            self.elements.setdefault(
                target,
                dict(
                    selectors=list(dict.fromkeys([sel] + meta.get("alternatives", []))),
                    frames=frames,
                    fingerprint=meta.get("fingerprint", {}),
                ),
            )
            return target

        target = register(css, event)
        if kind == "inspect":
            return
        step = dict(id="s_" + uuid4().hex[:8], type=kind, name=kind + " " + css[:65])
        if kind == "verify":
            step["result"] = dict(type="display", target=target)
        elif kind == "drag":
            step.update(target=register(value, {}), target_2=target)
        else:
            step["target"] = target
        if kind in ("clear_and_input", "select", "press", "upload", "canvas"):
            step["value"] = value
        last = self.steps[-1]
        if (
            kind == "clear_and_input"
            and last["type"] == kind
            and last.get("target") == target
        ):
            self.steps.pop()
        self.steps.append(step)

    def attach(self, page):
        page.context.expose_binding("__utCapture", self.receive)
        script = Path(__file__).with_name("record.js").read_text(encoding="utf-8")
        page.context.add_init_script(
            "(" + script.strip().rstrip(";") + ")(" + json.dumps(self.origin) + ");"
        )

        def dialog(d):
            self.steps.insert(
                max(1, len(self.steps) - 1),
                dict(
                    id="s_" + uuid4().hex[:8],
                    name="Đóng hộp thoại",
                    type="dialog",
                    value="dismiss",
                ),
            )
            d.dismiss()

        page.context.on("dialog", dialog)
        page.goto(self.url, wait_until="domcontentloaded", timeout=30000)

    def run(self):
        try:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    headless=False, executable_path=os.getenv("USERTEST_CHROMIUM")
                )
                page = browser.new_context().new_page()
                self.attach(page)
                self.state = "recording"
                end = time.monotonic() + 900
                while (
                    not self.stop.is_set()
                    and not page.is_closed()
                    and time.monotonic() < end
                    and len(self.steps) < 300
                ):
                    page.wait_for_timeout(120)
                if (
                    not page.is_closed()
                    and self.tab == 0
                    and origin(page.url) == self.origin
                ):
                    title = page.title()
                    if len(title) <= 100 and "${" not in title:
                        self.title = title
                browser.close()
        except Exception as exc:
            if not self.stop.is_set() and self.state == "starting":
                self.error = (
                    "Không mở được cửa sổ Chromium. Kiểm tra URL, cài đặt Playwright và màn hình desktop. "
                    + type(exc).__name__
                )
        finally:
            self.state = "finished"
            self.done.set()

    def status(self):
        data = dict(
            id=self.identity, state=self.state, count=len(self.steps), error=self.error
        )
        if self.done.is_set():
            data.update(
                steps=self.steps, elements=self.elements, url=self.url, title=self.title
            )
        return data
