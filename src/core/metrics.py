"""Aggregate job results and export a portable JUnit report."""

from collections import Counter, defaultdict
from xml.etree import ElementTree as ET
import re
from src.core.catalog import read


def junit(rows, path):
    cases = defaultdict(list)
    for row in rows:
        cases[row["case_test"]].append(row)
    suite = ET.Element("testsuite", name="UserTest", tests=str(len(cases)))
    failures = 0
    for name, steps in cases.items():
        case = ET.SubElement(
            suite,
            "testcase",
            name=name,
            classname="UserTest",
            time=str(round(sum(s["duration_seconds"] for s in steps), 4)),
        )
        bad = [s for s in steps if not s["status"] and s["state"] != "SKIPPED"]
        if bad:
            failures += 1
            ET.SubElement(case, "failure", message=bad[0]["name_step"]).text = (
                "\n".join(str(s["message"]) for s in bad)
            )
    suite.set("failures", str(failures))
    raw = ET.tostring(suite, encoding="unicode")
    path.write_text(re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]", "", raw), encoding="utf-8")


def category(msg):
    text = msg.lower()
    for token, label in [
        ("ambiguous", "Trùng phần tử"),
        ("no unique", "Thiếu phần tử"),
        ("assertion", "Sai kết quả"),
        ("timeout", "Quá thời gian"),
        ("targetclosed", "Trình duyệt"),
        ("net::", "Kết nối"),
    ]:
        if token in text:
            return label
    return "Lỗi khác"


def dashboard(root, jobs, key):
    failures = Counter()
    hot = Counter()
    history = []
    for j in sorted(jobs, key=lambda r: r["started"], reverse=True):
        if (
            j.get("project", "default") != key
            or j["mode"] != "web"
            or j["state"] == "running"
        ):
            continue
        folder = root / j["id"]
        rows = (
            read(folder / "results.json") if (folder / "results.json").exists() else []
        )
        events = (
            read(folder / "healing.json") if (folder / "healing.json").exists() else []
        )
        failed = [r for r in rows if r["state"] == "FAILED"]
        for r in failed:
            failures[category(str(r["message"]))] += 1
            hot[(r["case_test"], r["name_step"])] += 1
        if not failed and j["state"] != "passed":
            failures["Lỗi chạy / gián đoạn"] += 1
        history.append(
            dict(
                j,
                steps=len(rows),
                seconds=round(sum(r["duration_seconds"] for r in rows), 2),
                failed=len(failed),
                recovered=sum(e.get("decision") in ("matched", "auto") for e in events),
            )
        )
    return dict(
        history=history, errors=failures, hot=[[*k, n] for k, n in hot.most_common(8)]
    )
