"""Local debugger mailbox and opt-in evidence collection."""

import json, os, time, base64, shutil, subprocess
from pathlib import Path
from uuid import uuid4


def put(path, data):
    tmp = path.with_suffix("." + uuid4().hex)
    tmp.write_text(json.dumps(data, ensure_ascii=False, default=str), encoding="utf-8")
    os.replace(tmp, path)


class Debugger:
    def __init__(self, folder):
        self.root = Path(folder)
        self.mode = "step"
        self.number = 0

    def before(self, runner, s, failed=None):
        self.number += 1
        cmd = self.root / "control.json"
        if (
            not failed
            and self.mode == "resume"
            and not s.get("breakpoint")
            and not cmd.exists()
        ):
            return
        state = self.root / "debug.json"
        web = getattr(runner, "web", None)
        target = (
            s["result"]
            if s["type"] == "verify" and isinstance(s.get("result"), dict)
            else s
        )
        if web:
            try:
                if target.get("locator"):
                    web.notes = []
                    from src.adapters.lookup import lookup

                    el = (
                        lookup(web.page, target["_element"], 0.08)[0]
                        if target.get("_element")
                        else web.locator(
                            target["locator"], target.get("locator_type", "xpath")
                        )
                    )
                    el.evaluate(
                        "e=>{e.style.outline='3px solid #00b98e';setTimeout(()=>e.style.outline='',15000)}",
                        timeout=300,
                    )
                web.page.screenshot(
                    path=str(self.root / "preview.png"),
                    mask=[
                        web.page.locator(
                            "input,textarea,[contenteditable],[data-private]"
                        )
                    ],
                    timeout=1500,
                )
            except Exception:
                pass
        put(
            state,
            dict(
                paused=True,
                number=self.number,
                case=runner.case,
                step=s,
                variables=runner.vars,
                failed=failed,
                editable=bool(target.get("locator")),
            ),
        )
        end = time.monotonic() + 600
        while time.monotonic() < end:
            if cmd.exists():
                event = json.loads(cmd.read_text(encoding="utf-8"))
                cmd.unlink()
                if event.get("action") == "pause":
                    continue
                if event.get("number") != self.number:
                    continue
                self.mode = event["action"]
                if self.mode == "stop":
                    raise KeyboardInterrupt("Debug stopped")
                if event.get("selector") and target.get("locator"):
                    target["locator"] = event["selector"]
                    target["locator_type"] = "css"
                    if target.get("_element"):
                        target["_element"]["selectors"] = [event["selector"]]
                put(state, dict(paused=False, number=self.number))
                return self.mode
            time.sleep(0.12)
        raise KeyboardInterrupt("Debugger timeout")


class Evidence:
    def __init__(self, web, folder, trace=True, screenshot=True, legacy_video=True):
        self.trace = trace
        self.screenshot = screenshot
        self.web = web
        self.root = Path(folder)
        self.events = []
        self.video = None
        self.frames = 0
        ctx = web.context
        if trace:
            ctx.tracing.start(screenshots=True, snapshots=True, sources=False)
        ctx.on(
            "response",
            lambda r: self.log(
                dict(
                    status=r.status,
                    resource=r.request.resource_type,
                    method=r.request.method,
                )
            ),
        )
        ctx.on("console", lambda m: self.log(dict(console=m.type)))
        if legacy_video and shutil.which("ffmpeg"):
            try:
                self.session = ctx.new_cdp_session(web.page)
                self.session.on("Page.screencastFrame", self.frame)
                self.session.send(
                    "Page.startScreencast",
                    {
                        "format": "jpeg",
                        "quality": 65,
                        "maxWidth": 1024,
                        "maxHeight": 720,
                    },
                )
            except Exception:
                self.log(dict(video="CDP unavailable"))

    def log(self, event):
        if len(self.events) < 3000:
            self.events.append(event)

    def frame(self, event):
        try:
            if self.video is None:
                self.video = subprocess.Popen(
                    [
                        "ffmpeg",
                        "-y",
                        "-loglevel",
                        "error",
                        "-f",
                        "image2pipe",
                        "-framerate",
                        "5",
                        "-i",
                        "-",
                        "-vf",
                        "scale=trunc(iw/2)*2:trunc(ih/2)*2",
                        "-vcodec",
                        "libx264",
                        "-pix_fmt",
                        "yuv420p",
                        str(self.root / "replay.mp4"),
                    ],
                    stdin=subprocess.PIPE,
                )
            self.video.stdin.write(base64.b64decode(event["data"]))
            self.frames += 1
            self.session.send(
                "Page.screencastFrameAck", {"sessionId": event["sessionId"]}
            )
        except Exception:
            self.log(dict(video="Frame unavailable"))

    def failure(self, row, n):
        from src.core.metrics import category

        tag = category(row["message"])
        hints = {
            "Trùng phần tử": "Thu hẹp scope hoặc dùng role và tên chính xác.",
            "Thiếu phần tử": "Kiểm tra URL, iframe, selector và trạng thái tải.",
            "Sai kết quả": "Đối chiếu dữ liệu đầu vào với kết quả nghiệp vụ.",
            "Quá thời gian": "Kiểm tra trạng thái hiển thị và khả năng thao tác.",
        }
        row.update(category=tag, hint=hints.get(tag, "Kiểm tra trace và dữ liệu thử."))
        if os.getenv("USERTEST_AI_DIAGNOSIS") == "1":
            try:
                from src.adapters.intelligence import ask

                row["analysis"] = ask(
                    "Phân loại lỗi kiểm thử và gợi ý kiểm tra bằng tiếng Việt. Dữ liệu: "
                    + json.dumps(
                        [tag, row["name_step"], row["message"].split(":")[0][:50]]
                    )
                )
            except Exception as exc:
                row["analysis"] = type(exc).__name__
        try:
            p = self.web.page
            if self.screenshot:
                p.screenshot(
                    path=str(self.root / f"failure-{n}.png"),
                    mask=[p.locator("input,textarea,[data-private],[contenteditable]")],
                    timeout=3000,
                )
            tree = p.locator("body *").evaluate_all(
                "a=>a.slice(0,500).map(e=>[e.localName,e.getAttribute('role'),e.childElementCount])"
            )
            put(self.root / f"dom-{n}.json", tree)
        except Exception:
            self.log(dict(snapshot="Unavailable"))

    def finish(self):
        if hasattr(self, "session"):
            try:
                self.session.send("Page.stopScreencast")
            except Exception:
                pass
        if self.video:
            try:
                self.video.stdin.close()
                self.video.wait(timeout=8)
            except Exception:
                self.video.kill()
        put(self.root / "events.json", self.events)
        if self.trace:
            self.web.context.tracing.stop(path=str(self.root / "trace.zip"))
