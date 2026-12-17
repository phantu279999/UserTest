"""Bounded data readers. Database connections and paths are local Python/CLI options."""

import csv, io, json, re, os
from pathlib import Path


def rows(data):
    if (
        not isinstance(data, list)
        or not data
        or len(data) > 10000
        or any(not isinstance(r, dict) or not r for r in data)
    ):
        raise ValueError("Expected 1–10000 object rows")
    return json.loads(json.dumps(data, default=str, allow_nan=False))


def decode(name, blob, sheet=None):
    ext = Path(name).suffix.lower()
    if ext == ".json":
        return rows(json.loads(blob.decode("utf-8-sig")))
    if ext == ".csv":
        return rows(list(csv.DictReader(io.StringIO(blob.decode("utf-8-sig")))))
    if ext != ".xlsx":
        raise ValueError("Use CSV, JSON or XLSX")
    from openpyxl import load_workbook
    from zipfile import ZipFile

    with ZipFile(io.BytesIO(blob)) as z:
        if sum(x.file_size for x in z.infolist()) > 32000000:
            raise ValueError("Workbook too large")
    book = load_workbook(io.BytesIO(blob), data_only=True, read_only=True)
    try:
        it = (book[sheet] if sheet else book.active).values
        keys = list(next(it, []))
        if (
            not keys
            or not all(isinstance(k, str) and k for k in keys)
            or len(set(keys)) != len(keys)
        ):
            raise ValueError("Invalid column names")
        from itertools import islice

        return rows(
            [
                dict(zip(keys, r))
                for r in islice(it, 10001)
                if any(v is not None for v in r)
            ]
        )
    finally:
        book.close()


def fake(count, columns, seed=42, locale="vi_VN"):
    from faker import Faker

    f = Faker(locale)
    f.seed_instance(seed)
    if (
        not 1 <= int(count) <= 10000
        or not columns
        or not set(columns.values())
        <= {
            "name",
            "safe_email",
            "city",
            "uuid4",
            "random_int",
            "word",
            "date",
            "company",
            "bothify",
        }
    ):
        raise ValueError("Invalid Faker fields/count")
    return rows(
        [{k: getattr(f, v)() for k, v in columns.items()} for _ in range(int(count))]
    )


def dataset(source, base="."):
    if "file" in source:
        path = Path(base) / source["file"]
        return decode(path.name, path.read_bytes(), source.get("sheet"))
    if "faker" in source:
        return fake(source["count"], source["faker"], source.get("seed", 42))
    if "api" in source:
        from src.adapters.http import HttpAdapter
        from src.core.api_runner import field

        response = HttpAdapter().send(dict(method="GET", url=source["api"]), 10)
        if not 200 <= response["status"] < 300:
            raise ValueError("Dataset GET failed")
        return rows(field(response["body"], source.get("path", "")))
    from sqlalchemy import create_engine, select, Table, MetaData

    if "sqlite" in source:
        path = (Path(base) / source["sqlite"]).resolve(strict=True)
        url = "sqlite:///" + str(path)
    else:
        url = os.environ[source["database_env"]]
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            t = Table(source["table"], MetaData(), autoload_with=conn)
            return rows(
                [dict(r) for r in conn.execute(select(t).limit(10001)).mappings()]
            )
    finally:
        engine.dispose()
