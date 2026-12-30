"""Makes and reads the Delta tables of record.py with delta-rs, so that another program than Elver
writes what Elver reads. record.py runs it with the Python of ELVER_RECORD_DELTA_PYTHON, which needs
the packages deltalake and pyarrow. What Elver writes is counted from the log of the table.

    record_delta.py make|change|add|types DIR    with what to write as JSON on standard input
"""

import datetime
import decimal
import json
import sys

COLUMNS = {"orders": ("id", "customer_id", "total", "updated_at"), "customers": ("id", "name", "email", "updated_at")}


def table(name, rows):
    import pyarrow as pa

    moment = pa.timestamp("us", "UTC")
    types = {"id": pa.int64(), "customer_id": pa.int64(), "total": pa.decimal128(12, 2), "name": pa.string(),
             "email": pa.string(), "updated_at": moment}
    made = {"total": decimal.Decimal, "updated_at": datetime.datetime.fromisoformat}
    columns = [pa.array([None if v is None else made.get(c, lambda v: v)(v) for v in values], types[c])
               for c, values in zip(COLUMNS[name], zip(*rows))]
    return pa.table(columns, names=list(COLUMNS[name]))


def types():
    import pyarrow as pa

    moment = datetime.datetime(2026, 1, 31, 10, 30)
    utc = moment.replace(tzinfo=datetime.timezone.utc)
    return [
        ("boolean", "true", pa.bool_(), True), ("byte", "7", pa.int8(), 7), ("short", "7", pa.int16(), 7),
        ("integer", "42", pa.int32(), 42), ("long", "9007199254740993", pa.int64(), 9007199254740993),
        ("float", "1.5", pa.float32(), 1.5), ("double", "0.1", pa.float64(), 0.1),
        ("decimal(12,2)", "2.50", pa.decimal128(12, 2), decimal.Decimal("2.50")), ("string", "Ann", pa.string(), "Ann"),
        ("binary", r"\x00ff", pa.binary(), b"\x00\xff"), ("date", "2026-01-31", pa.date32(), moment.date()),
        ("timestamp", "2026-01-31 10:30:00+00", pa.timestamp("us", "UTC"), utc),
        ("timestamp_ntz", "2026-01-31 10:30:00", pa.timestamp("us"), moment),
        ("array", "[1, 2]", pa.list_(pa.int32()), [1, 2]),
        ("struct", "{'a': 1}", pa.struct([("a", pa.int32())]), {"a": 1}),
        ("map", "{'a': 1}", pa.map_(pa.string(), pa.int32()), [("a", 1)]),
    ]


def main(what, folder):
    import pyarrow as pa
    from deltalake import DeltaTable, write_deltalake

    more = json.load(sys.stdin)
    if what == "make":
        config = {"delta.enableChangeDataFeed": "true"} if more["feed"] else None
        for name, rows in more["tables"].items():
            write_deltalake(f"{folder}/{name}", table(name, rows), configuration=config)
    elif what == "change":
        orders = DeltaTable(f"{folder}/orders")
        write_deltalake(orders, table("orders", [more["added"]]), mode="append")
        orders = DeltaTable(f"{folder}/orders")
        orders.update(predicate="id = 20", updates={"total": "0", "updated_at": f"arrow_cast('{more['changed']}', "
                                                     "'Timestamp(Microsecond, Some(\"UTC\"))')"})
        orders.delete("id >= 101 and id <= 110")
    elif what == "add":
        write_deltalake(f"{folder}/orders", table("orders", [more["added"]]), mode="append")
    else:
        columns = [pa.array([made], kind) for _, _, kind, made in types()]
        write_deltalake(f"{folder}/types", pa.table(columns, names=[f"c{i}" for i in range(len(columns))]))
        print(json.dumps([[name, value] for name, value, *_ in types()]))


if __name__ == "__main__":
    main(*sys.argv[1:])
