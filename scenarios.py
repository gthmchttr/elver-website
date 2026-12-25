"""Every combination of source, destination and scenario that the docs can show.

`build.py` writes them into the pages and `record.py` runs them, so a page never shows a pipeline
file that was not run.
"""

NAMES = {
    "csv": "CSV files", "duckdb": "DuckDB", "json": "JSON files",
    "postgres": "Postgres", "sqlite": "SQLite",
}
FILES = {"csv", "json"}

FROM = {
    "csv": "{ path: data }", "json": "{ path: data }", "postgres": "{ url: ${PG_URL} }",
    "sqlite": "{ path: app.db }", "duckdb": "{ path: shop.duckdb }",
}
TO = {
    "csv": "{ path: out }", "json": "{ path: out }", "postgres": "{ url: ${PG_URL} }",
    "sqlite": "{ path: copy.db }", "duckdb": "{ path: warehouse.duckdb }",
}

# In the order of the menu: how it is called after "Load from Postgres to DuckDB,".
LABELS = {
    "all": "everything each time",
    "changed": "new and changed rows",
    "new": "new rows only",
    "follow": "every change, with deletes",
    "history": "the history of every change",
    "files": "only new files",
    "update": "new files, updating by key",
    "one": "many files into one table",
    "keep": "everything, keeping deleted rows",
    "whole": "the whole database",
    "columns": "a few columns only",
    "large": "one very large table",
    "skip": "everything but bad rows",
}


def possible(name, source, to):
    from_files, to_files = source in FILES, to in FILES
    return {
        "all": True,
        "changed": not from_files and not to_files,
        "new": not from_files,
        "follow": source == "postgres" and not to_files,
        "history": source == "postgres",
        "files": from_files,
        "update": from_files and not to_files,
        "one": from_files,
        "keep": not to_files,
        "whole": not from_files,
        "columns": True,
        "large": not from_files and not to_files,
        "skip": from_files,
    }[name]


def scenarios(source, to):
    return [name for name in LABELS if possible(name, source, to)]


def pipeline(name, source, to):
    """The name of the pipeline file, and its text."""
    keyless = source in FILES or source == "duckdb"
    settings = FROM[source]
    key = ", key: id" if keyless else ""
    file, streams, rest = "orders.yaml", "streams: [orders, customers]", ""

    if name in ("update", "keep", "skip") and source in FILES:
        settings = None
        lines = ["path: data"]
        if name == "skip":
            lines.append('types: { orders: { total: "decimal(12,2)" } }')
        else:
            lines.append("key: id")
            key = ""
    if name == "one":
        file, settings, streams = "sales.yaml", None, "streams: [sales]"
        lines = [f'path: "sales/*.{source}"', "stream: sales"]

    if name == "changed":
        rest = f"defaults: {{ read: {{ cursor: updated_at }}, write: merge{key} }}"
    elif name == "new":
        rest = "defaults: { read: { cursor: id }, write: append }"
    elif name == "follow":
        rest = "defaults: { read: resume, write: merge }\noptions:  { together: true }"
    elif name == "history" or name == "files":
        rest = "defaults: { read: resume, write: append }"
    elif name == "update":
        rest = "defaults: { read: resume, write: merge }"
    elif name == "keep":
        rest = f"defaults: {{ read: full, write: merge{key} }}"
    elif name == "whole":
        file, streams = "shop.yaml", "streams: all"
        if source == "postgres" and to == "sqlite":
            streams = (
                "streams:\n  - customers\n  - orders\n"
                "  - billing.invoices: { as: billing_invoices }"
            )
        if to not in FILES:
            rest = "options: { together: true }"
    elif name == "columns":
        streams = (
            "streams:\n  - customers:\n      columns: [id, name]\n      as: customer_names"
        )
        file = "customers.yaml"
    elif name == "large":
        streams, rest = "streams: [orders]", "options: { profile: large }"
        if source == "duckdb":
            streams = "streams:\n  - orders: { key: id }"
    elif name == "skip":
        rest = "defaults: { max_rejected: 10 }"

    target = TO[to]
    if source == to == "postgres":
        target = "{ url: ${TARGET_URL} }"
    if settings:
        top = f"from: {{ {source}: {settings} }}"
        bottom = f"to:   {{ {to}: {target} }}"
    else:
        top = f"from:\n  {source}:\n    " + "\n    ".join(lines)
        bottom = f"to: {{ {to}: {target} }}"
    return file, "\n".join(filter(None, [top, bottom, streams, rest]))


def pairs():
    return [(source, to) for source in NAMES for to in NAMES]
