"""Loads one table with a column of every type and records what each destination makes of it."""

import csv
import json
import sqlite3

import duckdb

import scenarios

DB = {
    "postgres": [
        ("boolean", "true"), ("smallint", "7"), ("integer", "42"), ("bigint", "9007199254740993"),
        ("real", "1.5"), ("double precision", "0.1"), ("numeric(12,2)", "2.50"), ("numeric", "123.456"),
        ("text", "'Ann'"), ("varchar(20)", "'Ann'"), ("mood", "'happy'"), ("bytea", r"'\x00ff'"),
        ("date", "'2026-01-31'"), ("time", "'10:30:00'"), ("timestamp", "'2026-01-31 10:30:00'"),
        ("timestamptz", "'2026-01-31 10:30:00+00'"), ("uuid", "'3f8a1c2e-0b5d-4e6f-9a7b-1c2d3e4f5a6b'"),
        ("json", "'{\"a\": 1}'"), ("jsonb", "'{\"a\": 1}'"), ("integer[]", "'{1,2}'"),
        ("interval", "'1 day 2 hours'"), ("inet", "'10.0.0.1'"),
    ],
    "duckdb": [
        ("BOOLEAN", "true"), ("TINYINT", "7"), ("SMALLINT", "7"), ("INTEGER", "42"),
        ("BIGINT", "9007199254740993"), ("UBIGINT", "42"), ("HUGEINT", "42"), ("FLOAT", "1.5"),
        ("DOUBLE", "0.1"), ("DECIMAL(12,2)", "2.50"), ("VARCHAR", "'Ann'"),
        ("ENUM('happy', 'sad')", "'happy'"), ("BLOB", r"'\x00\xFF'"), ("DATE", "'2026-01-31'"),
        ("TIME", "'10:30:00'"), ("TIMESTAMP", "'2026-01-31 10:30:00'"),
        ("TIMESTAMPTZ", "'2026-01-31 10:30:00+00'"), ("UUID", "'3f8a1c2e-0b5d-4e6f-9a7b-1c2d3e4f5a6b'"),
        ("JSON", "'{\"a\": 1}'"), ("INTEGER[]", "[1, 2]"), ("STRUCT(a INTEGER)", "{'a': 1}"),
        ("INTERVAL", "'1 day 2 hours'"),
    ],
    "sqlite": [
        ("BOOLEAN", "1"), ("SMALLINT", "7"), ("INTEGER", "9007199254740993"), ("REAL", "0.1"),
        ("DECIMAL(12,2)", "2.5"), ("DECIMAL", "'123.456'"), ("TEXT", "'Ann'"), ("BLOB", "x'00ff'"),
        ("DATE", "'2026-01-31'"), ("TIME", "'10:30:00'"), ("DATETIME", "'2026-01-31 10:30:00'"),
        ("TIMESTAMPTZ", "'2026-01-31 10:30:00Z'"), ("UUID", "'3f8a1c2e-0b5d-4e6f-9a7b-1c2d3e4f5a6b'"),
        ("JSON", "'{\"a\": 1}'"),
    ],
}
# The value in the file, and the type that is set for it, if any.
FILE = [
    ("true", None), ("42", None), ("0.1", None), ("2.50", "decimal(12,2)"), ("123.456", "numeric"),
    ("Ann", None), ("007", None), ("2026-01-31", None), ("10:30:00", "time"),
    ("2026-01-31T10:30:00", None), ("2026-01-31T10:30:00Z", None),
    ("3f8a1c2e-0b5d-4e6f-9a7b-1c2d3e4f5a6b", "uuid"), ('{"a": 1}', "json"), (r"\x00ff", "binary"),
]
BARE = {"true", "42", "0.1", "2.50", "123.456", '{"a": 1}'}


class Number(str):
    """A number in JSON as it is written."""


def text(value):
    if isinstance(value, Number):
        return str(value)
    if isinstance(value, dict):
        return "{" + ", ".join(f'"{k}": {text(v)}' for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(map(text, value)) + "]"
    return json.dumps(value)


def record(place, psql):
    """[source type or value, example, result] for each type."""
    source, to = place.source, place.to
    if source in DB:
        types = DB[source]
        made = "create table types(" + ",".join(f"c{i} {t}" for i, (t, _) in enumerate(types)) + ");"
        made += "insert into types values(" + ",".join(v for _, v in types) + ")"
        if source == "postgres":
            psql("create type mood as enum ('happy', 'sad');" + made, place.dbs[0])
        else:
            name = {"sqlite": "app.db", "duckdb": "shop.duckdb"}[source]
            db = (sqlite3 if source == "sqlite" else duckdb).connect(str(place.dir / name))
            for sql in made.split(";"):
                db.execute(sql)
            if source == "sqlite":
                db.commit()
            db.close()
        shown = [("enum" if t == "mood" else t, v.removeprefix("x").strip("'") if v[0] in "'x" else v)
                 for t, v in types]
        settings = scenarios.FROM[source]
    else:
        path = place.dir / f"types.{source}"
        if source == "csv":
            with open(path, "w", newline="") as f:
                out = csv.writer(f)
                out.writerow([f"c{i}" for i in range(len(FILE))])
                out.writerow([v for v, _ in FILE])
        else:
            path.write_text("{" + ", ".join(
                f'"c{i}": {v if v in BARE else json.dumps(v)}' for i, (v, _) in enumerate(FILE)) + "}\n")
        types = {f"c{i}": t for i, (_, t) in enumerate(FILE) if t}
        settings = f"{{ path: types.{source}, types: {json.dumps(types)} }}"
        shown = [(v if source == "csv" or v in BARE else json.dumps(v), t or "") for v, t in FILE]
    target = scenarios.TO[to] if (source, to) != ("postgres", "postgres") else "{ url: ${TARGET_URL} }"
    if to in scenarios.FILES:
        target = f'{{ path: "{{stream}}-out.{to}" }}'
    (place.dir / "types.yaml").write_text(
        f"from: {{ {source}: {settings} }}\nto: {{ {to}: {target} }}\nstreams: [types]\n")
    place.show("elver run types.yaml")
    if to == "csv":
        with open(place.dir / "types-out.csv", newline="") as f:
            result = list(csv.reader(f))[1]
    elif to == "json":
        row = json.loads((place.dir / "types-out.json").read_text(), parse_float=Number)
        result = [text(row[f"c{i}"]) for i in range(len(shown))]
    elif to == "postgres":
        result = psql("select format_type(atttypid, atttypmod) from pg_attribute where attrelid = "
                      "'types'::regclass and attnum > 0 order by attnum", place.dbs[-1]).split("\n")
    elif to == "sqlite":
        db = sqlite3.connect(place.dir / "copy.db")
        result = [r[2] for r in db.execute("pragma table_info(types)")]
        db.close()
    else:
        db = duckdb.connect(str(place.dir / "warehouse.duckdb"))
        result = [r[1] for r in db.execute("describe types").fetchall()]
        db.close()
    assert len(result) == len(shown), (source, to, result)
    return [[*a, b] for a, b in zip(shown, result)]
