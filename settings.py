"""The example of every connector setting, from content/settings."""

import pathlib
import tomllib

import scenarios

HERE = pathlib.Path(__file__).parent


def load():
    """(connector, side, setting) for each; `side` is read, write or both."""
    for path in sorted((HERE / "content/settings").glob("*.toml")):
        for side, settings in tomllib.loads(path.read_text()).items():
            for setting in settings:
                yield path.stem, side, complete(path.stem, side, setting)


def complete(connector, side, setting):
    s = dict(setting)
    if side == "read" and "sample" in s:
        s.setdefault("file", f"data/orders.{scenarios.ending(connector)}")
        s["sample"] = s["sample"].strip("\n")
    if connector == "delta":
        s.setdefault("base", "path: lake" if side == "read" else "path: warehouse")
    elif connector == "iceberg":
        s.setdefault("base", "catalog: https://catalog.example.com/api/catalog")
    elif connector in scenarios.FILES:
        s.setdefault("base", f"path: {s.get('file')}" if side == "read" else "path: out")
    elif connector == "kafka":
        s.setdefault("base", "brokers: kafka1:9092")
    elif connector == "sqlite":
        s.setdefault("base", "path: app.db" if side == "read" else "path: copy.db")
    elif connector == "duckdb":
        s.setdefault("base", "path: warehouse.duckdb")
    else:
        s.setdefault("base", "url: ${%s}" % scenarios.SERVERS[connector][0])
        if s["name"] in ("url", "host", "port", "database", "user", "password"):
            s["base"] = ""
    # An example may replace a line of the base.
    names = {line.split(":")[0] for line in s["example"].split("\n")}
    kept = [line for line in s["base"].split("\n") if line and line.split(":")[0] not in names]
    s["with"] = "\n".join(kept + [s["example"]])
    s["key"] = f"{connector}.{side}.{s['name']}"
    return s


def block(connector, side, lines):
    """The part of a pipeline file with these settings."""
    top = "to" if side == "write" else "from"
    return f"{top}:\n  {connector}:\n" + "\n".join("    " + line for line in lines.split("\n"))
