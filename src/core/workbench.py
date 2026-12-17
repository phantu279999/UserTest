"""Loopback-only workbench serving bundled UI and asynchronous CLI jobs."""

import argparse
import copy
from src.core import studio, browser_settings
import importlib.util
import json
import secrets
import os
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]


def validate_request(payload):
    mode = payload.get("mode")
    config = payload.get("config")
    engine = payload.get("engine", "selenium")
    if isinstance(config, dict) and any(
        k in config for k in ("element_pages", "data_sources")
    ):
        raise ValueError(
            "Use CLI for file references, import data and pages into Studio first"
        )
    if mode not in {"web", "api", "performance"} or engine not in {
        "selenium",
        "playwright",
        "patchright",
    }:
        raise ValueError("Loại kiểm thử hoặc engine không hợp lệ")
    if mode == "performance":
        from src.core.performance import validate

        validate(config)
    else:
        from src.core.schema import compile_config
        from src.base_selenium.process_actions import ProcessActions

        prepared = copy.deepcopy(config)
        if "elements_file" in prepared or "catalog" in payload:
            if (
                mode != "web"
                or engine == "selenium"
                or prepared.pop("elements_file", None) != "elements.json"
            ):
                raise ValueError(
                    "Chọn Playwright hoặc Patchright và dùng elements.json"
                )
            from src.core.catalog import bind

            prepared = bind(prepared, payload["catalog"])
        from src.core.selection import select_cases

        prepared = select_cases(prepared, payload.get("suite"))
        compiled = compile_config(prepared, payload.get("environment"))
        ProcessActions.validate(compiled)
        if mode == "api" and any(
            step["type"] != "api_request"
            for name in compiled["run"]
            for step in compiled[name]["action"]
        ):
            raise ValueError(
                "Tab API chỉ nhận bước api_request; dùng tab Web cho luồng kết hợp"
            )
        if engine in {"playwright", "patchright"}:
            from src.adapters.playwright_web import PlaywrightWeb

            PlaywrightWeb.validate(compiled)
    return mode, engine, config


class Workbench(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, output):
        super().__init__(address, Handler)
        self.token = secrets.token_urlsafe(32)
        self.output = Path(output).resolve()
        self.output.mkdir(parents=True, exist_ok=True)
        self.recording = None
        self.jobs = {}
        self.lock = threading.Lock()
        for file in self.output.glob("*/job.json"):
            try:
                job = json.loads(file.read_text(encoding="utf-8"))
                if job["id"] != file.parent.name:
                    continue
                if job["state"] == "running":
                    job.update(state="interrupted", exit_code=None)
                self.jobs[job["id"]] = job
            except (ValueError, KeyError, TypeError):
                pass

    def launch(self, payload):
        mode, engine, config = validate_request(payload)
        with self.lock:
            if any(job["state"] == "running" for job in self.jobs.values()):
                raise ValueError(
                    "Một lần chạy đang thực hiện. Chờ hoàn tất trước khi chạy tiếp."
                )
            options = None
            if mode == "web" and "catalog" in payload:
                root = studio.workspace(self.output, payload.get("project", "default"))
                options = browser_settings.normalize(
                    browser_settings.load(root), engine
                )
                if payload.get("browser_settings", options) != options:
                    raise ValueError(
                        "Cấu hình chạy đã thay đổi ở tab khác. Mở lại Cấu hình chạy để kiểm tra."
                    )
            identity = uuid.uuid4().hex
            folder = self.output / identity
            folder.mkdir()
            source = folder / "config.json"
            source.write_text(
                json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            if payload.get("fixture") and mode == "web":
                import base64, re

                item = payload["fixture"]
                if not re.fullmatch(r"[\w .-]{1,120}", item["name"]) or item[
                    "name"
                ].startswith("."):
                    raise ValueError("Invalid fixture file")
                (folder / "fixtures").mkdir()
                (folder / "fixtures" / item["name"]).write_bytes(
                    base64.b64decode(item["blob"], validate=True)
                )
            if "catalog" in payload:
                studio.write(folder / "elements.json", payload["catalog"])
            if mode == "performance":
                command = [
                    sys.executable,
                    "-m",
                    "src.core.performance",
                    "--config",
                    str(source),
                    "--output-dir",
                    str(folder),
                ]
            else:
                command = [
                    sys.executable,
                    str(ROOT / "main.py"),
                    "--config",
                    str(source),
                    "--output-dir",
                    str(folder),
                    "--engine",
                    engine,
                    "--driver",
                    "chrome_headless",
                ]
            if mode == "web" and "catalog" in payload:
                studio.write(folder / "browser.json", options)
                command.extend(["--browser-settings", str(folder / "browser.json")])
                for flag in ("debug", "evidence"):
                    if payload.get(flag) is True:
                        command.append("--" + flag)
                for opt in ("suite", "environment"):
                    if payload.get(opt):
                        command.append("--" + opt + "=" + payload[opt])
                if payload.get("ai") in ("suggest", "auto"):
                    command.append("--gemini-" + payload["ai"])
            job = {
                "id": identity,
                "mode": mode,
                "state": "running",
                "started": time.time(),
                "exit_code": None,
            }
            job.update(
                browser_settings=options,
                debug=payload.get("debug") is True,
                project=payload.get("project", "default"),
                engine=engine,
                environment=payload.get("environment")
                or (
                    config.get("default_environment", "default")
                    if isinstance(config, dict)
                    else "default"
                ),
                suite=payload.get("suite") or "",
            )
            self.jobs[identity] = job
            (folder / "job.json").write_text(json.dumps(job), encoding="utf-8")

            def execute():
                try:
                    with (folder / "console.log").open("w", encoding="utf-8") as log:
                        result = subprocess.run(
                            command,
                            cwd=ROOT,
                            stdout=log,
                            stderr=subprocess.STDOUT,
                            check=False,
                        )
                    code = result.returncode
                except Exception as exc:
                    (folder / "console.log").write_text(str(exc), encoding="utf-8")
                    code = 1
                with self.lock:
                    job.update(
                        state="passed" if code == 0 else "failed", exit_code=code
                    )
                    (folder / "job.json").write_text(json.dumps(job), encoding="utf-8")

            threading.Thread(target=execute, daemon=True).start()
            return dict(job)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def authorized(self):
        expected = f"127.0.0.1:{self.server.server_port}"
        return self.headers.get("Host") == expected and self.headers.get("Origin") in {
            None,
            "http://" + expected,
        }

    def respond(self, value, status=200):
        data = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self.authorized():
            return self.respond({"error": "Invalid local origin"}, 403)
        path = urlsplit(self.path).path
        if path == "/api/session":
            from src.adapters.intelligence import provider

            service = provider()
            gemini = bool(
                os.getenv("GEMINI_API_KEY")
                and os.getenv("GEMINI_MODEL")
                and importlib.util.find_spec("google")
                and importlib.util.find_spec("google.genai")
            )
            return self.respond(
                {
                    "token": self.server.token,
                    "gemini": gemini,
                    "provider": service,
                    "healing_ready": {
                        "gemini": gemini,
                        "ollama": bool(os.getenv("OLLAMA_MODEL")),
                        "openai": bool(
                            os.getenv("OPENAI_API_KEY")
                            and os.getenv("OPENAI_MODEL")
                            and importlib.util.find_spec("openai")
                        ),
                        "anthropic": bool(
                            os.getenv("ANTHROPIC_API_KEY")
                            and os.getenv("ANTHROPIC_MODEL")
                            and importlib.util.find_spec("anthropic")
                        ),
                    }.get(service, False),
                    "vision": os.getenv("USERTEST_VISION") == "1",
                    "capabilities": {
                        name: importlib.util.find_spec(name) is not None
                        for name in ["selenium", "playwright", "patchright", "locust"]
                    },
                }
            )
        if path == "/api/project":
            with self.server.lock:
                return self.respond(studio.project(self.server.output))
        if path == "/api/jobs":
            with self.server.lock:
                jobs = []
                from urllib.parse import parse_qs

                key = parse_qs(urlsplit(self.path).query).get("project", [None])[0]
                records = [
                    j
                    for j in self.server.jobs.values()
                    if not key or j.get("project", "default") == key
                ]
                selected = parse_qs(urlsplit(self.path).query).get("selected", [None])[
                    0
                ]
                recent = sorted(records, key=lambda j: j.get("started", 0))[-50:]
                if selected and not any(item["id"] == selected for item in recent):
                    recent[:0] = [item for item in records if item["id"] == selected]
                for item in recent:
                    job = dict(item)
                    folder = self.server.output / item["id"]
                    if job["state"] == "running" and (folder / "holding.json").exists():
                        try:
                            job["holding"] = studio.read(folder / "holding.json")
                        except FileNotFoundError:
                            pass
                    log = folder / "console.log"
                    job["log"] = ""
                    if log.exists():
                        with log.open("rb") as handle:
                            handle.seek(max(0, log.stat().st_size - 24000))
                            job["log"] = handle.read().decode(
                                "utf-8", errors="replace"
                            )[-12000:]
                    reports = list(folder.glob("**/report.html"))
                    job["report"] = (
                        "/reports/"
                        + str(reports[0].relative_to(self.server.output)).replace(
                            "\\", "/"
                        )
                        if reports
                        else None
                    )
                    jobs.append(job)
            return self.respond(jobs)
        if path.startswith("/reports/"):
            root = self.server.output
            from urllib.parse import unquote

            file = (root / unquote(path[len("/reports/") :])).resolve()
            import re

            if not file.is_relative_to(root) or not re.fullmatch(
                r"[a-zA-Z0-9_@-]+\.webm|report.html|preview.png|failure-\d+\.png|dom-\d+\.json|events.json|trace.zip|replay.mp4|junit.xml|ai-usage.json",
                file.name,
            ):
                return self.respond({"error": "Not found"}, 404)
        else:
            if path in ("/", "/studio.js", "/studio.css", "/practice.html"):
                root = ROOT / "frontend" / "studio"
            else:
                root = ROOT / "frontend" / "fe-auto" / "dist"
                if path == "/workbench":
                    path = "/index.html"
            file = (
                root / ("index.html" if path == "/" else path.lstrip("/"))
            ).resolve()
            if not file.is_relative_to(root):
                return self.respond({"error": "Not found"}, 404)
        if not file.is_file():
            return self.respond(
                {
                    "error": "UI chưa build: chạy npm ci và npm run build trong frontend/fe-auto"
                },
                404,
            )
        import mimetypes

        data = file.read_bytes()
        self.send_response(200)
        self.send_header(
            "Content-Type", mimetypes.guess_type(file)[0] or "application/octet-stream"
        )
        if path.startswith("/reports/"):
            self.send_header("Content-Security-Policy", "sandbox allow-scripts")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if (
            not self.authorized()
            or self.headers.get("X-Workbench-Token") != self.server.token
        ):
            return self.respond({"error": "Invalid local session"}, 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1048576:
                raise ValueError("Cấu hình tối đa 1 MiB")
            payload = json.loads(self.rfile.read(size))
            key = payload.get("project", "default")
            root = studio.workspace(self.server.output, key)
            if self.path == "/api/browser":
                with self.server.lock:
                    if "settings" in payload:
                        value = browser_settings.save(
                            root,
                            payload["settings"],
                            payload.get("engine", "playwright"),
                        )
                    else:
                        value = browser_settings.load(root)
                    return self.respond(
                        dict(settings=value, desktop=browser_settings.desktop())
                    )
            if self.path == "/api/release":
                with self.server.lock:
                    job = self.server.jobs[payload["id"]]
                    path = self.server.output / job["id"]
                    if (
                        job.get("project") != key
                        or not (path / "holding.json").exists()
                    ):
                        raise ValueError("Cửa sổ đã đóng hoặc không thuộc dự án")
                    (path / "release").touch()
                    return self.respond({"ok": True})
            if self.path == "/api/data":
                from src.core.data_sources import fake, decode
                import base64

                if "file" in payload:
                    data = decode(
                        payload["file"],
                        base64.b64decode(payload["blob"], validate=True),
                    )
                else:
                    data = fake(payload["count"], payload["columns"])
                return self.respond(data)
            if self.path == "/api/debug":
                from src.core.diagnostics import put

                job = self.server.jobs[payload["id"]]
                if job.get("project") != key or not job.get("debug"):
                    raise ValueError("Sai phiên debug")
                folder = self.server.output / job["id"]
                if "action" in payload:
                    if payload["action"] not in (
                        "step",
                        "pause",
                        "resume",
                        "stop",
                        "retry",
                    ):
                        raise ValueError("Unknown debug action")
                    put(folder / "control.json", payload)
                return self.respond(
                    studio.read(folder / "debug.json")
                    if (folder / "debug.json").exists()
                    else {}
                )
            if self.path == "/api/generate":
                from src.core.author import generate

                return self.respond(generate(payload))
            if self.path == "/api/record":
                from src.core.recorder import Recording

                with self.server.lock:
                    rec = self.server.recording
                    if payload["action"] == "start":
                        if rec and not rec.done.is_set():
                            raise ValueError("Đang ghi thao tác")
                        rec = self.server.recording = Recording(payload["url"])
                        threading.Thread(target=rec.run, daemon=True).start()
                    elif not rec or payload["id"] != rec.identity:
                        raise ValueError("Không có phiên ghi này")
                    elif payload["action"] == "stop":
                        rec.stop.set()
                    return self.respond(rec.status())
            if self.path == "/api/new-project":
                validate_request(payload)
                with self.server.lock:
                    return self.respond(studio.create(self.server.output, payload))
            if self.path == "/api/load":
                with self.server.lock:
                    return self.respond(
                        dict(
                            studio.project(root),
                            browser_settings=browser_settings.load(root),
                            projects=studio.projects(self.server.output),
                        )
                    )
            if self.path == "/api/dashboard":
                from src.core.metrics import dashboard

                with self.server.lock:
                    jobs = list(map(dict, self.server.jobs.values()))
                return self.respond(dashboard(self.server.output, jobs, key))
            if self.path == "/api/save":
                if "catalog" not in payload or payload.get("mode") != "web":
                    raise ValueError("Cần cả hai tệp")
                validate_request(payload)
                with self.server.lock:
                    return self.respond(studio.save(root, payload))
            if self.path == "/api/version":
                with self.server.lock:
                    item = studio.project(root, payload["id"])
                    if not payload["id"]:
                        raise ValueError("Chưa có bản lưu")
                    item["changes"] = studio.read(
                        root / "_studio" / payload["id"] / "changes.json"
                    )
                    return self.respond(item)
            if self.path == "/api/details":
                with self.server.lock:
                    identity = payload["id"]
                    job = self.server.jobs[identity]
                    if job.get("project", "default") != key:
                        raise ValueError("Sai dự án")
                    if job["state"] == "running":
                        raise ValueError("Đang chạy")
                    folder = self.server.output / identity
                    return self.respond(
                        {
                            name: studio.read(folder / (name + ".json"))
                            for name in (
                                "results",
                                "suggestions",
                                "healing",
                                "elements",
                                "config",
                            )
                            if (folder / (name + ".json")).exists()
                        }
                        | {
                            "artifacts": [
                                p.name
                                for p in folder.iterdir()
                                if p.suffix in (".png", ".mp4", ".webm", ".zip", ".xml")
                                or p.name.startswith(("dom-", "events.", "ai-usage."))
                            ]
                        }
                    )
            if self.path == "/api/validate":
                validate_request(payload)
                return self.respond({"valid": True})
            if self.path == "/api/run":
                return self.respond(self.server.launch(payload), 202)
            return self.respond({"error": "Not found"}, 404)
        except Exception as exc:
            return self.respond({"error": str(exc)}, 400)


def main():
    parser = argparse.ArgumentParser(description="UserTest local workbench")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with Workbench(("127.0.0.1", args.port), ROOT / "runs") as server:
        url = f"http://127.0.0.1:{server.server_port}"
        print(f"UserTest: {url}", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
