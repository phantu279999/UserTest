"""Load independent page objects relative to the suite, never the working directory."""

import json
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def load_suite(path, engine="playwright"):
    path = Path(path)
    suite = read(path)
    from src.core.data_sources import dataset

    for key, source in suite.pop("data_sources", {}).items():
        suite.setdefault("datasets", {})[key] = dataset(source, path.parent)
    if "element_pages" in suite:
        items = {}
        for page, file in suite.pop("element_pages").items():
            if not page or "." in page:
                raise ValueError("Invalid page name")
            for k, v in read(path.parent / file)["elements"].items():
                full = page + "." + k
                if full in items:
                    raise ValueError("Duplicate element " + full)
                items[full] = v
        if engine == "selenium":
            raise ValueError("Page catalogs require Playwright or Patchright")
        bind(suite, {"elements": items})
    if "elements_file" not in suite:
        return suite
    if engine not in ("playwright", "patchright"):
        raise ValueError("elements_file requires --engine playwright or patchright")
    catalog = read(path.parent / suite.pop("elements_file"))
    return bind(suite, catalog)


def bind(suite, catalog):
    items = catalog.get("elements")
    if not isinstance(items, dict) or not items:
        raise ValueError("Expected non-empty elements object")
    objects = suite.setdefault("objects", {})
    for key, item in items.items():
        if not key or key in objects or not isinstance(item, dict):
            raise ValueError(f"Invalid or duplicate target {key}")
        selectors = item.get("selectors", [])
        if not isinstance(selectors, list) or any(
            not isinstance(s, str) or not s.strip() for s in selectors
        ):
            raise ValueError(f"{key}: expected selector strings")
        if "role" in item or "name" in item:
            if not all(
                isinstance(item.get(k), str) and item[k].strip()
                for k in ("role", "name")
            ):
                raise ValueError(f"{key}: role and name required together")
        aliases = item.get("aliases", [])
        if not isinstance(aliases, list) or any(
            not isinstance(a, str) or not a.strip() for a in aliases
        ):
            raise ValueError(f"{key}: invalid aliases")
        objects[key] = {
            "locator": selectors[0] if selectors else key,
            "locator_type": "css",
            "_element": dict(item, key=key),
        }
    return suite


def save_candidates(config, web, output, apply=False):
    import os
    import tempfile

    path = Path(config)
    doc = read(path)
    sources = {
        path.parent / file: page + "."
        for page, file in doc.get("element_pages", {}).items()
    }
    if doc.get("elements_file"):
        sources[path.parent / doc["elements_file"]] = ""
    changes = {}
    for source, prefix in sources.items():
        catalog = read(source)
        dirty = False
        for name, item in catalog["elements"].items():
            key = prefix + name
            selector = web.discovered.get(key)
            old = item.get("selectors", [])
            if selector and key not in web.conflicts and selector not in old:
                item["selectors"] = [selector, *old]
                changes[key] = selector
                dirty = True
        if apply and dirty:
            with tempfile.NamedTemporaryFile(dir=source.parent, delete=False) as tmp:
                tmp.write(
                    (json.dumps(catalog, ensure_ascii=False, indent=2) + "\n").encode()
                )
            history = source.parent / ".usertest-history"
            history.mkdir(exist_ok=True)
            from time import time_ns

            (history / f"{time_ns()}-{source.name}").write_bytes(source.read_bytes())
            os.replace(tmp.name, source)
    (Path(output) / "suggestions.json").write_text(
        json.dumps(changes, ensure_ascii=False, indent=2), encoding="utf-8"
    )
