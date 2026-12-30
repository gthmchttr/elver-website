#!/usr/bin/env python3
"""Runs every pipeline of the docs and records what the command prints, in content/recorded.

    PATH=<programs>:$PATH ELVER_RECORD_POSTGRES=postgres://... ELVER_RECORD_MYSQL=mysql://... \\
        ELVER_RECORD_CLICKHOUSE=clickhouse://... \\
        ELVER_RECORD_S3=http://... ELVER_RECORD_S3_KEYS=id:secret record.py [source ...]

ELVER_RECORD_DELTA_PYTHON is a Python with deltalake and pyarrow, for record_delta.py.
ELVER_RECORD_ICEBERG is the address of an Iceberg REST catalog that keeps its files on this machine,
and ELVER_RECORD_ICEBERG_PYTHON a Python with pyiceberg and pyarrow, for record_iceberg.py. Both are
`http://localhost:8181` and this Python if left out.
ELVER_RECORD_KAFKA is the address of a Kafka broker, and ELVER_RECORD_KAFKA_PYTHON a Python with
confluent-kafka, for record_kafka.py.

Needs Python's packages duckdb, botocore and pyarrow, and the programs psql and mysql: ELVER_RECORD_PSQL and
ELVER_RECORD_MYSQL_CLI are the commands that run them as an administrator, for example through
`docker exec`. S3 is a server on this machine, such as RustFS. Each result is compared with the rows
that must be there.

Pairs are chosen by their source. `with:arrow,avro` keeps those with one of these connectors.
"""

import csv
import datetime
import fcntl
import itertools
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
import threading
from concurrent.futures import ThreadPoolExecutor

import botocore.session
import duckdb

import record_failures
import record_files
import record_output
import record_types
import scenarios
import settings

HERE = pathlib.Path(__file__).parent
OUT = HERE / "content/recorded"
SERVER = os.environ["ELVER_RECORD_POSTGRES"]
PSQL = shlex.split(os.environ.get("ELVER_RECORD_PSQL", f"psql {SERVER}/postgres"))
MYSQL = os.environ["ELVER_RECORD_MYSQL"]
MYSQL_CLI = shlex.split(os.environ.get("ELVER_RECORD_MYSQL_CLI", "mysql"))
S3, S3_KEYS = os.environ["ELVER_RECORD_S3"], os.environ["ELVER_RECORD_S3_KEYS"].split(":")
BUCKET, BUCKET_IN_USE = "acme-lake", threading.Lock()
MSSQL = os.environ["ELVER_RECORD_MSSQL"]
CLICKHOUSE = os.environ["ELVER_RECORD_CLICKHOUSE"]
CLICKHOUSE_CLI = shlex.split(os.environ.get("ELVER_RECORD_CLICKHOUSE_CLI", "clickhouse-client"))
DELTA_PYTHON = os.environ.get("ELVER_RECORD_DELTA_PYTHON", sys.executable)
ICEBERG = os.environ.get("ELVER_RECORD_ICEBERG", "http://localhost:8181")
ICEBERG_PYTHON = os.environ.get("ELVER_RECORD_ICEBERG_PYTHON", sys.executable)
# The pages show the same namespaces in every pipeline, so one at a time uses the catalog.
CATALOG_IN_USE = threading.Lock()
KAFKA = os.environ.get("ELVER_RECORD_KAFKA", "127.0.0.1:9092")
KAFKA_PYTHON = os.environ.get("ELVER_RECORD_KAFKA_PYTHON", sys.executable)
# Each place has topics of its own, by a prefix that the pages do not show.
PREFIXES = itertools.count()
MSSQL_CLI = shlex.split(os.environ["ELVER_RECORD_MSSQL_CLI"])
ADDRESS = {"postgres": SERVER, "mysql": MYSQL, "sqlserver": MSSQL, "clickhouse": CLICKHOUSE}
START = datetime.datetime(2026, 1, 1)
CUSTOMERS, ORDERS, INVOICES = 1000, 5000, 300


def at(hours):
    return (START + datetime.timedelta(hours=hours)).isoformat(" ") + "+00:00"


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


def mysql(sql, database=""):
    """Rows as text, with tabs between the columns. Dates may be zero."""
    done = subprocess.run([*MYSQL_CLI, "-NB", "--init-command=set sql_mode=''", *filter(None, [database])],
                          input=sql, text=True, capture_output=True)
    if done.returncode:
        raise RuntimeError(done.stderr)
    return done.stdout.strip("\n")


def clickhouse(sql, database="default"):
    """Rows as text, with tabs between the columns."""
    done = subprocess.run([*CLICKHOUSE_CLI, "--database", database, "--date_time_input_format=best_effort",
                           "--mutations_sync=2", "--multiquery"], input=sql, text=True, capture_output=True)
    if done.returncode:
        raise RuntimeError(done.stderr)
    return done.stdout.strip("\n")


def delta(what, folder, **more):
    """A Delta table made or changed by delta-rs."""
    done = subprocess.run([DELTA_PYTHON, "-B", str(HERE / "record_delta.py"), what, str(folder)],
                          input=json.dumps(more), text=True, capture_output=True)
    if done.returncode:
        raise RuntimeError(done.stderr)
    return done.stdout


def iceberg(what, **more):
    """Iceberg tables made, changed or read by another program."""
    done = subprocess.run([ICEBERG_PYTHON, "-B", str(HERE / "record_iceberg.py"), what, ICEBERG],
                          input=json.dumps(more), text=True, capture_output=True)
    if done.returncode:
        raise RuntimeError(done.stderr)
    return done.stdout


def kafka(what, prefix, **more):
    """Topics made, changed or read by another program."""
    done = subprocess.run([KAFKA_PYTHON, "-B", str(HERE / "record_kafka.py"), what, KAFKA, prefix],
                          input=json.dumps(more), text=True, capture_output=True)
    if done.returncode:
        raise RuntimeError(done.stderr)
    return done.stdout


def message(names, row, key=True):
    """A row as a message: an object as the value, and its id as the key."""
    record = dict(zip(names, row))
    total = record.pop("total", None)
    text = json.dumps(record)
    if total is not None:
        bare = re.fullmatch(r"[\d.]+", total)
        text = text[:-1] + f', "total": {total if bare else json.dumps(total)}}}'
    return [json.dumps({"id": record["id"]}) if key else None, text]


def delta_count(folder):
    """The rows of a table, as its log has them."""
    files = {}
    for version in sorted((folder / "_delta_log").glob("*.json")):
        actions = [json.loads(line) for line in version.read_text().splitlines()]
        for action in sorted(actions, key=lambda a: "add" in a):
            if "remove" in action:
                files.pop(action["remove"]["path"], None)
            elif "add" in action:
                add = action["add"]
                gone = (add.get("deletionVector") or {}).get("cardinality", 0)
                files[add["path"]] = json.loads(add["stats"])["numRecords"] - gone
    return sum(files.values())


def mssql(sql, database="master"):
    """Rows as text, with tabs between the columns."""
    done = subprocess.run([*MSSQL_CLI, "-d", database, "-I", "-b", "-h", "-1", "-W", "-s", "\t"],
                          input="SET NOCOUNT ON\nGO\n" + sql + "\nGO\n", text=True, capture_output=True)
    if done.returncode:
        raise RuntimeError(done.stdout + done.stderr)
    return done.stdout.strip("\n")


def mssql_fill(name):
    """The tables of the examples, in a database that exists."""
    rows = lambda table, all: "".join(
        "insert into " + table + " values " + values(all[at:at + 1000]).replace("),(", "),\n(") + ";\n" for at in range(0, len(all), 1000))
    mssql("create schema billing;", name)
    mssql(TABLES.format(text="nvarchar(200)", time="datetimeoffset(6)")
          + "create table billing.invoices(id bigint primary key, order_id bigint, amount decimal(12,2));\n"
          + rows("billing.invoices", [(i, i, i) for i in range(1, INVOICES + 1)])
          + rows("orders", orders(1, ORDERS)) + rows("customers", customers()), name)


def mssql_drop(name):
    mssql(f"if db_id('{name}') is not null begin alter database {name} set single_user with rollback "
          f"immediate; drop database {name}; end")


def bucket():
    """The bucket that the examples name, empty, on the server of this machine."""
    s3 = botocore.session.get_session().create_client(
        "s3", endpoint_url=S3, region_name="eu-central-1", aws_access_key_id=S3_KEYS[0],
        aws_secret_access_key=S3_KEYS[1])
    if BUCKET not in [b["Name"] for b in s3.list_buckets()["Buckets"]]:
        s3.create_bucket(Bucket=BUCKET, CreateBucketConfiguration={"LocationConstraint": "eu-central-1"})
    for found in s3.list_objects_v2(Bucket=BUCKET).get("Contents", []):
        s3.delete_object(Bucket=BUCKET, Key=found["Key"])
    return s3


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
    if path.suffix in (".arrow", ".avro", ".parquet"):
        made = ", ".join(f"cast({n} as {PARQUET.get(n, 'varchar')}) as {n}" for n in names)
        query = f"select {made} from (values {values(rows)}) t({', '.join(names)})"
        if path.suffix == ".arrow":
            record_files.arrow_query(path, query)
        elif path.suffix == ".avro":
            record_files.avro_query(path, query)
        else:
            duckdb.connect().execute(f"copy ({query}) to '{path}' (format parquet)")
        return
    if path.suffix == ".xlsx":
        cells = [[record_files.typed(v) if isinstance(v, str) else v for v in row] for row in rows]
        record_files.excel_write(path, [("Sheet1", [list(names), *cells])])
        return
    with open(path, "w", newline="") as f:
        if path.suffix == ".csv":
            out = csv.writer(f, lineterminator="\n")
            out.writerow(names)
            out.writerows(rows)
        elif path.suffix in (".fwf", ".logfmt"):
            for row in rows:
                f.write(record_files.logfmt_line(names, row) + "\n")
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
        self.prefix = f"p{next(PREFIXES)}."
        self.env = {**os.environ, "TERM": "xterm-256color"}
        self.env.pop("NO_COLOR", None)
        # Nothing here may reach a cloud, or use a login of this machine.
        for variable in list(self.env):
            if variable.startswith(("AWS_", "AZURE_", "GOOGLE_")):
                del self.env[variable]
        nowhere = "http://127.0.0.1:9"
        self.env.update(HTTPS_PROXY=nowhere, https_proxy=nowhere, HTTP_PROXY=nowhere, http_proxy=nowhere,
                        NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost")
        tag = f"rec_{source}_{to}_{name}"
        known = iter(scenarios.addresses(source, to) if source else ())
        for connector, called, full in [(source, tag, True), (to, tag + "_to", False)]:
            if connector in scenarios.SERVERS:
                self.env[next(known)] = self.database(connector, called, full)
        self.catalog = "iceberg" in (source, to)
        if self.catalog:
            CATALOG_IN_USE.acquire()
            iceberg("drop")
        self.s3 = None
        if name == "cloud":
            BUCKET_IN_USE.acquire()
            self.s3 = bucket()
            self.env.update(AWS_ENDPOINT_URL=S3, AWS_ACCESS_KEY_ID=S3_KEYS[0], AWS_SECRET_ACCESS_KEY=S3_KEYS[1])
        self.fill()

    def database(self, connector, name, full):
        """A new database, with the tables of the examples if it is `full`."""
        self.dbs.append((connector, name))
        if connector == "sqlserver":
            mssql_drop(name)
            mssql(f"create database {name};")
            if self.name == "save" and not full:  # `elver errors` reads the destination.
                mssql(f"alter database {name} set allow_snapshot_isolation on;")
            if full:
                mssql(f"alter database {name} set allow_snapshot_isolation on;")
                mssql_fill(name)
                if self.name in ("follow", "history"):
                    mssql(f"alter database {name} set change_tracking = on (change_retention = 7 days, "
                          "auto_cleanup = on);")
                    mssql("".join(f"alter table {t} enable change_tracking;"
                                  for t in ("dbo.orders", "dbo.customers", "billing.invoices")), name)
            scheme, rest = ADDRESS[connector].split("://")
            return f"{scheme}://{rest}/{name}"
        if connector == "clickhouse":
            clickhouse(f"drop database if exists {name}; create database {name};")
            for table in ("customers", "orders") if full else ():
                clickhouse(f"create table {name}.{table} as rec_template.{table};"
                           f"insert into {name}.{table} select * from rec_template.{table};")
        elif connector == "postgres":
            psql(f"drop database if exists {name} with (force)")
            psql(f"create database {name} template {'rec_template' if full else 'template1'}")
        else:
            mysql(f"drop database if exists {name}; create database {name};")
            for table in ("customers", "orders") if full else ():
                mysql(f"create table {name}.{table} like rec_template.{table};"
                      f"insert into {name}.{table} select * from rec_template.{table}")
        return f"{ADDRESS[connector]}/{name}"

    def fill(self):
        kind, d = self.source, self.dir
        ext = scenarios.ending(kind)
        if self.name == "one":
            sale = ("id", "day", "amount")
            write_file(d / f"sales/2026-01.{ext}", sale,
                       [(1, "2026-01-03", "10.50"), (2, "2026-01-09", "7.25"), (3, "2026-01-21", "3.00")])
            write_file(d / f"sales/2026-02.{ext}", sale,
                       [(4, "2026-02-02", "12.00"), (5, "2026-02-17", "8.80")])
        elif self.name == "values":
            visit = ("id", "day", "amount")
            write_file(d / f"data/visits/country=IN/2026-01.{ext}", visit,
                       [(1, "2026-01-03", "10.50"), (2, "2026-01-09", "7.25"), (3, "2026-01-21", "3.00")])
            write_file(d / f"data/visits/country=NL/2026-01.{ext}", visit,
                       [(4, "2026-01-02", "12.00"), (5, "2026-01-17", "8.80")])
        elif kind in scenarios.FILES:
            rows = orders(1, ORDERS)
            if self.name in ("skip", "save"):
                bad = rows[3999]
                rows[3999] = (None, *bad[1:]) if kind in scenarios.TYPED else (*bad[:2], "n/a", bad[3])
            write_file(d / f"data/orders/2026-01.{ext}", ORDER, rows)
            write_file(d / f"data/customers/2026-01.{ext}", CUSTOMER, customers())
        elif kind == "delta":
            rows = orders(1, ORDERS)
            if self.name == "save":
                rows[3999] = (None, *rows[3999][1:])
            delta("make", d / "lake", feed=self.name in ("follow", "history"),
                  tables={"orders": rows, "customers": customers()})
        elif kind == "iceberg":
            rows = orders(1, ORDERS)
            if self.name == "save":
                rows[3999] = (None, *rows[3999][1:])
            iceberg("make", tables={"orders": rows, "customers": customers()})
        elif kind == "kafka":
            rows = [message(ORDER, row) for row in orders(1, ORDERS)]
            if self.name in ("skip", "save"):
                rows[3999] = message(ORDER, (*orders(4000, 4000)[0][:2], "n/a", at(4000)))
            kafka("make", self.prefix, compacted=self.name in ("follow", "history", "keep"),
                  topics={"orders": rows, "customers": [message(CUSTOMER, row) for row in customers()]})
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
        if self.name == "save" and kind == "clickhouse":
            self.sql("from", "alter table orders add column note Nullable(String);"
                             "alter table orders update note = unhex('FF') where id = 4000;")
        elif self.name == "save" and kind == "sqlserver":
            self.sql("from", "alter table orders add note nvarchar(20);")
            self.sql("from", "update orders set note = nchar(55296) where id = 4000;")
        elif self.name == "save" and kind not in (*scenarios.STORED, "iceberg", "kafka"):
            wrong = {"sqlite": "total = 'n/a'", "mysql": "updated_at = '0000-00-00'"}.get(kind, "updated_at = 'infinity'")
            self.sql("from", f"update orders set {wrong} where id = 4000")
        self.upload()

    def on_disk(self, text):
        """The pipeline as it is run: with the broker of the recording, and topics of its own."""
        text = text.replace('brokers: "localhost:9092", prefix: "copy."',
                            f'brokers: "{KAFKA}", prefix: "{self.prefix}copy."')
        return text.replace('brokers: "localhost:9092"', f'brokers: "{KAFKA}", prefix: "{self.prefix}"')

    def upload(self):
        """Files of the source to the bucket, if they belong there."""
        if self.s3 and self.source in scenarios.STORED:
            local = self.dir / ("lake" if self.source == "delta" else "data")
            for path in local.rglob("*.*"):
                key = "raw/" + str(path.relative_to(local))
                self.s3.put_object(Bucket=BUCKET, Key=key, Body=path.read_bytes())

    def download(self):
        """What a load wrote to the bucket, as files in `out`."""
        shutil.rmtree(self.dir / "out", ignore_errors=True)
        for found in self.s3.list_objects_v2(Bucket=BUCKET, Prefix="shop/").get("Contents", []):
            if "/.elver/" not in found["Key"]:
                path = self.dir / "out" / found["Key"].removeprefix("shop/")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(self.s3.get_object(Bucket=BUCKET, Key=found["Key"])["Body"].read())

    def change(self):
        kind, d = self.source, self.dir
        ext = scenarios.ending(kind)
        if self.name == "one":
            write_file(d / f"sales/2026-03.{ext}", ("id", "day", "amount"), [(6, "2026-03-05", "20.00")])
        elif self.name == "values":
            write_file(d / f"data/visits/country=DE/2026-02.{ext}", ("id", "day", "amount"), [(6, "2026-02-05", "20.00")])
        elif kind in scenarios.FILES:
            write_file(d / f"data/orders/2026-02.{ext}", ORDER, [ADDED, CHANGED])
            self.upload()
        elif kind == "iceberg":
            if self.name == "added":
                iceberg("add", added=ADDED)
            else:
                iceberg("change", added=ADDED, changed=CHANGED[3])
        elif kind == "kafka":
            messages = [message(ORDER, ADDED)]
            if self.name != "added":
                messages.append(message(ORDER, CHANGED))
            if self.name in ("follow", "history", "keep"):
                messages += [[json.dumps({"id": i}), None] for i in range(101, 111)]
            kafka("add", self.prefix, topics={"orders": messages})
        elif kind == "delta":
            if self.name == "added":
                delta("add", d / "lake", added=ADDED)
            else:
                delta("change", d / "lake", added=ADDED, changed=CHANGED[3])
            self.upload()
        elif kind in scenarios.SERVERS:
            run = {"postgres": psql, "mysql": mysql, "sqlserver": mssql, "clickhouse": clickhouse}[kind]
            # The table may have more columns than the rows that are added, so they are named.
            named = f"orders ({', '.join(ORDER)}) values"
            changed = CHANGE if kind != "clickhouse" else [
                CHANGE[0], f"alter table orders update total = 0, updated_at = parseDateTime64BestEffort('{CHANGED[3]}', 6) where id = 20",
                CHANGE[2]]
            run(";".join(changed).replace("orders values", named), self.dbs[0][1])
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

    def count(self, table, keys=False):
        if self.to == "iceberg":
            return int(iceberg("count", table=table if "." in table else f"warehouse.{table}"))
        if self.to == "kafka":
            copy = "copy." if self.source == "kafka" else ""
            return int(kafka("count", self.prefix + copy, topic=table, keys=keys))
        if self.to == "delta":
            if self.s3:
                self.download()
            return delta_count(self.dir / ("out" if self.s3 else "warehouse") / table)
        if self.to in scenarios.FILES:
            if self.s3:
                self.download()
            if self.to == "parquet":
                return duckdb.connect().execute(
                    f"select count(*) from read_parquet('{self.dir}/out/{table}/**/*.parquet')").fetchone()[0]
            total = 0
            for path in filter(pathlib.Path.is_file, (self.dir / "out" / table).rglob("*.*")):
                if self.to == "arrow":
                    total += record_files.arrow_read(path).num_rows
                    continue
                if self.to == "avro":
                    total += record_files.avro_read(path)[1]
                    continue
                if self.to == "excel":
                    total += len(record_files.excel_read(path)) - 1
                    continue
                with open(path, newline="") as f:
                    total += sum(1 for _ in csv.reader(f)) - 1 if self.to == "csv" else sum(1 for _ in f)
            return total
        sql = f"select count(*) from {table}"
        if self.to in scenarios.SERVERS:
            run = {"postgres": psql, "mysql": mysql, "sqlserver": mssql, "clickhouse": clickhouse}[self.to]
            return int(run(sql, self.dbs[-1][1]))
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
            found = psql(text, self.dbs[0 if side == "from" else -1][1])
            return found.split("|") if found else None
        if kind == "mysql":
            found = mysql(text, self.dbs[0 if side == "from" else -1][1])
            return found.split("\t") if found else None
        if kind == "clickhouse":
            found = clickhouse(text, self.dbs[0 if side == "from" else -1][1])
            return found.split("\t") if found else None
        if kind == "sqlserver":
            found = mssql(text, self.dbs[0 if side == "from" else -1][1])
            return found.split("\t") if found else None
        if kind == "delta":  # Only the query that compares both sides, after a move.
            import pyarrow.compute as pc

            rows = duckdb.connect().execute(
                f"select count(*), max(id), sum(total) from read_parquet('{self.dir}/lake/orders/*.parquet')").fetchone()
            return rows
        if kind == "iceberg":
            return json.loads(iceberg("compare"))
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
        if self.s3:
            BUCKET_IN_USE.release()
        if self.catalog:
            iceberg("drop")
            CATALOG_IN_USE.release()
        for connector, name in self.dbs:
            if connector == "sqlserver":
                mssql_drop(name)
                continue
            if connector == "clickhouse":
                clickhouse(f"drop database {name}" + ("; drop database if exists billing" if self.name == "whole" else ""))
                continue
            if connector == "mysql":
                mysql(f"drop database {name}" + ("; drop database if exists billing" if self.name == "whole" else ""))
                continue
            psql("select pg_drop_replication_slot(slot_name) from pg_replication_slots "
                 f"where database = '{name}' and not active")
            psql(f"drop database {name} with (force)")
        if "kafka" in (self.source, self.to):
            kafka("drop", self.prefix)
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
        text = text.replace(self.prefix, "").replace(KAFKA, "localhost:9092")
        if run.wait() not in codes:
            raise RuntimeError(f"{command} ended with {run.returncode}:\n{text}")
        return f"$ {command}\n{text}"


def expected(name):
    """The table to look at, and its rows after the first and the second run."""
    return {
        "all": ("orders", ORDERS, ORDERS - 9), "whole": ("orders", ORDERS, ORDERS - 9),
        "large": ("orders", ORDERS, ORDERS - 9), "move": ("orders", ORDERS, ORDERS), "keep": ("orders", ORDERS, ORDERS + 1),
        "changed": ("orders", ORDERS, ORDERS + 1), "new": ("orders", ORDERS, ORDERS + 1),
        "added": ("orders", ORDERS, ORDERS + 1),
        "follow": ("orders", ORDERS, ORDERS - 9), "history": ("orders", ORDERS, ORDERS + 12),
        "files": ("orders", ORDERS, ORDERS + 2), "update": ("orders", ORDERS, ORDERS + 1),
        "one": ("sales", 5, 6), "columns": ("customer_names", CUSTOMERS, CUSTOMERS),
        "rows": ("orders", ORDERS - 909, ORDERS - 909), "folders": ("orders", ORDERS, ORDERS - 9),
        "split": ("orders", ORDERS, ORDERS - 9), "cloud": ("orders", ORDERS, ORDERS - 9), "values": ("visits", 5, 6),
        "skip": ("orders", ORDERS - 1, ORDERS + 1), "save": ("orders", ORDERS - 1, ORDERS - 10),
    }[name]


def record(base, name, source, to):
    file, text = scenarios.pipeline(name, source, to)
    place = Place(base, name, source, to)
    try:
        (place.dir / file).write_text(place.on_disk(text) + "\n")
        out = {"check": place.show(f"elver check {file}")}
        if source in scenarios.SERVERS:
            variable = scenarios.SERVERS[source][0]
            wrong = {variable: re.sub(r"(://[^:/@]*):[^@]*@", r"\1:wrong@", place.env[variable])}
            out["bad"] = place.show(f"elver check {file}", wrong, (1, 2))
        elif name == "cloud" and source in scenarios.STORED:
            out["bad"] = place.show(f"elver check {file}", {"AWS_SECRET_ACCESS_KEY": "wrong"}, (1, 2))
        elif source == "iceberg":
            (place.dir / file).write_text(place.on_disk(text).replace("localhost:8181", "localhost:1") + "\n")
            out["bad"] = place.show(f"elver check {file}", codes=(1, 2)).replace("localhost:1", "localhost:8181")
            (place.dir / file).write_text(place.on_disk(text) + "\n")
        elif source == "kafka":
            (place.dir / file).write_text(place.on_disk(text).replace(KAFKA, "127.0.0.1:1") + "\n")
            out["bad"] = place.show(f"elver check {file}", codes=(1, 2)).replace("127.0.0.1:1", "localhost:9092")
            (place.dir / file).write_text(place.on_disk(text) + "\n")
        else:
            path = re.search(r'path: "?([\w.]+)', text)[1]
            os.rename(place.dir / path, place.dir / "away")
            out["bad"] = place.show(f"elver check {file}", codes=(1, 2))
            os.rename(place.dir / "away", place.dir / path)
        out["preview"] = place.show(f"elver preview {file} --rows 3")
        out["plan"] = place.show(f"elver plan {file}")
        out["run"] = place.show(f"elver run {file}")
        table, first, second = expected(name)
        if name == "whole" and (to in scenarios.STORED or to == "iceberg"):
            table = {"postgres": "public.", "duckdb": "main.", "sqlserver": "dbo."}.get(source, "") + table
        if source in scenarios.FILES and name in ("all", "folders", "split", "cloud"):
            second = ORDERS + 2
        if source in scenarios.FILES and name == "save":
            second = ORDERS + 1
        if source == "kafka" and name in ("all", "folders", "split", "cloud", "whole"):
            second = ORDERS + 2
        if source == "kafka" and name == "save":
            second = ORDERS + 1
        # Into a topic, `append` adds what a full read has again, and `merge` leaves a table.
        keys = to == "kafka" and "write: merge" in text
        if to == "kafka" and "read: full" in text and "write: append" in text:
            second = first + second
        found = [place.count(table, keys)]
        if name in ("folders", "split"):
            out["files"] = place.show("ls -1 out/orders", {"QUOTING_STYLE": "literal"})
        if name == "save":
            out["errors"] = place.show(f"elver errors {file} orders")
            if place.count("orders_errors") != 1 or "4000" not in out["errors"] and source not in scenarios.TYPED | {"delta", "iceberg"}:
                raise RuntimeError(f"saved {place.count('orders_errors')} rows: {out['errors']}")
        if name == "move":
            place.finish()
            return out
        place.change()
        out["again"] = place.show(f"elver run {file}")
        found.append(place.count(table, keys))
        out["status"] = place.show(f"elver status {file}")
        if found != [first, second] and not (name == "new" and source in scenarios.UNKEYED):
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
                    if connector in ("arrow", "avro"):
                        query = record_files.arrow_query if connector == "arrow" else record_files.avro_query
                        query(path, sample)
                        continue
                    before, dots, after = sample.partition("\n...\n")
                    if dots:
                        last = before.split("\n")[-1]
                        before += "".join("\n" + last.replace("1", str(i), 1) for i in range(2, 12001))
                        sample = before + "\n" + after
                    if connector == "excel":
                        record_files.excel_text(path, sample)
                        continue
                    path.write_text(sample.strip("\n") + "\n")
            (place.dir / "orders.yaml").write_text(text + "\nstreams: all\nsettings: { parallelism: 1 }\n")
            if side == "read":
                out[name] = place.show(f"elver {s.get('command', 'preview')} orders.yaml", codes=(0, 1, 2) if connector == "lines" else (0, 1))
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


def templates():
    """The databases that each place gets a copy of."""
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
    mysql("drop database if exists rec_template; create database rec_template;")
    mysql(TABLES.format(text="varchar(200)", time="timestamp") + f"""
        insert into orders values {values(orders(1, ORDERS))};
        insert into customers values {values(customers())};
        analyze table orders, customers;
        """, "rec_template")
    clickhouse("drop database if exists rec_template; create database rec_template;")
    clickhouse(f"""
        create table customers(id Int64, name String, email Nullable(String), updated_at DateTime64(6, 'UTC'))
            engine = MergeTree order by id;
        create table orders(id Int64, customer_id Nullable(Int64), total Nullable(Decimal(12,2)),
            updated_at DateTime64(6, 'UTC')) engine = MergeTree order by id;
        insert into orders values {values(orders(1, ORDERS))};
        insert into customers values {values(customers())};
        """, "rec_template")


def main():
    wanted = sys.argv[1:] or [*scenarios.NAMES, "settings", "types", "failures", "output"]
    some = {c for w in wanted if w.startswith("with:") for c in w.removeprefix("with:").split(",")}
    pairs = [p for p in scenarios.pairs() if not some or some & set(p)]
    OUT.mkdir(parents=True, exist_ok=True)
    if "settings" in wanted:
        check_settings()
        shown = [(c, side, s) for c, side, s in settings.load()
                 if "sample" in s or s.get("recorded", True) and side == "write"
                 and (c in scenarios.TEXT or s.get("command") == "files" and c != "parquet")]
        with tempfile.TemporaryDirectory() as base, ThreadPoolExecutor(4) as pool:
            runs = [(s["key"], pool.submit(record_setting, base, c, side, s)) for c, side, s in shown]
            found = {key: run.result() for key, run in runs}
        (OUT / "settings.json").write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n")
        print(len(found), "settings")
    templates()
    with tempfile.TemporaryDirectory() as base, ThreadPoolExecutor(4) as pool:
        if "types" in wanted:
            runs = {f"{s}-{t}": pool.submit(in_place, base, "types", s, t, lambda p: record_types.record(p, psql, mysql, mssql, clickhouse, delta, kafka, iceberg))
                    for s, t in pairs}
            found = {key: run.result() for key, run in runs.items()}
            if some:
                found = json.loads((OUT / "types.json").read_text()) | found
                found = {f"{s}-{t}": found[f"{s}-{t}"] for s, t in scenarios.pairs()}
            write("types", found)
        if "failures" in wanted:
            runs = {n: pool.submit(in_place, base, n.replace("-", "_"), s, t, make,
                                   f"/tmp/loads-{n}")
                    for n, s, t, make in record_failures.failures(psql)}
            write("failures", {key: run.result() for key, run in runs.items()})
    if "output" in wanted:
        with tempfile.TemporaryDirectory() as base:
            record_output.record(base, Place, write_file)
    jobs = [(n, s, t) for s, t in pairs if s in wanted or some and not set(wanted) & set(scenarios.NAMES) for n in scenarios.scenarios(s, t)]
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
    mysql("drop database rec_template")
    clickhouse("drop database rec_template")
    for (source, to), all in found.items():
        (OUT / f"{source}-{to}.json").write_text(json.dumps(all, indent=1, ensure_ascii=False) + "\n")
    print(len(jobs), "runs,", failed, "failed")
    sys.exit(failed > 0)


if __name__ == "__main__":
    main()
