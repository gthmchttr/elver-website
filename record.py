#!/usr/bin/env python3
"""Runs every pipeline of the docs and records what the command prints, in content/recorded.

    PATH=<programs>:$PATH ELVER_RECORD_POSTGRES=postgres://... record.py [source ...]

Needs Python's duckdb package and `docker exec` or `psql` for Postgres: ELVER_RECORD_PSQL is the
command that runs psql as a superuser. Each result is compared with the rows that must be there.
"""

import csv
import datetime
import fcntl
import json
import os
import pathlib
import pty
import re
import shlex
import shutil
import sqlite3
import struct
import subprocess
import sys
import tempfile
import termios
from concurrent.futures import ThreadPoolExecutor

import duckdb

import record_failures
import record_types
import scenarios
import settings

HERE = pathlib.Path(__file__).parent
OUT = HERE / "content/recorded"
SERVER = os.environ["ELVER_RECORD_POSTGRES"]
PSQL = shlex.split(os.environ.get("ELVER_RECORD_PSQL", f"psql {SERVER}/postgres"))
START = datetime.datetime(2026, 1, 1)
CUSTOMERS, ORDERS, INVOICES = 1000, 5000, 300


def at(minutes):
    return (START + datetime.timedelta(minutes=minutes)).isoformat(" ") + "+00:00"


def orders(first, last):
    return [(i, 1 + i % CUSTOMERS, f"{i * 11 // 10}.{i * 110 % 100:02}", at(i))
            for i in range(first, last + 1)]


def customers():
    return [(i, f"Customer {i}", f"c{i}@example.com", at(i)) for i in range(1, CUSTOMERS + 1)]


ORDER = ("id", "customer_id", "total", "updated_at")
CUSTOMER = ("id", "name", "email", "updated_at")
ADDED = (ORDERS + 1, 1, "9.99", at(7000))
CHANGED = (20, 21, "0.00", at(7001))
TABLES = """
create table customers(id bigint primary key, name {text} not null, email {text}, updated_at {time} not null);
create table orders(id bigint primary key, customer_id bigint, total decimal(12,2), updated_at {time} not null);
"""


def psql(sql, database="postgres"):
    done = subprocess.run([*PSQL, "-d", database, "-qAtX", "-v", "ON_ERROR_STOP=1"], input=sql,
                          text=True, capture_output=True)
    if done.returncode:
        raise RuntimeError(done.stderr)
    return done.stdout.strip()


def values(rows):
    text = lambda v: "null" if v is None else str(v) if isinstance(v, int) else "'" + v + "'"
    return ",".join("(" + ",".join(map(text, row)) + ")" for row in rows)


CHANGE = [
    f"insert into orders values {values([ADDED])}",
    f"update orders set total = 0, updated_at = '{CHANGED[3]}' where id = 20",
    "delete from orders where id between 101 and 110",
]


PARQUET = {"id": "bigint", "customer_id": "bigint", "total": "decimal(12,2)", "amount": "decimal(12,2)",
           "updated_at": "timestamptz", "day": "date"}


def write_file(path, names, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".parquet":
        made = ", ".join(f"cast({n} as {PARQUET.get(n, 'varchar')}) as {n}" for n in names)
        duckdb.connect().execute(
            f"copy (select {made} from (values {values(rows)}) t({', '.join(names)})) to '{path}' (format parquet)")
        return
    with open(path, "w", newline="") as f:
        if path.suffix == ".csv":
            out = csv.writer(f, lineterminator="\n")
            out.writerow(names)
            out.writerows(rows)
        else:
            for row in rows:
                record = dict(zip(names, row))
                total = record.pop("total", record.pop("amount", None))
                text = json.dumps(record)
                name = "amount" if "amount" in names else "total"
                if total is not None:
                    bare = re.fullmatch(r"[\d.]+", total)
                    text = text[:-1] + f', "{name}": {total if bare else json.dumps(total)}}}'
                f.write(text + "\n")


class Place:
    """A directory and, if needed, databases of one run."""

    def __init__(self, base, name, source, to, folder=None):
        self.name, self.source, self.to = name, source, to
        self.dir = pathlib.Path(folder or tempfile.mkdtemp(dir=base))
        self.dir.mkdir(exist_ok=True)
        self.dbs = []
        self.env = {**os.environ, "TERM": "xterm-256color"}
        self.env.pop("NO_COLOR", None)
        tag = f"rec_{source}_{to}_{name}"
        if source == "postgres":
            self.env["PG_URL"] = self.database(tag, "rec_template")
        if to == "postgres":
            url = self.database(tag + "_to", "template1")
            self.env["TARGET_URL" if source == "postgres" else "PG_URL"] = url
        self.fill()

    def database(self, name, template):
        psql(f"drop database if exists {name} with (force)")
        psql(f"create database {name} template {template}")
        self.dbs.append(name)
        return f"{SERVER}/{name}"

    def fill(self):
        kind, d = self.source, self.dir
        if self.name == "one":
            sale = ("id", "day", "amount")
            write_file(d / f"sales/2026-01.{kind}", sale,
                       [(1, "2026-01-03", "10.50"), (2, "2026-01-09", "7.25"), (3, "2026-01-21", "3.00")])
            write_file(d / f"sales/2026-02.{kind}", sale,
                       [(4, "2026-02-02", "12.00"), (5, "2026-02-17", "8.80")])
        elif kind in scenarios.FILES:
            rows = orders(1, ORDERS)
            if self.name in ("skip", "save"):
                bad = rows[3999]
                rows[3999] = (None, *bad[1:]) if kind == "parquet" else (*bad[:2], "n/a", bad[3])
            write_file(d / f"data/orders/2026-01.{kind}", ORDER, rows)
            write_file(d / f"data/customers/2026-01.{kind}", CUSTOMER, customers())
        elif kind == "sqlite":
            db = sqlite3.connect(d / "app.db")
            db.executescript(TABLES.format(text="text", time="timestamptz"))
            db.executemany("insert into orders values (?,?,?,?)", orders(1, ORDERS))
            db.executemany("insert into customers values (?,?,?,?)", customers())
            db.commit()
            db.close()
        elif kind == "duckdb":
            db = duckdb.connect(str(d / "shop.duckdb"))
            db.execute(TABLES.format(text="varchar", time="timestamptz"))
            db.execute("insert into orders values " + values(orders(1, ORDERS)))
            db.execute("insert into customers values " + values(customers()))
            db.close()
        if self.name == "save" and kind not in scenarios.FILES:
            wrong = "total = 'n/a'" if kind == "sqlite" else "updated_at = 'infinity'"
            self.sql("from", f"update orders set {wrong} where id = 4000")

    def change(self):
        kind, d = self.source, self.dir
        if self.name == "one":
            write_file(d / f"sales/2026-03.{kind}", ("id", "day", "amount"), [(6, "2026-03-05", "20.00")])
        elif kind in scenarios.FILES:
            write_file(d / f"data/orders/2026-02.{kind}", ORDER, [ADDED, CHANGED])
        elif kind == "postgres":
            psql(";".join(CHANGE), self.dbs[0])
        elif kind == "sqlite":
            db = sqlite3.connect(d / "app.db")
            for sql in CHANGE:
                db.execute(sql)
            db.commit()
            db.close()
        else:
            db = duckdb.connect(str(d / "shop.duckdb"))
            for sql in CHANGE:
                db.execute(sql)
            db.close()

    def count(self, table):
        if self.to in scenarios.FILES:
            if self.to == "parquet":
                return duckdb.connect().execute(
                    f"select count(*) from read_parquet('{self.dir}/out/{table}/*.parquet')").fetchone()[0]
            total = 0
            for path in (self.dir / "out" / table).glob("*.*"):
                with open(path, newline="") as f:
                    total += sum(1 for _ in csv.reader(f)) - 1 if self.to == "csv" else sum(1 for _ in f)
            return total
        sql = f"select count(*) from {table}"
        if self.to == "postgres":
            return int(psql(sql, self.dbs[-1]))
        if self.to == "sqlite":
            db = sqlite3.connect(self.dir / "copy.db")
        else:
            db = duckdb.connect(str(self.dir / "warehouse.duckdb"))
        found = db.execute(sql).fetchone()[0]
        db.close()
        return found

    def sql(self, side, text):
        """Runs SQL in the source or the destination, and returns the last row."""
        kind = self.source if side == "from" else self.to
        if kind == "postgres":
            found = psql(text, self.dbs[0 if side == "from" else -1])
            return found.split("|") if found else None
        name = dict(sqlite="app.db", duckdb="shop.duckdb") if side == "from" else dict(sqlite="copy.db", duckdb="warehouse.duckdb")
        db = (sqlite3 if kind == "sqlite" else duckdb).connect(str(self.dir / name[kind]))
        row = None
        for part in filter(str.strip, text.split(";")):
            done = db.execute(part)
            row = done.fetchone() if part.strip().lower().startswith("select") else None
        db.commit()
        db.close()
        return row

    def finish(self):
        """The last steps of a move: the SQL is accepted and both sides hold the same."""
        self.sql("to", scenarios.finish(self.to))
        both = [self.sql(side, scenarios.COMPARE) for side in ("from", "to")]
        a, b = [(int(n), int(m), round(float(t), 2)) for n, m, t in both]
        if a != b or a[0] != ORDERS:
            raise RuntimeError(f"moved {a}, found {b}")

    def close(self):
        for name in self.dbs:
            psql("select pg_drop_replication_slot(slot_name) from pg_replication_slots "
                 f"where database = '{name}' and not active")
            psql(f"drop database {name} with (force)")
        shutil.rmtree(self.dir)

    def show(self, command, env=None, codes=(0,)):
        """What the command shows on a terminal of 104 columns, without color."""
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 104, 0, 0))
        run = subprocess.Popen(shlex.split(command), cwd=self.dir, env={**self.env, **(env or {})},
                               stdin=slave, stdout=slave, stderr=slave)
        os.close(slave)
        out = b""
        try:
            while part := os.read(master, 65536):
                out += part
        except OSError:
            pass
        os.close(master)
        text = out.decode().replace("\r\n", "\n")
        text = re.sub(r"[^\n]*\r\x1b\[2K", "", text)
        text = re.sub(r"\x1b\[[0-9;]*[mK]", "", text).strip("\n")
        if run.wait() not in codes:
            raise RuntimeError(f"{command} ended with {run.returncode}:\n{text}")
        return f"$ {command}\n{text}"


def expected(name):
    """The table to look at, and its rows after the first and the second run."""
    return {
        "all": ("orders", ORDERS, ORDERS - 9), "whole": ("orders", ORDERS, ORDERS - 9),
        "large": ("orders", ORDERS, ORDERS - 9), "move": ("orders", ORDERS, ORDERS), "keep": ("orders", ORDERS, ORDERS + 1),
        "changed": ("orders", ORDERS, ORDERS + 1), "new": ("orders", ORDERS, ORDERS + 1),
        "follow": ("orders", ORDERS, ORDERS - 9), "history": ("orders", ORDERS, ORDERS + 12),
        "files": ("orders", ORDERS, ORDERS + 2), "update": ("orders", ORDERS, ORDERS + 1),
        "one": ("sales", 5, 6), "columns": ("customer_names", CUSTOMERS, CUSTOMERS),
        "skip": ("orders", ORDERS - 1, ORDERS + 1), "save": ("orders", ORDERS - 1, ORDERS - 10),
    }[name]


def record(base, name, source, to):
    file, text = scenarios.pipeline(name, source, to)
    place = Place(base, name, source, to)
    try:
        (place.dir / file).write_text(text + "\n")
        out = {"check": place.show(f"elver check {file}")}
        if source == "postgres":
            wrong = {"PG_URL": place.env["PG_URL"].replace("secret", "wrong")}
            out["bad"] = place.show(f"elver check {file}", wrong, (1, 2))
        else:
            path = re.search(r'path: "?([\w.]+)', text)[1]
            os.rename(place.dir / path, place.dir / "away")
            out["bad"] = place.show(f"elver check {file}", codes=(1, 2))
            os.rename(place.dir / "away", place.dir / path)
        out["preview"] = place.show(f"elver preview {file} --rows 3")
        out["plan"] = place.show(f"elver plan {file}")
        out["run"] = place.show(f"elver run {file}")
        table, first, second = expected(name)
        if name == "whole" and (source, to) not in [("postgres", "sqlite")]:
            schema = {"postgres": "public.", "duckdb": "main."}.get(source, "")
            table = ("" if to == "sqlite" else schema) + table
        if source in scenarios.FILES and name in ("all", "large"):
            second = ORDERS + 2
        if source in scenarios.FILES and name == "save":
            second = ORDERS + 1
        found = [place.count(table)]
        if name == "save":
            out["errors"] = place.show(f"elver errors {file} orders")
            if place.count("orders_errors") != 1 or "4000" not in out["errors"] and source != "parquet":
                raise RuntimeError(f"saved {place.count('orders_errors')} rows: {out['errors']}")
        if name == "move":
            place.finish()
            return out
        place.change()
        out["again"] = place.show(f"elver run {file}")
        found.append(place.count(table))
        out["status"] = place.show(f"elver status {file}")
        if found != [first, second] and not (name == "new" and source == "duckdb"):
            raise RuntimeError(f"{table} has {found} rows, not {[first, second]}")
        return out
    finally:
        place.close()


def record_setting(base, connector, side, s):
    """What the example of a setting gives with and without it."""
    out = {}
    for name, lines in [("without", s["base"]), ("with", s["with"])]:
        place = Place(base, name, "", "")
        try:
            if side == "write":
                db = sqlite3.connect(place.dir / "app.db")
                db.executescript(ORDERS_TO_WRITE)
                db.close()
                text = "from: { sqlite: { path: app.db } }\n" + settings.block(connector, side, lines)
            else:
                text = settings.block(connector, side, lines) + "\nto: { duckdb: { path: w.duckdb } }"
                files = {s["file"]: s["sample"], **s.get("also", {})}
                for file, sample in files.items():
                    path = place.dir / file
                    path.parent.mkdir(parents=True, exist_ok=True)
                    if connector == "sqlite":
                        db = sqlite3.connect(path)
                        db.executescript(sample)
                        db.close()
                        continue
                    if connector == "parquet":
                        duckdb.connect().execute(f"copy ({sample}) to '{path}' (format parquet)")
                        continue
                    before, dots, after = sample.partition("\n...\n")
                    if dots:
                        last = before.split("\n")[-1]
                        before += "".join("\n" + last.replace("1", str(i), 1) for i in range(2, 12001))
                        sample = before + "\n" + after
                    path.write_text(sample.strip("\n") + "\n")
            (place.dir / "orders.yaml").write_text(text + "\nstreams: all\nsettings: { parallelism: 1 }\n")
            if side == "read":
                out[name] = place.show(f"elver {s.get('command', 'preview')} orders.yaml", codes=(0, 1))
            else:
                place.show("elver run orders.yaml")
                look = "ls -R out"
                if s.get("command") != "files":
                    made = next((place.dir / "out/orders").glob("orders-*"))
                    look = f"cat {made.relative_to(place.dir)}"
                out[name] = place.show(look)
        finally:
            place.close()
    return out


ORDERS_TO_WRITE = """
create table orders(id integer primary key, name text, total decimal(12,2));
insert into orders values (1, 'Ann', 2.5), (2, 'Smith, Bob', null);
"""


def check_settings():
    """Every setting that a connector declares must have an example that it accepts."""
    listed = json.loads(subprocess.run(["elver", "connectors", "--json"], capture_output=True, check=True).stdout)
    known = {(c["name"], side, s["name"]) for c in listed["connectors"]
             for side, key in [("read", "source_settings"), ("write", "sink_settings")] for s in c[key]}
    shown = {(c, one, s["name"]) for c, side, s in settings.load()
             for one in (["read", "write"] if side == "both" else [side])}
    if known != shown:
        raise RuntimeError(f"settings without example: {known - shown}, unknown: {shown - known}")


def in_place(base, name, source, to, make, folder=None):
    place = Place(base, name, source, to, folder)
    try:
        return make(place)
    finally:
        place.close()
        if folder:
            shutil.rmtree(folder, ignore_errors=True)


def write(name, found):
    (OUT / f"{name}.json").write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n")
    print(len(found), name)


def main():
    wanted = sys.argv[1:] or [*scenarios.NAMES, "settings", "types", "failures"]
    OUT.mkdir(parents=True, exist_ok=True)
    if "settings" in wanted:
        check_settings()
        shown = [(c, side, s) for c, side, s in settings.load()
                 if "sample" in s or side == "write" and c in scenarios.TEXT]
        with tempfile.TemporaryDirectory() as base, ThreadPoolExecutor(4) as pool:
            runs = [(s["key"], pool.submit(record_setting, base, c, side, s)) for c, side, s in shown]
            found = {key: run.result() for key, run in runs}
        (OUT / "settings.json").write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n")
        print(len(found), "settings")
    psql("drop database if exists rec_template with (force)")
    psql("create database rec_template")
    psql(TABLES.format(text="text", time="timestamptz") + f"""
        create schema billing;
        create table billing.invoices(id bigint primary key, order_id bigint, amount numeric(12,2));
        insert into billing.invoices select i, i, i from generate_series(1, {INVOICES}) i;
        insert into orders values {values(orders(1, ORDERS))};
        insert into customers values {values(customers())};
        """, "rec_template")
    psql("vacuum analyze", "rec_template")
    with tempfile.TemporaryDirectory() as base, ThreadPoolExecutor(4) as pool:
        if "types" in wanted:
            runs = {f"{s}-{t}": pool.submit(in_place, base, "types", s, t, lambda p: record_types.record(p, psql))
                    for s, t in scenarios.pairs()}
            write("types", {key: run.result() for key, run in runs.items()})
        if "failures" in wanted:
            runs = {n: pool.submit(in_place, base, n.replace("-", "_"), s, t, make,
                                   f"/tmp/loads-{n}")
                    for n, s, t, make in record_failures.failures(psql)}
            write("failures", {key: run.result() for key, run in runs.items()})
    jobs = [(n, s, t) for s, t in scenarios.pairs() if s in wanted for n in scenarios.scenarios(s, t)]
    found, failed = {}, 0
    with tempfile.TemporaryDirectory() as base, ThreadPoolExecutor(4) as pool:
        for job, run in [(j, pool.submit(record, base, *j)) for j in jobs]:
            try:
                name, source, to = job
                found.setdefault((source, to), {})[name] = run.result()
            except Exception as e:
                failed += 1
                print("##", *job, "\n" + str(e))
    psql("drop database rec_template with (force)")
    for (source, to), all in found.items():
        (OUT / f"{source}-{to}.json").write_text(json.dumps(all, indent=1, ensure_ascii=False) + "\n")
    print(len(jobs), "runs,", failed, "failed")
    sys.exit(failed > 0)


if __name__ == "__main__":
    main()
