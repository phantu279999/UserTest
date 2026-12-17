"""One local project, immutable snapshots and optimistic concurrency."""

import json
import os
import time
import uuid
from pathlib import Path

from src.core.catalog import read

DEMO = Path(__file__).resolve().parents[2] / "examples/draft"


def write(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def project(root, revision=None):
    base = root / "_studio"
    current = read(base / "current.json") if (base / "current.json").exists() else ""
    history = sorted(
        (read(p) for p in base.glob("*/meta.json")),
        key=lambda x: x["time"],
        reverse=True,
    )
    if revision is None:
        revision = current
    if revision and revision not in {r["id"] for r in history}:
        raise ValueError("Phiên bản không tồn tại")
    source = base / revision if revision else DEMO
    return dict(
        config=read(source / "flow.json"),
        catalog=read(source / "elements.json"),
        revision=current,
        history=history,
    )


def save(root, payload):
    previous = project(root)
    if payload.get("revision") != previous["revision"]:
        raise ValueError(
            "Dự án đã thay đổi ở cửa sổ khác. Hãy xuất bản nháp trước khi tải lại."
        )
    revision = uuid.uuid4().hex
    folder = root / "_studio" / revision
    folder.mkdir(parents=True)
    old = previous["catalog"]["elements"]
    new = payload["catalog"]["elements"]
    changes = {
        k: {"before": old.get(k), "after": new.get(k)}
        for k in sorted(old.keys() | new.keys())
        if old.get(k) != new.get(k)
    }
    write(folder / "flow.json", payload["config"])
    write(folder / "elements.json", payload["catalog"])
    write(folder / "changes.json", changes)
    write(
        folder / "meta.json",
        dict(
            id=revision,
            time=time.time(),
            keys=list(changes),
            note=str(payload.get("note", "Lưu"))[:120],
        ),
    )
    tmp = folder.parent / "next.json"
    write(tmp, revision)
    os.replace(tmp, folder.parent / "current.json")
    return project(root)


def projects(root):
    result = {"default": "Mặc định"}
    for file in (root / "_projects").glob("*/name.json"):
        if (file.parent / "_studio/current.json").exists():
            result[file.parent.name] = read(file)
    return result


def workspace(root, key):
    if key not in projects(root):
        raise ValueError("Dự án không tồn tại")
    return root if key == "default" else root / "_projects" / key


def create(root, payload):
    name = payload["name"].strip()
    if not 1 <= len(name) <= 80 or name.casefold() in {
        s.casefold() for s in projects(root).values()
    }:
        raise ValueError("Tên dự án trống, quá dài hoặc đã tồn tại")
    key = uuid.uuid4().hex
    dest = root / "_projects" / key
    dest.mkdir(parents=True)
    write(dest / "name.json", name)
    save(dest, dict(payload, revision="", note="Khởi tạo dự án"))
    return {"key": key}
