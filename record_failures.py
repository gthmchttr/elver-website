"""Makes things go wrong on purpose and records what Elver says, for the page about failures."""

import os
import pathlib
import shutil
import sqlite3
import subprocess

import duckdb

PG = "from: { postgres: { url: ${PG_URL} } }\n"
LITE = "from: { sqlite: { path: app.db } }\n"
DUCK = "from: { duckdb: { path: shop.duckdb } }\n"
CSV = "from: { csv: { path: data } }\n"
TO = "to: { duckdb: { path: warehouse.duckdb } }\n"
OUT = "to: { csv: { path: out } }\n"


def failures(psql):
    """(name, source, destination, function that makes it happen and returns what to show)."""
    def simple(name, source, text, command="elver plan orders.yaml", to="duckdb", env=None):
        def make(place):
            (place.dir / "orders.yaml").write_text(text)
            return place.show(command, env, (1, 2))
        return name, source, to, make

    def missing(place):
        only = place.dir / "bin"
        only.mkdir()
        shutil.copy(shutil.which("elver"), only)
        (place.dir / "orders.yaml").write_text(LITE + TO + "streams: [orders]\n")
        return place.show("elver check orders.yaml", {"PATH": f"{only}:/usr/bin:/bin"}, (1, 2))

    def twice(change, text, command="elver run orders.yaml"):
        def make(place):
            (place.dir / "orders.yaml").write_text(text)
            place.show("elver run orders.yaml")
            change(place)
            return place.show(command, codes=(1, 2))
        return make

    def changed_file(place):
        with open(place.dir / "data/orders/2026-01.csv", "a") as f:
            f.write("5001,1,9.99,2026-01-05 00:00:00+00:00\n")

    def no_key(place):
        psql("create table events(id bigint, note text)", place.dbs[0][1])
        (place.dir / "orders.yaml").write_text(PG + TO + "streams: [events]\nsettings: { read: resume, write: merge }\n")
        return place.show("elver plan orders.yaml", codes=(1, 2))

    def no_key_known(place):
        db = duckdb.connect(str(place.dir / "shop.duckdb"))
        db.execute("create table events(id bigint, note text)")
        db.close()
        (place.dir / "orders.yaml").write_text(DUCK + TO + "streams: [events]\nsettings: { read: full, write: merge }\n")
        return place.show("elver plan orders.yaml", codes=(1, 2))

    def in_use(place):
        (place.dir / "orders.yaml").write_text(CSV + TO + "streams: [orders]\n")
        code = "import duckdb,sys;c=duckdb.connect('warehouse.duckdb');print('open',flush=True);sys.stdin.read()"
        import sys
        other = subprocess.Popen([sys.executable, "-c", code], cwd=place.dir, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        other.stdout.readline()
        try:
            return place.show("elver check orders.yaml", codes=(1, 2))
        finally:
            other.communicate()

    def referenced(place):
        psql("create table customers(id bigint primary key, name text, email text, updated_at timestamptz);"
             "insert into customers values(1, 'Ann', 'ann@example.com', now());"
             "create table visits(customer_id bigint references customers);"
             "insert into visits values(1)", place.dbs[-1][1])
        (place.dir / "orders.yaml").write_text(
            "from: { csv: { path: data } }\nto: { postgres: { url: ${PG_URL} } }\nstreams: [customers]\n")
        return place.show("elver run orders.yaml", codes=(1, 2))

    def bad_value(place):
        path = place.dir / "data/orders/2026-01.csv"
        path.write_text(path.read_text().replace("\n4000,1,4400.00,", "\n4000,1,n/a,"))
        (place.dir / "orders.yaml").write_text(
            'from:\n  csv:\n    path: data\n    types: { orders: { total: "decimal(12,2)" } }\n' + TO + "streams: [orders]\n")
        return place.show("elver run orders.yaml", codes=(1, 2))

    def semicolons(place):
        path = place.dir / "data/orders/2026-01.csv"
        path.write_text(path.read_text().replace(",", ";"))
        (place.dir / "orders.yaml").write_text(CSV + TO + "streams: [orders]\n")
        return place.show("elver plan orders.yaml", codes=(1, 2))

    def renamed(place):
        text = LITE + TO + "streams: [orders]\nsettings: { read: { cursor: id }, write: append }\n"
        (place.dir / "orders.yaml").write_text(text)
        place.show("elver run orders.yaml")
        os.rename(place.dir / "orders.yaml", place.dir / "sales.yaml")
        return place.show("elver run sales.yaml", codes=(1, 2))

    following = PG + TO + "streams: [orders]\nsettings: { read: resume, write: merge }\n"
    refused = {"PG_URL": "postgres://postgres:secret@localhost:6432/shop"}
    return [
        simple("refused", "postgres", PG + TO + "streams: [orders]\n", "elver check orders.yaml", env=refused),
        simple("password", "postgres", PG + TO + "streams: [orders]\n", "elver check orders.yaml",
               env={"PG_URL": os.environ["ELVER_RECORD_POSTGRES"].replace("secret", "wrong") + "/postgres"}),
        simple("variable", "sqlite", 'from: { postgres: { url: ${PG_URI} } }\n' + TO + "streams: [orders]\n", "elver check orders.yaml"),
        ("connector", "sqlite", "duckdb", missing),
        simple("stream", "sqlite", LITE + TO + "streams: [ordres]\n"),
        ("key", "duckdb", "duckdb", no_key_known),
        simple("resume", "sqlite", LITE + TO + "streams: [orders]\nsettings: { read: resume, write: merge }\n"),
        simple("merge", "sqlite", LITE + OUT + "streams: [orders]\nsettings: { read: full, write: merge }\n", to="csv"),
        ("changed-file", "csv", "duckdb",
         twice(changed_file, CSV + TO + "streams: [orders]\nsettings: { read: resume, write: append }\n")),
        ("no-key", "postgres", "duckdb", no_key),
        ("truncate", "postgres", "duckdb", twice(lambda p: psql("truncate orders", p.dbs[0][1]), following)),
        ("in-use", "csv", "duckdb", in_use),
        ("referenced", "csv", "postgres", referenced),
        ("bad-value", "csv", "duckdb", bad_value),
        ("semicolons", "csv", "duckdb", semicolons),
        ("renamed", "sqlite", "duckdb", renamed),
        simple("where", "sqlite", LITE + TO + "streams:\n  - orders:\n      from: { where: \"state = 'paid'\" }\n",
               "elver check orders.yaml"),
    ]
