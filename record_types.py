"""Loads one table with a column of every type and records what each destination makes of it."""

import csv
import datetime
import decimal
import json
import re
import sqlite3
import struct

import duckdb

import record_files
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
    "mysql": [
        ("tinyint(1)", "1"), ("tinyint", "7"), ("smallint", "7"), ("int", "42"), ("int unsigned", "42"),
        ("bigint", "9007199254740993"), ("bigint unsigned", "42"), ("float", "1.5"), ("double", "0.1"),
        ("decimal(12,2)", "2.50"), ("decimal(60,3)", "123.456"), ("varchar(20)", "'Ann'"), ("text", "'Ann'"),
        ("enum('happy','sad')", "'happy'"), ("set('a','b')", "'a,b'"), ("varbinary(20)", "x'00ff'"),
        ("blob", "x'00ff'"), ("date", "'2026-01-31'"), ("time", "'10:30:00'"),
        ("datetime", "'2026-01-31 10:30:00'"), ("timestamp", "'2026-01-31 10:30:00'"), ("year", "2026"),
        ("json", "'{\"a\": 1}'"), ("point", "point(1, 2)"),
    ],
    "clickhouse": [
        ("Bool", "true"), ("Int8", "7"), ("Int32", "42"), ("Int64", "9007199254740993"), ("UInt64", "42"),
        ("Int128", "42"), ("Float32", "1.5"), ("Float64", "0.1"), ("Decimal(12,2)", "'2.50'"),
        ("Decimal(60,3)", "'123.456'"), ("String", "'Ann'"), ("FixedString(3)", "'Ann'"),
        ("LowCardinality(String)", "'Ann'"), ("Enum8('happy' = 1, 'sad' = 2)", "'happy'"), ("IPv4", "'10.0.0.1'"),
        ("Date", "'2026-01-31'"), ("Time64(6)", "'10:30:00'"), ("DateTime", "'2026-01-31 10:30:00'"),
        ("DateTime64(6, 'UTC')", "'2026-01-31 10:30:00'"), ("UUID", "'3f8a1c2e-0b5d-4e6f-9a7b-1c2d3e4f5a6b'"),
        ("Array(Int32)", "[1, 2]"), ("Map(String, Int32)", "map('a', 1)"), ("Tuple(a Int32)", "tuple(1)"),
        ("JSON", """'{"a": 1}'"""),
    ],
    "sqlserver": [
        ("bit", "1"), ("tinyint", "7"), ("smallint", "7"), ("int", "42"), ("bigint", "9007199254740993"),
        ("real", "1.5"), ("float", "0.1"), ("decimal(12,2)", "2.50"), ("money", "2.50"),
        ("char(3)", "'Ann'"), ("varchar(20)", "'Ann'"), ("nvarchar(20)", "'Ann'"), ("xml", "'<a/>'"),
        ("varbinary(20)", "0x00ff"), ("date", "'2026-01-31'"), ("time", "'10:30:00'"),
        ("datetime", "'2026-01-31 10:30:00'"), ("datetime2", "'2026-01-31 10:30:00'"),
        ("datetimeoffset", "'2026-01-31 10:30:00+00:00'"),
        ("uniqueidentifier", "'3f8a1c2e-0b5d-4e6f-9a7b-1c2d3e4f5a6b'"), ("json", "'{\"a\": 1}'"),
        ("geometry", "geometry::Point(1, 2, 0)"), ("hierarchyid", "'/1/'"),
        ("sql_variant", "cast(1 as sql_variant)"),
    ],
    "parquet": [
        ("boolean", "true"), ("int8", "7::tinyint"), ("int32", "42::integer"), ("int64", "9007199254740993"),
        ("uint64", "42::ubigint"), ("float", "1.5::float"), ("double", "0.1::double"),
        ("decimal(12,2)", "2.50::decimal(12,2)"), ("string", "'Ann'"), ("binary", r"'\x00\xFF'::blob"),
        ("date", "'2026-01-31'::date"), ("time", "'10:30:00'::time"),
        ("timestamp", "'2026-01-31 10:30:00'::timestamp"),
        ("timestamp (UTC)", "'2026-01-31 10:30:00+00'::timestamptz"),
        ("uuid", "'3f8a1c2e-0b5d-4e6f-9a7b-1c2d3e4f5a6b'::uuid"), ("json", "'{\"a\": 1}'::json"),
        ("list", "[1, 2]"), ("struct", "{'a': 1}"), ("map", "map {'a': 1}"),
        ("interval", "'1 day 2 hours'::interval"),
    ],
    "arrow": [
        ("bool", "true"), ("int8", "7"), ("int32", "42"), ("int64", "9007199254740993"), ("uint64", "42"),
        ("float", "1.5"), ("double", "0.1"), ("decimal128(12,2)", "2.50"), ("decimal256(60,3)", "123.456"),
        ("string", "Ann"), ("dictionary", "happy"), ("binary", r"\x00ff"), ("date32", "2026-01-31"),
        ("time64[us]", "10:30:00"), ("timestamp[us]", "2026-01-31 10:30:00"),
        ("timestamp[us, UTC]", "2026-01-31 10:30:00+00"), ("uuid", "3f8a1c2e-0b5d-4e6f-9a7b-1c2d3e4f5a6b"),
        ("json", '{"a": 1}'), ("list", "[1, 2]"), ("struct", "{'a': 1}"), ("map", "{'a': 1}"),
        ("duration[s]", "93600"),
    ],
    "avro": [
        ("boolean", "true"), ("int", "42"), ("long", "9007199254740993"), ("float", "1.5"), ("double", "0.1"),
        ("decimal(12,2)", "2.50"), ("decimal(60,3)", "123.456"), ("string", "Ann"), ("enum", "happy"),
        ("bytes", r"\x00ff"), ("date", "2026-01-31"), ("time-micros", "10:30:00"),
        ("local-timestamp-micros", "2026-01-31 10:30:00"), ("timestamp-micros", "2026-01-31 10:30:00+00"),
        ("uuid", "3f8a1c2e-0b5d-4e6f-9a7b-1c2d3e4f5a6b"), ("array", "[1, 2]"), ("record", "{'a': 1}"),
        ("map", "{'a': 1}"), ("union of int and string", "42"), ("duration", "1 day 2 hours"),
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


# A cell of a sheet, its value as it is shown, what is in the cell, and the type that is set, if any.
CELLS = [
    ("true/false", "true", True, None), ("number", "42", 42, None), ("number", "0.1", 0.1, None),
    ("number", "9007199254740992", 9007199254740992, None), ("text", "Ann", "Ann", None),
    ("text", "007", "007", None), ("text", "123.456", "123.456", None), ("date", "2026-01-31", datetime.date(2026, 1, 31), None),
    ("date and time", "2026-01-31 10:30:00", datetime.datetime(2026, 1, 31, 10, 30), None),
    ("time", "10:30:00", datetime.time(10, 30), None),
    ("duration", "49:30:00", datetime.timedelta(hours=49, minutes=30), None),
    ("number, set to decimal(12,2)", "2.50", 2.5, "decimal(12,2)"),
    ("text, set to numeric", "123.456", "123.456", "numeric"),
    ("text, set to uuid", "3f8a1c2e-0b5d-4e6f-9a7b-1c2d3e4f5a6b", "3f8a1c2e-0b5d-4e6f-9a7b-1c2d3e4f5a6b", "uuid"),
    ("text, set to json", '{"a": 1}', '{"a": 1}', "json"),
    ("date and time, set to timestamptz", "2026-01-31 10:30:00", datetime.datetime(2026, 1, 31, 10, 30), "timestamptz"),
]


def arrow_column(name, value):
    import pyarrow as pa

    moment = datetime.datetime(2026, 1, 31, 10, 30)
    plain = {
        "bool": (pa.bool_(), True), "int8": (pa.int8(), 7), "int32": (pa.int32(), 42),
        "int64": (pa.int64(), 9007199254740993), "uint64": (pa.uint64(), 42),
        "float": (pa.float32(), 1.5), "double": (pa.float64(), 0.1),
        "decimal128(12,2)": (pa.decimal128(12, 2), decimal.Decimal("2.50")),
        "decimal256(60,3)": (pa.decimal256(60, 3), decimal.Decimal("123.456")),
        "string": (pa.string(), "Ann"), "binary": (pa.binary(), b"\x00\xff"),
        "date32": (pa.date32(), moment.date()), "time64[us]": (pa.time64("us"), moment.time()),
        "timestamp[us]": (pa.timestamp("us"), moment),
        "timestamp[us, UTC]": (pa.timestamp("us", "UTC"), moment.replace(tzinfo=datetime.timezone.utc)),
        "list": (pa.list_(pa.int32()), [1, 2]), "struct": (pa.struct([("a", pa.int32())]), {"a": 1}),
        "map": (pa.map_(pa.string(), pa.int32()), [("a", 1)]), "duration[s]": (pa.duration("s"), 93600),
    }
    if name == "dictionary":
        return pa.array(["happy"]).dictionary_encode()
    if name == "uuid":
        return pa.ExtensionArray.from_storage(pa.uuid(), pa.array([bytes.fromhex(value.replace("-", ""))], pa.binary(16)))
    if name == "json":
        return pa.ExtensionArray.from_storage(pa.json_(), pa.array([value]))
    kind, made = plain[name]
    return pa.array([made], kind)


def avro_field(at, name, value):
    """The schema of a type, and the value as it is stored."""
    logical = lambda kind, logical, **more: {"type": kind, "logicalType": logical, **more}
    micros = 1_769_855_400_000_000  # 2026-01-31 10:30:00 UTC
    decimals = lambda p, s: logical("bytes", "decimal", precision=p, scale=s)
    return {
        "boolean": ("boolean", True), "int": ("int", 42), "long": ("long", 9007199254740993),
        "float": ("float", 1.5), "double": ("double", 0.1), "decimal(12,2)": (decimals(12, 2), 250),
        "decimal(60,3)": (decimals(60, 3), 123456), "string": ("string", "Ann"),
        "enum": ({"type": "enum", "name": f"e{at}", "symbols": ["happy", "sad"]}, "happy"),
        "bytes": ("bytes", b"\x00\xff"), "date": (logical("int", "date"), 20484),
        "time-micros": (logical("long", "time-micros"), 37_800_000_000),
        "local-timestamp-micros": (logical("long", "local-timestamp-micros"), micros),
        "timestamp-micros": (logical("long", "timestamp-micros"), micros),
        "uuid": (logical("string", "uuid"), value),
        "array": ({"type": "array", "items": "int"}, [1, 2]),
        "record": ({"type": "record", "name": f"r{at}", "fields": [{"name": "a", "type": "int"}]}, {"a": 1}),
        "map": ({"type": "map", "values": "int"}, {"a": 1}), "union of int and string": (["int", "string"], 42),
        "duration": (logical("fixed", "duration", name=f"d{at}", size=12),
                     struct.pack("<III", 0, 1, 7_200_000)),
    }[name]


def avro_types(path):
    """The type of each column, as the schema of the file says it."""
    out = []
    for field in record_files.avro_read(path)[0]["fields"]:
        kind = field["type"]
        if isinstance(kind, list):
            kind = next(k for k in kind if k != "null")
        kind = kind if isinstance(kind, dict) else {"type": kind}
        name = kind.get("logicalType", kind["type"])
        if name == "decimal":
            name = f"decimal({kind['precision']},{kind['scale']})"
        mark = kind.get("elver.type") or field.get("elver.type")
        out.append(f"{name}, marked {mark}" if mark else name)
    return out


def arrow_types(path):
    words = []
    for kind in record_files.arrow_read(path).schema.types:
        word = str(kind)
        word = re.sub(r"extension<arrow\.(\w+)[^>]*>+", r"\1", word)
        words.append(word.replace(", ", ",").replace(",tz=", ", ").removesuffix("[day]"))
    return words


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


def parquet_types(path):
    """The type of each column, in the words of the table above."""
    rows = duckdb.connect().execute(
        f"select type, converted_type, logical_type from parquet_schema('{path}') where num_children is null").fetchall()
    out = []
    for physical, converted, logical in rows:
        known, logical = converted or "", logical or ""
        if size := re.search(r"scale=(\d+), precision=(\d+)", logical):
            out.append(f"decimal({size[2]},{size[1]})")
        elif number := re.fullmatch(r"(U?)INT_(\d+)", known):
            out.append(f"{number[1].lower()}int{number[2]}")
        elif known == "UTF8" or logical.startswith("String"):
            out.append("string")
        elif logical.startswith(("Uuid", "UUID", "Json", "Date", "Time(")) or known in ("JSON", "DATE", "INTERVAL"):
            out.append((known or logical.split("Type")[0]).lower())
        elif logical.startswith("TimestampType"):
            out.append("timestamp (UTC)" if "isAdjustedToUTC=1" in logical else "timestamp")
        elif logical.startswith("TimeType"):
            out.append("time")
        else:
            out.append({"BYTE_ARRAY": "binary"}.get(physical, physical.lower()))
    return out


def delta_types(folder):
    """The type of each column, as the log of the table says it."""
    for line in (folder / "_delta_log/00000000000000000000.json").read_text().splitlines():
        if "metaData" in (action := json.loads(line)):
            fields = json.loads(action["metaData"]["schemaString"])["fields"]
            word = lambda t: t if isinstance(t, str) else t["type"]
            return [word(f["type"]) + (f", marked {mark}" if (mark := f["metadata"].get("elver.type")) else "")
                    for f in fields]
    raise ValueError(f"{folder} has no columns")


def record(place, psql, mysql, mssql, clickhouse, delta, kafka, iceberg):
    """[source type or value, example, result] for each type."""
    source, to = place.source, place.to
    if source in ("arrow", "avro"):
        types = DB[source]
        path = place.dir / f"types.{source}"
        if source == "arrow":
            import pyarrow as pa

            record_files.arrow_write(path, pa.table({f"c{i}": arrow_column(*t) for i, t in enumerate(types)}))
        else:
            fields, row = [], []
            for i, (name, value) in enumerate(types):
                schema, made = avro_field(i, name, value)
                fields.append((f"c{i}", schema))
                row.append(made)
            record_files.avro_write(path, fields, [row])
        shown = types
        settings = f"{{ path: types.{source} }}"
    elif source == "kafka":
        value = "{" + ", ".join(f'"c{i}": {v if v in BARE else json.dumps(v)}' for i, (v, _) in enumerate(FILE)) + "}"
        kafka("make", place.prefix, compacted=False, topics={"types": [[None, value]]})
        types = {f"c{i}": t for i, (_, t) in enumerate(FILE) if t}
        settings = f'{{ brokers: "localhost:9092", value: json, types: {json.dumps(types)} }}'
        shown = [(v if v in BARE else json.dumps(v), t or "") for v, t in FILE]
    elif source == "delta":
        shown = json.loads(delta("types", place.dir / "lake"))
        settings = "{ path: lake/types }"
    elif source == "iceberg":
        shown = json.loads(iceberg("types"))
        settings = scenarios.FROM[source]
    elif source == "excel":
        record_files.excel_write(place.dir / "types.xlsx", [("Sheet1", [
            [f"c{i}" for i in range(len(CELLS))], [cell for _, _, cell, _ in CELLS]])])
        types = {f"c{i}": t for i, (*_, t) in enumerate(CELLS) if t}
        settings = f"{{ path: types.xlsx, types: {json.dumps(types)} }}"
        shown = [(kind, value) for kind, value, *_ in CELLS]
    elif source in DB:
        types = DB[source]
        made = "create table types(" + ",".join(f"c{i} {t}" for i, (t, _) in enumerate(types)) + ");"
        made += "insert into types values(" + ",".join(v for _, v in types) + ")"
        if source == "parquet":
            made = ", ".join(f"{v} as c{i}" for i, (_, v) in enumerate(types))
            duckdb.connect().execute(f"copy (select {made}) to '{place.dir}/types.parquet' (format parquet)")
        elif source == "postgres":
            psql("create type mood as enum ('happy', 'sad');" + made, place.dbs[0][1])
        elif source == "mysql":
            mysql(made, place.dbs[0][1])
        elif source == "clickhouse":
            clickhouse("set enable_time_time64_type = 1;" + made.replace(");insert", ") engine = MergeTree order by tuple();insert"),
                       place.dbs[0][1])
        elif source == "sqlserver":
            mssql(made, place.dbs[0][1])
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
        if source == "parquet":
            settings = "{ path: types.parquet }"
            shown = [(t, re.sub(r"::[^:]*$", "", v).strip("'")) for t, v in types]
    else:
        path = place.dir / f"types.{source}"
        if source == "csv":
            with open(path, "w", newline="") as f:
                out = csv.writer(f)
                out.writerow([f"c{i}" for i in range(len(FILE))])
                out.writerow([v for v, _ in FILE])
        elif source == "lines":
            path = place.dir / "types.logfmt"
            path.write_text(record_files.logfmt_line([f"c{i}" for i in range(len(FILE))], [v for v, _ in FILE]) + "\n")
        else:
            path.write_text("{" + ", ".join(
                f'"c{i}": {v if v in BARE else json.dumps(v)}' for i, (v, _) in enumerate(FILE)) + "}\n")
        types = {f"c{i}": t for i, (_, t) in enumerate(FILE) if t}
        settings = f"{{ path: {path.name}, types: {json.dumps(types)} }}"
        shown = [(v if source in ("csv", "lines") or v in BARE else json.dumps(v), t or "") for v, t in FILE]
    target = scenarios.TO[to] if source != to or source not in scenarios.SERVERS else "{ url: ${TARGET_URL} }"
    if to in scenarios.FILES:
        target = f'{{ path: "{{stream}}-out.{scenarios.ending(to)}" }}'
    if source == to == "kafka":
        target = '{ brokers: "localhost:9092", prefix: "copy." }'
    more = "settings: { read: full, write: append }\n" if to == "kafka" else ""
    (place.dir / "types.yaml").write_text(place.on_disk(
        f"from: {{ {source}: {settings} }}\nto: {{ {to}: {target} }}\nstreams: [types]\n{more}"))
    place.show("elver run types.yaml")
    if to == "kafka":
        copy = "copy." if source == "kafka" else ""
        [value] = json.loads(kafka("values", place.prefix + copy, topic="types"))
        row = json.loads(value, parse_float=Number)
        result = [text(row[f"c{i}"]) for i in range(len(shown))]
    elif to == "iceberg":
        result = json.loads(iceberg("columns", table="warehouse.types"))
    elif to == "delta":
        result = delta_types(place.dir / "warehouse/types")
    elif to == "csv":
        with open(place.dir / "types-out.csv", newline="") as f:
            result = list(csv.reader(f))[1]
    elif to == "json":
        row = json.loads((place.dir / "types-out.json").read_text(), parse_float=Number)
        result = [text(row[f"c{i}"]) for i in range(len(shown))]
    elif to == "lines":
        row = record_files.logfmt_read((place.dir / "types-out.logfmt").read_text())
        result = [row[f"c{i}"] for i in range(len(shown))]
    elif to == "parquet":
        result = parquet_types(place.dir / "types-out.parquet")
    elif to == "arrow":
        result = arrow_types(place.dir / "types-out.arrow")
    elif to == "avro":
        result = avro_types(place.dir / "types-out.avro")
    elif to == "excel":
        result = [kind for kind, _ in record_files.excel_read(place.dir / "types-out.xlsx")[1]]
    elif to == "postgres":
        result = psql("select format_type(atttypid, atttypmod) from pg_attribute where attrelid = "
                      "'types'::regclass and attnum > 0 order by attnum", place.dbs[-1][1]).split("\n")
    elif to == "clickhouse":
        result = clickhouse("select type || if(comment like 'elver:%', ', marked ' || comment, '') from system.columns "
                            "where database = currentDatabase() and table = 'types' order by position",
                            place.dbs[-1][1]).replace("\\'", "'").split("\n")
    elif to == "mysql":
        result = mysql("select column_type from information_schema.columns where table_schema = database() "
                       "and table_name = 'types' and column_name <> '_elver_row' order by ordinal_position",
                       place.dbs[-1][1]).split("\n")
    elif to == "sqlserver":
        result = mssql(
            "select t.name + case when t.name = 'decimal' then concat('(', c.precision, ',', c.scale, ')') "
            "when t.name in ('nvarchar', 'varchar', 'varbinary') then concat('(', case when c.max_length = -1 "
            "then 'max' when t.name = 'nvarchar' then cast(c.max_length / 2 as varchar(9)) "
            "else cast(c.max_length as varchar(9)) end, ')') "
            "when t.name in ('time', 'datetime2', 'datetimeoffset') then concat('(', c.scale, ')') else '' end "
            "from sys.columns c join sys.types t on t.user_type_id = c.user_type_id "
            "where c.object_id = object_id('dbo.types') and c.name <> '_elver_row' order by c.column_id",
            place.dbs[-1][1]).split("\n")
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
