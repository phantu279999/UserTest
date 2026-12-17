"""Structured flow interpreter. Only JSON operators, with hard limits on loops."""

import time
from src.core.api_runner import ApiRunner, resolve, field

CONTROL = {
    "if",
    "while",
    "for_each",
    "break",
    "continue",
    "try_catch",
    "retry",
    "setup",
    "teardown",
    "set_variable",
    "wait_until",
    "extract_attribute",
    "extract_text",
    "keyword",
    "assert_value",
}
EXTRA = {
    "select",
    "press",
    "upload",
    "download",
    "drag",
    "tab",
    "dialog",
    "canvas",
    "check",
    "uncheck",
}
BRANCHES = ("steps", "then", "else", "catch", "finally")
PLUGINS = {}


def walk(steps):
    for s in steps:
        yield s
        if s.get("type") in CONTROL:
            for k in BRANCHES:
                yield from walk(s.get(k, []))


def validate_step(s, loop=False):
    from src.base_selenium.process_actions import ProcessActions

    k = s["type"]
    if k not in CONTROL | EXTRA:
        ProcessActions.validate({"run": ["nested"], "nested": {"action": [s]}})
        return
    if k in ("break", "continue") and not loop:
        raise ValueError(k + " outside loop")
    if k == "keyword" and s.get("keyword") not in PLUGINS:
        raise ValueError("Unknown keyword")
    if k in {"if", "while", "wait_until", "assert_value"}:
        c = s.get("condition", {})
        if c.get("type") not in (
            "visible",
            "hidden",
            "equals",
            "not_equals",
            "contains",
            "truthy",
            "enabled",
        ):
            raise ValueError("Unknown condition")
        if c["type"] in ("equals", "not_equals", "contains") and not all(
            key in c for key in ("left", "right")
        ):
            raise ValueError("Compare requires left and right")
        if c["type"] in ("visible", "hidden", "enabled") and not c.get("locator"):
            raise ValueError("Missing condition target")
    if k in ("retry", "while", "for_each"):
        n = s.get("limit", 3 if k == "retry" else 100)
        if type(n) != int or not 1 <= n <= 1000:
            raise ValueError("Invalid loop limit")
    if k == "retry" and any(
        x["type"]
        not in (
            "verify",
            "wait_until",
            "assert_value",
            "extract_text",
            "extract_attribute",
        )
        for x in s.get("steps", [])
    ):
        raise ValueError("Only read-only checks can retry")
    if k in (
        "set_variable",
        "for_each",
        "extract_text",
        "extract_attribute",
    ) and not s.get("var"):
        raise ValueError("Missing var")
    if k in (EXTRA - {"tab", "dialog"}) | {
        "extract_text",
        "extract_attribute",
    } and not s.get("locator"):
        raise ValueError("Missing target")
    if k == "drag" and not s.get("locator_2"):
        raise ValueError("Missing target_2")
    required = {
        "if": "then",
        "while": "steps",
        "for_each": "steps",
        "retry": "steps",
        "setup": "steps",
        "teardown": "steps",
        "try_catch": "steps",
    }
    if k in required and not s.get(required[k]):
        raise ValueError("Missing block " + required[k])
    if k == "try_catch" and not s.get("catch"):
        raise ValueError("Empty catch")
    for key in BRANCHES:
        if key in s:
            if not isinstance(s[key], list):
                raise ValueError("Block must be a list")
            for child in s[key]:
                validate_step(child, loop or k in ("for_each", "while"))


class Signal(Exception):
    pass


class Failed(Exception):
    pass


class AdvancedRunner(ApiRunner):
    debug = None

    def browser(self):
        if getattr(self, "web", None) is None:
            self.web = self.web_factory()
        return self.web

    def condition(self, c):
        c = resolve(c, self.vars)
        k = c["type"]
        if k in ("visible", "hidden", "enabled"):
            web = self.browser()
            from src.adapters.lookup import lookup

            spec = c.get("_element")
            try:
                loc = (
                    lookup(web.page, spec, 0.05)[0]
                    if spec
                    else web.locator(c["locator"], c.get("locator_type", "xpath"))
                )
            except ValueError as e:
                if "no unique" not in str(e):
                    raise
                return k == "hidden"
            visible = loc.is_visible()
            if k == "hidden":
                return not visible
            return visible and (k != "enabled" or loc.is_enabled())
        a, b = c.get("left"), c.get("right")
        if k == "contains":
            return b in a
        if k == "truthy":
            return bool(a)
        return (a == b) == (k == "equals")

    def recover(self, start):
        for r in self.rows[start:]:
            if not r["status"]:
                r.update(state="RECOVERED", status=True)

    def action(self, s):
        k = s["type"]
        if k in ("setup", "teardown"):
            return self.block(s["steps"])
        if k in ("break", "continue"):
            raise Signal(k)
        if k == "if":
            return self.block(
                s.get("then" if self.condition(s["condition"]) else "else", [])
            )
        if k in ("for_each", "while"):
            limit = s.get("limit", 100)
            items = resolve(s.get("items", []), self.vars)
            if k == "for_each" and (not isinstance(items, list) or len(items) > limit):
                raise ValueError("Invalid items or loop limit exceeded")
            for i in range(limit + 1):
                if k == "while":
                    if not self.condition(s["condition"]):
                        break
                    if i == limit:
                        raise ValueError("while limit exceeded")
                else:
                    if i >= len(items):
                        break
                    self.vars[s["var"]] = items[i]
                try:
                    self.block(s["steps"])
                except Signal as e:
                    if str(e) == "break":
                        break
            return
        if k in ("retry", "try_catch"):
            attempts = s.get("limit", 3) if k == "retry" else 1
            try:
                for i in range(attempts):
                    start = len(self.rows)
                    try:
                        self.block(s["steps"])
                        break
                    except Failed as exc:
                        if k == "try_catch":
                            self.vars["error"] = str(exc)
                            self.recover(start)
                            self.block(s["catch"])
                            break
                        if i + 1 == attempts:
                            raise
                        self.recover(start)
                        time.sleep(0.15)
            finally:
                self.block(s.get("finally", []))
            return
        if k in ("wait_until", "assert_value"):
            end = time.monotonic() + self.timeout
            while not self.condition(s["condition"]):
                if k == "assert_value" or time.monotonic() >= end:
                    raise AssertionError("Condition failed")
                time.sleep(0.1)
            return
        s = resolve(s, self.vars)
        if k == "set_variable":
            self.vars[s["var"]] = s["value"]
        elif k == "keyword":
            value = PLUGINS[s["keyword"]](**s.get("args", {}))
            if "var" in s:
                self.vars[s["var"]] = value
        elif k in ("extract_text", "extract_attribute"):
            web = self.browser()
            web.notes = []
            el = web.resolve(s)
            self.vars[s["var"]] = (
                el.inner_text()
                if k == "extract_text"
                else el.get_attribute(s["attribute"])
            )
        elif k == "api_request":
            response = self.adapter.send(s, self.timeout)
            for c in s["assertions"]:
                value = (
                    response["status"]
                    if c["type"] == "status"
                    else field(response["body"], c["path"])
                )
                if value != c["value"]:
                    raise AssertionError("HTTP assertion failed")
            for name, path in s.get("extract", {}).items():
                self.vars[name] = field(response["body"], path)
        else:
            return self.execute_web(s)["msg"]

    def block(self, steps, keep=False):
        for s in steps:
            self.count += 1
            if self.count > 10000:
                raise Failed("Step budget exceeded")
            started = time.monotonic()
            row = dict(
                case_test=self.case,
                name_step=s.get("name") or s["type"],
                assertions=[],
                status=True,
                state="PASSED",
                message="OK",
            )
            try:
                if self.debug:
                    self.debug.before(self, s)
                msg = self.action(s)
                if s["type"] in {
                    "if",
                    "while",
                    "for_each",
                    "try_catch",
                    "retry",
                    "setup",
                    "teardown",
                }:
                    continue
                row["message"] = msg or "OK"
                time.sleep(self.delay + s.get("sleep", 0))
            except Signal:
                raise
            except Failed:
                if keep:
                    continue
                raise
            except Exception as exc:
                row.update(
                    status=False, state="FAILED", message=f"{type(exc).__name__}: {exc}"
                )
                if getattr(self, "web", None) and hasattr(self.web, "evidence"):
                    self.web.evidence.failure(row, len(self.rows))
                if self.debug and s["type"] in (
                    "verify",
                    "extract_text",
                    "extract_attribute",
                    "wait_until",
                    "assert_value",
                ):
                    if self.debug.before(self, s, row["message"]) == "retry":
                        try:
                            if (
                                s["type"] == "verify"
                                and isinstance(s.get("result"), dict)
                                and s.get("locator")
                            ):
                                s["result"].update(
                                    locator=s["locator"], locator_type="css"
                                )
                            self.action(s)
                            row.update(
                                status=True,
                                state="RECOVERED",
                                message="Retried after debug: " + row["message"],
                            )
                        except Exception as retry_error:
                            row["message"] = str(retry_error)
            row["duration_seconds"] = round(time.monotonic() - started, 4)
            self.rows.append(row)
            if not row["status"] and not keep:
                raise Failed(row["message"])

    def app_run(self):
        from src.base_selenium.process_actions import ProcessActions

        self.rows = []
        for self.case in self.data["run"]:
            c = self.data[self.case]
            self.vars = {}
            self.count = 0
            self.delay = c.get("time_sleep_action", 0)
            steps = c["action"]
            try:
                self.block([s for s in steps if s["type"] == "setup"])
                self.block(
                    [s for s in steps if s["type"] not in ("setup", "teardown")],
                    c.get("continue_on_failure", False),
                )
            except Failed as e:
                if str(e) == "Step budget exceeded":
                    self.rows.append(
                        dict(
                            case_test=self.case,
                            name_step="Limit",
                            status=False,
                            state="FAILED",
                            message=str(e),
                            duration_seconds=0,
                            assertions=[],
                        )
                    )
            finally:
                self.count = 0
                for s in steps:
                    if s["type"] == "teardown":
                        self.block(s["steps"], True)
        ProcessActions.write_result_to_file(self, self.rows)
        return self.rows
