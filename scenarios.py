"""Every combination of source, destination and scenario that the docs can show.

`build.py` writes them into the pages and `record.py` runs them, so a page never shows a pipeline
file that was not run.
"""

import re

NAMES = {
    "arrow": "Arrow files", "avro": "Avro files", "clickhouse": "ClickHouse", "csv": "CSV files", "delta": "Delta Lake", "duckdb": "DuckDB",
    "excel": "Excel files", "iceberg": "Iceberg", "json": "JSON files", "kafka": "Kafka", "lines": "Fixed-width and logfmt", "mysql": "MySQL", "parquet": "Parquet files",
    "postgres": "Postgres", "sqlserver": "SQL Server", "sqlite": "SQLite",
}
SHORT = {name: called.removesuffix(" files") for name, called in NAMES.items()} | {"lines": "Lines"}
FILES = {"arrow", "avro", "csv", "excel", "json", "lines", "parquet"}
SERVERS = {
    "clickhouse": ("CH_URL", "clickhouse://user:password@localhost:8123/shop"),
    "mysql": ("MYSQL_URL", "mysql://user:password@localhost:3306/shop"),
    "postgres": ("PG_URL", "postgres://user:password@localhost:5432/shop"),
    "sqlserver": ("MSSQL_URL", "sqlserver://user:password@localhost:1433/shop"),
}
FOLLOWED = {"delta", "mysql", "postgres", "sqlserver"}  # `read: resume` reads their changes.
STORED = FILES | {"delta"}  # In folders and object stores.
SEPARATE = {"clickhouse", "delta", "iceberg", "kafka"}  # Each table commits on its own: no `together` as a destination.
UNKEYED = {"clickhouse", "delta", "duckdb", "iceberg"}  # Their tables often have no key to tell.
TEXT = {"csv", "json", "lines"}  # Their files are text, and do not say which types they hold.
GUESSED = TEXT | {"excel"}  # Elver works out their types, or takes them from `types`.
TYPED = FILES - GUESSED  # Their files say which types they hold.
NEWER = {"arrow", "avro", "clickhouse", "delta", "excel", "iceberg", "kafka", "lines", "sqlserver"}  # No download yet.


def ending(connector):
    """What the name of one of its files ends in."""
    return {"excel": "xlsx", "lines": "logfmt"}.get(connector, connector)


FROM = {
    **dict.fromkeys(FILES, "{ path: data }"),
    "lines": "{ path: data, format: logfmt }",
    "clickhouse": "{ url: ${CH_URL} }",
    "delta": "{ path: lake }",
    "iceberg": '{ catalog: "http://localhost:8181", allow_http: true, namespace: lake }',
    "kafka": '{ brokers: "localhost:9092", value: json }',
    "mysql": "{ url: ${MYSQL_URL} }", "postgres": "{ url: ${PG_URL} }",
    "sqlserver": "{ url: ${MSSQL_URL} }", "sqlite": "{ path: app.db }", "duckdb": "{ path: shop.duckdb }",
}
TO = {
    **dict.fromkeys(FILES, "{ path: out }"),
    "lines": "{ path: out, format: logfmt }",
    "clickhouse": "{ url: ${CH_URL} }",
    "delta": "{ path: warehouse }",
    "iceberg": '{ catalog: "http://localhost:8181", allow_http: true, namespace: warehouse }',
    "kafka": '{ brokers: "localhost:9092" }',
    "mysql": "{ url: ${MYSQL_URL} }", "postgres": "{ url: ${PG_URL} }",
    "sqlserver": "{ url: ${MSSQL_URL} }", "sqlite": "{ path: copy.db }", "duckdb": "{ path: warehouse.duckdb }",
}

# An example of settings for one table.
OWN = {
    **dict.fromkeys(["arrow", "avro", "parquet"], "from: { nanoseconds: cut }"),
    "csv": 'from: { delimiter: ";" }', "excel": "from: { sheet: Summary }", "json": "from: { sample_rows: 0 }",
    "lines": "from: { duplicate_keys: last }",
    "delta": "from: { key: id }",
    "iceberg": "from: { key: id }",
    "kafka": "from: { value: raw }",
    **dict.fromkeys(["clickhouse", "duckdb", "mysql", "postgres", "sqlite", "sqlserver"], 'from: { where: "total > 100" }'),
}
OWN_TO = {
    **dict.fromkeys(FILES, "to: { partition_by: country }"),
    "clickhouse": "to: { lock_timeout: 60 }",
    "delta": "to: { partition_by: country }",
    "iceberg": "to: { partition_by: month(updated_at) }",
    "kafka": "to: { partitions: 12 }",
    "mysql": "to: { json_type: longtext }", "postgres": "to: { json_type: jsonb }",
    "sqlserver": "to: { lock_timeout: 60 }",
}

# In the order of the menu: how it is called after "Load from Postgres to DuckDB,".
LABELS = {
    "all": "everything each time",
    "changed": "new and changed rows",
    "new": "new rows only",
    "added": "rows added since the last run",
    "follow": "every change, with deletes",
    "history": "the history of every change",
    "files": "only new files",
    "update": "new files, updating by key",
    "one": "many files into one table",
    "keep": "everything, keeping deleted rows",
    "whole": "the whole database",
    "move": "move for good",
    "columns": "a few columns only",
    "rows": "some rows only",
    "large": "one very large table",
    "values": "folders named after values",
    "folders": "a folder for each month",
    "split": "files of a limited size",
    "cloud": "files in S3",
    "skip": "everything but bad rows",
    "save": "everything, with bad rows apart",
}


def label(name, source):
    if name == "history" and source == "sqlserver":
        return "the history of changes"
    return LABELS[name]


def possible(name, source, to):
    from_files, to_files = source in FILES, to in FILES
    if source == "kafka" and name in ("changed", "new", "rows"):
        return False  # A topic has no cursor and no `where`.
    if name == "whole" and source == to == "kafka":
        return False  # The copies would be among all topics.
    if "kafka" in (source, to) and name in ("large", "move"):
        return False
    return {
        "all": True,
        "changed": not from_files and not to_files,
        "new": not from_files,
        "added": source in ("delta", "iceberg", "kafka"),
        "follow": (source in FOLLOWED or source == "kafka") and not to_files,
        "history": source in FOLLOWED or source == "kafka",
        "files": from_files,
        "update": from_files and not to_files,
        "one": from_files,
        "keep": not to_files,
        "whole": not from_files,
        "move": not from_files and not to_files and to not in SEPARATE,
        "columns": True,
        "rows": not from_files and source not in ("delta", "iceberg"),  # No `where` yet.
        "large": not from_files and not to_files,
        "values": from_files,
        "folders": to_files,
        "split": to_files,
        "cloud": source in STORED or to in STORED,
        "skip": source in GUESSED or source == "kafka",
        "save": True,
    }[name]


def scenarios(source, to):
    return [name for name in LABELS if possible(name, source, to)]


def folder(connector, path="data"):
    """The settings that name a folder of files."""
    return [f"path: {path}"] + (["format: logfmt"] if connector == "lines" else [])


def pipeline(name, source, to):
    """The name of the pipeline file, and its text."""
    keyless = source in FILES or source in UNKEYED
    if source == "kafka":  # The key of a message is the key of a row, with `changes`.
        keyless = False
    settings = FROM[source]
    key = ", key: id" if keyless else ""
    if source == "kafka" and name in ("follow", "history", "keep"):
        settings = settings.replace(" }", ", changes: true }")
    file, streams, rest = "orders.yaml", "streams: [orders, customers]", ""

    if name in ("update", "keep", "skip", "save") and source in FILES:
        settings = None
        lines = folder(source)
        if name in ("skip", "save") and source in GUESSED:
            lines.append('types: { orders: { total: "decimal(12,2)" } }')
        else:
            lines.append("key: id")
            key = ""
    if name == "one":
        file, settings, streams = "sales.yaml", None, "streams: [sales]"
        lines = [f'path: "sales/*.{ending(source)}"', "stream: sales"]

    if name == "changed":
        rest = f"settings: {{ read: {{ cursor: updated_at }}, write: merge{key} }}"
    elif name == "new":
        rest = "settings: { read: { cursor: id }, write: append }"
    elif name == "follow":
        rest = "settings: { read: resume, write: merge, together: true }"
    elif name in ("history", "files", "added"):
        rest = "settings: { read: resume, write: append }"
    elif name == "update":
        rest = "settings: { read: resume, write: merge }"
    elif name == "keep":
        rest = f"settings: {{ read: full, write: merge{key} }}"
    elif name == "whole":
        file, streams = "shop.yaml", "streams: all"
        if to not in FILES and to not in SEPARATE:
            rest = "settings: { together: true }"
    elif name == "move":
        file, rest = "move.yaml", "settings: { together: true }"
        if to in ("mysql", "sqlite", "sqlserver"):
            rest = f"settings: {{ write: merge{key}, read: full, together: true }}"
    elif name == "columns":
        streams = (
            "streams:\n  - customers:\n      columns: [id, name]\n      as: customer_names"
        )
        file = "customers.yaml"
    elif name == "rows":
        streams = (
            "streams:\n  - customers\n  - orders:\n      from: { where: \"total > 1000\" }"
        )
    elif name == "values":
        file, settings, streams = "visits.yaml", None, "streams: [visits]"
        lines = folder(source)
    elif name == "large":
        streams, rest = "streams: [orders]", "settings: { profile: large }"
        if source in UNKEYED:
            streams = "streams:\n  - orders: { key: id }"
    elif name == "skip":
        rest = "settings: { max_rejected: 10 }"
    elif name == "save":
        rest = "settings: { errors: true }"

    if source in ("delta", "iceberg") and name in ("changed", "follow", "history", "keep", "large", "save", "move"):
        # A Delta or Iceberg table has no primary key to tell, so `key` is set under the source.
        if name in ("follow", "history", "large", "save") or "write: merge" in rest:
            settings = FROM[source].replace(" }", ", key: id }")
        rest = rest.replace(key, "") if key else rest
        streams = streams.replace("\n  - orders: { key: id }", " [orders]")
    if source == "kafka" and name in ("skip", "save"):
        settings = settings.replace(" }", ', types: { orders: { total: "decimal(12,2)" } } }')
    if source == "kafka":
        rest = rest.replace("settings: { together: true }", "").replace(", together: true", "")
    if to in SEPARATE:
        rest = rest.replace("settings: { together: true }", "").replace(", together: true", "")

    if to == "kafka" and "read:" not in rest:
        # A topic cannot be replaced, so the rows are added to it.
        inside = rest.removeprefix("settings: { ").removesuffix(" }")
        rest = "settings: { " + ", ".join(filter(None, ["read: full, write: append", inside])) + " }"
    if rest.count(":") > 3:
        # One setting on each line is easier to read than a long line.
        inside = re.split(r", (?![^{]*\})", rest.removeprefix("settings: { ").removesuffix(" }"))
        rest = "settings:\n  " + "\n  ".join(inside)
    target = TO[to]
    if source == to and source in SERVERS:
        target = "{ url: ${TARGET_URL} }"
    if source == to == "kafka":
        target = '{ brokers: "localhost:9092", prefix: "copy." }'
    if name == "folders":
        target = "\n    " + "\n    ".join(folder(to, "out") + ["partition_by: month(updated_at)"])
    elif name == "split":
        target = "\n    " + "\n    ".join(folder(to, "out") + ["max_file_rows: 2000"])
    elif name == "cloud":
        if source in STORED:
            settings = (settings or FROM[source]).replace("data", "s3://acme-lake/raw").replace("path: lake", "path: s3://acme-lake/raw")
        if to in STORED:
            target = TO[to].replace("out", "s3://acme-lake/shop").replace("path: warehouse", "path: s3://acme-lake/shop")
        added = "settings: { read: full, write: append }\n" if to == "kafka" else ""
        rest = added + "storage:\n  s3://acme-lake: { region: eu-central-1 }"
    # The settings of a catalog are long, so each gets a line.
    if to == "iceberg":
        target = block(target)
    if settings:
        top = f"from: {{ {source}: {settings} }}"
        if source == "iceberg":
            top = under(source, block(settings)).replace("to:", "from:", 1)
        bottom = under(to, target) if target[0] == "\n" else f"to:   {{ {to}: {target} }}"
    else:
        top = f"from:\n  {source}:\n    " + "\n    ".join(lines)
        bottom = under(to, target) if target[0] == "\n" else f"to: {{ {to}: {target} }}"
    return file, "\n".join(filter(None, [top, bottom, streams, rest]))


def block(settings):
    """One setting on each line, to put under the name of a connector."""
    return "\n    " + "\n    ".join(settings.removeprefix("{ ").removesuffix(" }").split(", "))


def under(to, settings):
    return f"to:\n  {to}:{settings}"


def addresses(source, to):
    """The environment variables of a pipeline, with an example of what each holds."""
    out = {}
    for connector in (source, to):
        if connector in SERVERS:
            name, address = SERVERS[connector]
            if name in out:
                out["TARGET_URL"] = address.replace("/shop", "/copy")
            else:
                out[name] = address
    return out


def finish(to):
    """The SQL that gives moved tables what Elver does not copy."""
    if to == "sqlite":
        return "CREATE INDEX orders_customer ON orders (customer_id);"
    if to in ("mysql", "sqlserver"):
        return ("ALTER TABLE orders ADD FOREIGN KEY (customer_id)\n  REFERENCES customers (id);"
                "\nCREATE INDEX orders_updated ON orders (updated_at);")
    keys = "ALTER TABLE customers ADD PRIMARY KEY (id);\nALTER TABLE orders ADD PRIMARY KEY (id);"
    if to == "duckdb":
        return keys
    return (keys + "\nALTER TABLE orders ADD FOREIGN KEY (customer_id)\n  REFERENCES customers;"
            "\nCREATE INDEX ON orders (customer_id);")


COMPARE = "SELECT count(*), max(id), sum(total) FROM orders;"


def pairs():
    return [(source, to) for source in NAMES for to in NAMES]
