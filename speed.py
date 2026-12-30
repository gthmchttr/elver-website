"""The tables of how fast each connector reads and writes, from content/speed.json."""

import json
import pathlib

DATA = json.loads((pathlib.Path(__file__).parent / "content/speed.json").read_text())
WORDS = {"read": "Reading", "write": "Writing"}
# The connector of fixed-width and logfmt files has numbers for each of the two.
PARTS = {"lines": ["fixed", "logfmt"]}
CALLED = {
    "arrow": "Arrow files", "avro": "Avro files", "clickhouse": "ClickHouse", "csv": "CSV files", "delta": "Delta Lake", "duckdb": "DuckDB", "excel": "Excel files",
    "iceberg": "Iceberg", "json": "JSON files", "kafka": "Kafka", "fixed": "Fixed-width files", "logfmt": "logfmt files", "mysql": "MySQL",
    "parquet": "Parquet files", "postgres": "Postgres", "sqlserver": "SQL Server", "sqlite": "SQLite",
}


def seconds(t):
    return f"{t:.2f} s" if t < 10 else f"{t:.1f} s" if t < 60 else f"{int(t // 60)} min {round(t % 60)} s"


def per_second(n):
    return f"{n / 1e6:.1f} million" if n >= 1e6 else f"{round(n / 1000):,},000"


def group(connector, side, caption):
    """The rows of one connector: Elver and the others on the same side."""
    found = DATA["connectors"][connector]
    tools, rows = found[side], found["rows"]
    slowest = max(m["wall"] for m in tools.values() if "wall" in m)
    out = f'<tbody><tr class="group"><th colspan="5" scope="rowgroup">{caption}</th></tr>'
    for tool in sorted(tools, key=lambda t: tools[t].get("wall", float("inf"))):
        m = tools[tool]
        look = ' class="us"' if tool == "Elver" else ""
        out += f'<tr{look}><th scope="row">{tool}</th>'
        if "wall" not in m:
            out += f'<td colspan="4">{m["stopped"]}</td></tr>'
            continue
        out += (f'<td class="time" style="--part:{100 * m["wall"] / slowest:.0f}%">{seconds(m["wall"])}</td>'
                f'<td>{per_second(rows / m["wall"])}</td><td>{seconds(m["cpu"]) if "cpu" in m else "not measured"}</td>'
                f'<td>{str(format(max(round(m["peak"]), 1), ",")) + " MB" if "peak" in m else "not measured"}</td></tr>')
    return out + "</tbody>"


def table(first, groups):
    head = "".join(f'<th scope="col">{c}</th>' for c in (first, "Time", "Rows per second", "CPU", "Memory"))
    return ('<div class="table numbers" tabindex="0" role="region" aria-label="Table">'
            f"<table><thead><tr>{head}</tr></thead>{''.join(groups)}</table></div>")


def caption(connector):
    rows = DATA["connectors"][connector]["rows"]
    return f"{CALLED[connector]}, {rows:,} rows"


def overview(side):
    """Every connector, one below the other."""
    return table(WORDS[side], [group(name, side, caption(name)) for name in CALLED])


def connector(name):
    """Reading and writing of one connector, for its page."""
    return "".join(table(WORDS[side], [group(part, side, caption(part)) for part in PARTS.get(name, [name])])
                   for side in ("read", "write"))


def show(source, to):
    """Reading from the source, and writing to the destination."""
    return "".join(table(f"{WORDS[side]} {'from' if side == 'read' else 'to'}",
                         [group(part, side, caption(part)) for part in PARTS.get(name, [name])])
                   for name, side in ((source, "read"), (to, "write")))


def tools():
    return ["| Tool | Version | How it was used |", "|---|---|---|"] + [
        f"| {name} | {version} | {how} |" for name, version, how in DATA["tools"]]
