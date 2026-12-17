"""Portable, escaped HTML result report; no external assets or scripts."""

from html import escape
from pathlib import Path


def write_html(results, destination):
    counts = {
        s: sum(r["state"] == s for r in results)
        for s in ["PASSED", "FAILED", "SKIPPED", "RECOVERED"]
    }
    rows = []
    for row in results:
        values = [
            row["case_test"],
            row["name_step"],
            row["state"],
            "\n".join(
                str(x)
                for x in [row["message"], row.get("hint"), row.get("analysis")]
                if x
            ),
            row["duration_seconds"],
        ]
        cells = "".join(f"<td>{escape(str(v))}</td>" for v in values)
        rows.append(f"<tr>{cells}</tr>")
    content = """<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Test report</title>
<style>body{font:16px system-ui;margin:32px;color:#172033;background:#f5f7fb}table{border-collapse:collapse;width:100%;background:white}th,td{border:1px solid #ccd3df;padding:12px;text-align:left;white-space:pre-wrap;overflow-wrap:anywhere}th{background:#e5ecf7}h1{margin-bottom:8px}</style>
<h1>Kết quả kiểm thử</h1>"""
    content += "<p>" + " · ".join(f"{k}: {v}" for k, v in counts.items()) + "</p>"
    content += "<table><thead><tr><th>Case</th><th>Bước</th><th>Trạng thái</th><th>Chi tiết / Expected / Actual</th><th>Giây</th></tr></thead><tbody>"
    content += "".join(rows) + "</tbody></table></html>"
    Path(destination).write_text(content, encoding="utf-8")
