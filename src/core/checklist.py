"""Export expanded web cases for manual execution."""
import argparse
import csv
from pathlib import Path

from src.core.catalog import load_suite
from src.core.schema import compile_config


def cell(value):
    text = str(value)
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def export(config, output, environment=None):
    data = compile_config(load_suite(config), environment)
    with Path(output).open("x", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Case", "STT", "Bước thực hiện", "Thao tác", "Đối tượng",
                         "Dữ liệu", "Mong đợi", "Thực tế", "Pass/Fail"])
        for name in data["run"]:
            for number, step in enumerate(data[name]["action"], 1):
                checks = step.get("result", [])
                expected = []
                for check in checks if isinstance(checks, list) else [checks]:
                    key = check.get("_element", {}).get("key", "")
                    expected.append(f"{key} {check['type']} {check.get('value','')}".strip())
                value = step.get("value", "")
                if str(value).startswith("data:"):
                    value = "Trang demo cục bộ"
                writer.writerow(map(cell, [
                    name, number, step.get("name", ""), step["type"],
                    step.get("_element", {}).get("key", ""), value,
                    "\n".join(expected), "", ""]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config")
    parser.add_argument("output")
    parser.add_argument("--environment")
    export(**vars(parser.parse_args()))
