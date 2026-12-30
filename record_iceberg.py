"""Makes, changes and reads the Iceberg tables of record.py with PyIceberg, so that another program
than Elver writes what Elver reads, and reads what Elver writes. record.py runs it with the Python of
ELVER_RECORD_ICEBERG_PYTHON, which needs the packages pyiceberg and pyarrow.

    record_iceberg.py make|change|add|types|count|columns|drop ADDRESS    with JSON on standard input
"""

import datetime
import decimal
import json
import sys
import uuid

from record_delta import COLUMNS, table


def types():
    import pyarrow as pa

    moment = datetime.datetime(2026, 1, 31, 10, 30)
    utc = moment.replace(tzinfo=datetime.timezone.utc)
    return [
        ("boolean", "true", pa.bool_(), True), ("int", "42", pa.int32(), 42),
        ("long", "9007199254740993", pa.int64(), 9007199254740993), ("float", "1.5", pa.float32(), 1.5),
        ("double", "0.1", pa.float64(), 0.1),
        ("decimal(12,2)", "2.50", pa.decimal128(12, 2), decimal.Decimal("2.50")), ("string", "Ann", pa.string(), "Ann"),
        ("binary", r"\x00ff", pa.binary(), b"\x00\xff"), ("fixed[2]", r"\x00ff", pa.binary(2), b"\x00\xff"),
        ("date", "2026-01-31", pa.date32(), moment.date()), ("time", "10:30:00", pa.time64("us"), moment.time()),
        ("timestamptz", "2026-01-31 10:30:00+00", pa.timestamp("us", "UTC"), utc),
        ("timestamp", "2026-01-31 10:30:00", pa.timestamp("us"), moment),
        ("uuid", "6f1e9a52-0c4b-4a57-9d0e-2b6a4f1c8d11", pa.uuid(),
         uuid.UUID("6f1e9a52-0c4b-4a57-9d0e-2b6a4f1c8d11").bytes),
        ("list", "[1, 2]", pa.list_(pa.int32()), [1, 2]),
        ("struct", "{'a': 1}", pa.struct([("a", pa.int32())]), {"a": 1}),
        ("map", "{'a': 1}", pa.map_(pa.string(), pa.int32()), [("a", 1)]),
    ]


def main(what, address):
    import pyarrow as pa
    from pyiceberg.catalog import load_catalog
    from pyiceberg.expressions import And, EqualTo, GreaterThanOrEqual, LessThanOrEqual

    more = json.load(sys.stdin)
    catalog = load_catalog("recording", type="rest", uri=address)

    def make(name, rows):
        catalog.create_namespace_if_not_exists(name.split(".")[0])
        catalog.create_table(name, schema=rows.schema).append(rows)

    if what == "make":
        for name, rows in more["tables"].items():
            make(f"lake.{name}", table(name, rows))
    elif what == "change":
        orders = catalog.load_table("lake.orders")
        orders.append(table("orders", [more["added"]]))
        changed = orders.scan(row_filter=EqualTo("id", 20)).to_arrow()
        moment = datetime.datetime.fromisoformat(more["changed"])
        for column, value in (("total", decimal.Decimal("0.00")), ("updated_at", moment)):
            at = changed.schema.get_field_index(column)
            changed = changed.set_column(at, changed.schema.field(at), pa.array([value], changed.schema.field(at).type))
        orders.overwrite(changed, overwrite_filter=EqualTo("id", 20))
        orders.delete(And(GreaterThanOrEqual("id", 101), LessThanOrEqual("id", 110)))
    elif what == "add":
        catalog.load_table("lake.orders").append(table("orders", [more["added"]]))
    elif what == "types":
        columns = [pa.array([made], kind) if str(kind) != "extension<arrow.uuid>" else
                   pa.ExtensionArray.from_storage(kind, pa.array([made], pa.binary(16)))
                   for _, _, kind, made in types()]
        make("lake.types", pa.table(columns, names=[f"c{i}" for i in range(len(columns))]))
        print(json.dumps([[name, value] for name, value, *_ in types()]))
    elif what == "count":
        print(catalog.load_table(more["table"]).scan().to_arrow().num_rows)
    elif what == "compare":
        rows = catalog.load_table("lake.orders").scan().to_arrow()
        print(json.dumps([rows.num_rows, max(rows["id"].to_pylist()), float(sum(rows["total"].to_pylist()))]))
    elif what == "columns":
        found = catalog.load_table(more["table"])
        marks = found.properties
        print(json.dumps([str(f.field_type) + (f", marked {mark}" if (mark := marks.get(f"elver-type.{f.field_id}")) else "")
                          for f in found.schema().fields]))
    else:
        for space in catalog.list_namespaces():
            for name in catalog.list_tables(space):
                catalog.purge_table(name)
            catalog.drop_namespace(space)


if __name__ == "__main__":
    main(*sys.argv[1:])
