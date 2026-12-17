"""Browser preferences belong to a local project, separate from versioned cases."""

import json
import os
import sys
from pathlib import Path

from src.core.diagnostics import put

DEFAULTS = dict(
    browser="chromium",
    headless=True,
    slow_mo=0,
    timeout=10,
    width=1280,
    height=720,
    maximize=False,
    keep_failure=False,
    keep_finished=False,
    screenshot=False,
    video=False,
)


def desktop():
    return not sys.platform.startswith("linux") or bool(
        os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")
    )


def defaults():
    return dict(DEFAULTS, headless=not desktop(), timeout=30)


def normalize(data, engine="playwright"):
    if not isinstance(data, dict) or set(data) - set(DEFAULTS):
        raise ValueError("Cấu hình trình duyệt không hợp lệ")
    opts = {**DEFAULTS, **data}
    for k, val in DEFAULTS.items():
        if type(opts[k]) is not type(val):
            raise ValueError(f"Kiểu dữ liệu không hợp lệ cho {k}")
    for key, lower, upper in [
        ("width", 320, 7680),
        ("height", 240, 4320),
        ("slow_mo", 0, 60000),
        ("timeout", 1, 3600),
    ]:
        if not lower <= opts[key] <= upper:
            raise ValueError(f"{key} cần nằm trong khoảng {lower}–{upper}")
    if opts["browser"] not in ("chromium", "firefox", "webkit"):
        raise ValueError("Trình duyệt không hợp lệ")
    if engine == "patchright" and opts["browser"] != "chromium":
        raise ValueError("Patchright chỉ hỗ trợ Chromium trong Studio")
    if opts["headless"] and any(
        opts[k] for k in ("maximize", "keep_failure", "keep_finished")
    ):
        raise ValueError("Tắt Headless để phóng to hoặc giữ cửa sổ")
    if opts["maximize"] and opts["browser"] != "chromium":
        raise ValueError("Phóng to cửa sổ chỉ hỗ trợ Chromium")
    return opts


def load(root):
    file = Path(root) / "_studio" / "browser.json"
    return (
        normalize(json.loads(file.read_text(encoding="utf-8")))
        if file.exists()
        else defaults()
    )


def save(root, options, engine):
    value = normalize(options, engine)
    directory = Path(root) / "_studio"
    directory.mkdir(exist_ok=True, parents=True)
    put(directory / "browser.json", value)
    return value


def launch_options(o, output):
    launch = dict(headless=o["headless"], slow_mo=o["slow_mo"])
    if o["browser"] == "chromium":
        launch["executable_path"] = os.getenv("USERTEST_CHROMIUM")
    if o["maximize"]:
        launch["args"] = ["--start-maximized"]
        context = {"no_viewport": True}
    else:
        size = dict(width=o["width"], height=o["height"])
        context = dict(viewport=size, screen=size.copy())
    if o["video"]:
        context["record_video_dir"] = str(Path(output).resolve())
    return launch, context
