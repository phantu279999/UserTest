"""Playwright web adapter; explicit capability checks before launching."""


class PlaywrightWeb:
    ACTIONS = {
        "get_domain",
        "open_new_tab",
        "click",
        "input",
        "clear_and_input",
        "input_enter",
        "enter",
        "clear",
        "move",
        "verify",
    }

    @classmethod
    def validate(cls, data):
        for name in data["run"]:
            from src.core.advanced import walk, CONTROL, EXTRA

            for step in walk(data[name]["action"]):
                if step["type"] in CONTROL | EXTRA:
                    continue
                if step["type"] == "api_request":
                    continue
                if step["type"] not in cls.ACTIONS:
                    raise ValueError(
                        f'Playwright does not support action: {step["type"]}'
                    )
                checks = step.get("result", [])
                for check in checks if isinstance(checks, list) else [checks]:
                    if check["type"] not in {
                        "title",
                        "url",
                        "xpath",
                        "display",
                        "xpath_text",
                    }:
                        raise ValueError(
                            f'Playwright does not support assertion: {check["type"]}'
                        )
                for key in ("locator_type", "locator_type_2"):
                    if key in step and step[key] not in {
                        "id",
                        "xpath",
                        "css selector",
                        "css_selector",
                        "css",
                        "name",
                    }:
                        raise ValueError(f"Unsupported Playwright locator: {step[key]}")

    def __init__(
        self, timeout, engine="playwright", ai=False, settings=None, output="log"
    ):
        from src.core.browser_settings import normalize, launch_options

        self.settings = normalize(settings or {}, engine)
        launch, context = launch_options(self.settings, output)

        if engine == "patchright":
            from patchright.sync_api import sync_playwright, expect
        else:
            from playwright.sync_api import sync_playwright, expect
        self.expect, self.timeout, self.ai = expect, timeout, ai
        self.discovered = {}
        self.conflicts = set()
        self.events = []
        self.runtime = sync_playwright().start()
        try:
            browser_type = getattr(self.runtime, self.settings["browser"])
            self.browser = browser_type.launch(**launch)
            self.context = self.browser.new_context(**context)
            self.context.set_default_timeout(timeout * 1000)
            expect.set_options(timeout=timeout * 1000)
            self.page = self.context.new_page()
            self.page.set_default_timeout(timeout * 1000)
        except Exception:
            self.runtime.stop()
            raise

    def locator(self, selector, kind="xpath"):
        import json

        if kind == "xpath":
            return self.page.locator("xpath=" + selector)
        if kind in {"id", "name"}:
            return self.page.locator(f"[{kind}={json.dumps(selector)}]")
        return self.page.locator(selector)

    def resolve(self, step, attached=False):
        from src.adapters.lookup import lookup, stable_selector

        spec = step.get("_element")
        if not spec:
            return self.locator(
                step.get("locator") or step["xpath"], step.get("locator_type", "xpath")
            )
        target, source = lookup(
            self.page,
            spec,
            self.timeout,
            self.ai if step["type"] == "click" else False,
            attached,
            self.events,
        )
        key = spec["key"]
        self.notes.append(f"{key}: {source}")
        if (
            spec.get("role")
            and not spec.get("frames")
            and "approved alias" not in source
        ):
            selector = stable_selector(self.page, target)
            if selector:
                if self.discovered.setdefault(key, selector) != selector:
                    self.conflicts.add(key)
        return target

    def process_action(self, step):
        expect = self.expect
        self.notes = []
        kind = step["type"]
        if kind in {"get_domain", "open_new_tab"}:
            if kind == "open_new_tab":
                self.page = self.context.new_page()
            self.page.goto(step["value"])
        elif kind == "tab":
            import time

            end = time.monotonic() + self.timeout
            idx = int(step["value"])
            while len(self.context.pages) <= idx and time.monotonic() < end:
                self.page.wait_for_timeout(80)
            self.page = self.context.pages[idx]
        elif kind == "dialog":
            self.page.once(
                "dialog",
                lambda d: d.accept() if step["value"] == "accept" else d.dismiss(),
            )
        elif kind != "verify":
            target = self.resolve(step)
            if kind == "click":
                target.click()
            elif kind in {"input", "clear_and_input", "input_enter"}:
                if kind == "clear_and_input":
                    target.fill(step["value"])
                else:
                    target.press_sequentially(step["value"])
                if kind == "input_enter":
                    target.press("Enter")
            elif kind == "clear":
                target.fill("")
            elif kind == "enter":
                target.press("Enter")
            elif kind == "move":
                target.hover()
            elif kind == "check":
                target.check()
            elif kind == "uncheck":
                target.uncheck()
            elif kind == "press":
                target.press(step["value"])
            elif kind == "select":
                target.select_option(value=step["value"])
            elif kind == "canvas":
                target.click(position=step["value"])
            elif kind == "drag":
                dest = self.resolve(
                    dict(
                        locator=step["locator_2"],
                        locator_type=step.get("locator_type_2", "xpath"),
                        _element=step.get("_element_2"),
                    )
                )
                target.drag_to(dest)
            elif kind == "upload":
                from pathlib import Path

                base = Path(self.fixture_dir).resolve()
                file = (base / step["value"]).resolve(strict=True)
                if not file.is_relative_to(base) or not file.is_file():
                    raise ValueError("Upload requires a file under fixtures/")
                target.set_input_files(str(file))
            elif kind == "download":
                from pathlib import Path

                with self.page.expect_download() as pending:
                    target.click()
                filename = Path(
                    step.get("value") or pending.value.suggested_filename
                ).name
                pending.value.save_as(Path(self.output_dir) / "downloads" / filename)
            else:
                raise ValueError("Unsupported action " + kind)
        checks = step.get("result", [])
        for check in checks if isinstance(checks, list) else [checks]:
            t = check["type"]
            if t == "title":
                expect(self.page).to_have_title(check["value"])
            elif t == "url":
                expect(self.page).to_have_url(check["value"])
            else:
                target = self.resolve(check, t == "xpath")
                if t == "xpath":
                    expect(target.first).to_be_attached()
                elif t == "display":
                    expect(target).to_be_visible()
                elif t == "xpath_text":
                    expect(target).to_have_text(check["value"])
        return {
            "status": True,
            "msg": "Web action and assertions passed " + ", ".join(self.notes),
        }

    def hold(self, failed):
        """Pump browser events until the user closes the window or releases it from Studio."""
        from src.core.diagnostics import put

        opts = self.settings
        if not (opts["keep_finished"] or (failed and opts["keep_failure"])):
            return
        marker = self.output_dir / "holding.json"
        release = self.output_dir / "release"
        release.unlink(missing_ok=True)
        put(marker, dict(failed=failed))
        print("Đã chạy xong. Đóng cửa sổ kiểm thử để kết thúc.", flush=True)
        try:
            while (
                self.browser.is_connected()
                and self.context.pages
                and not release.exists()
            ):
                page = self.context.pages[0]
                try:
                    page.wait_for_timeout(250)
                except Exception:
                    if not page.is_closed() and self.browser.is_connected():
                        raise
        finally:
            marker.unlink(missing_ok=True)
            release.unlink(missing_ok=True)

    def quit_driver(self):
        try:
            if hasattr(self, "evidence"):
                self.evidence.finish()
            if self.browser.is_connected():
                self.context.close()
                self.browser.close()
        finally:
            self.runtime.stop()
