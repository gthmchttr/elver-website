"""Records the examples that are not about one source and destination, in content/output."""

import pathlib

OUT = pathlib.Path(__file__).parent / "content/output"
BAD_ROWS = """from:
  csv:
    path: data
    types: { orders: { total: "decimal(12,2)" } }
to: { duckdb: { path: warehouse.duckdb } }
streams: [orders]
settings: { errors: true }
"""
SALES = """from:
  csv:
    path: "sales/*.csv"
    stream: sales
    types: { amount: "decimal(12,2)" }
to: { duckdb: { path: warehouse.duckdb } }
streams: [sales]
"""
MISTAKES = """from: { csv: { path: data } }
to: { duckdb: { path: warehouse.duckdb } }
streams:
  - orders: { wirte: append }
setings: { parallelism: 4 }
"""


def record(base, place, write_file):
    def show(name, command, pipeline=None, codes=(0,), where=None):
        where = where or place(base, "all", "csv", "duckdb")
        if pipeline:
            (where.dir / command.split()[2]).write_text(pipeline)
        (OUT / f"{name}.txt").write_text(where.show(command, codes=codes) + "\n")

    show("connectors", "elver connectors")
    show("bad-file", "elver check bad.yaml", MISTAKES, (2,))
    show("append-1", "elver run append.yaml", "from: { csv: { path: data } }\n"
         "to: { duckdb: { path: warehouse.duckdb } }\nstreams: [orders]\n"
         "settings: { read: { cursor: updated_at }, write: append }\n")
    where = place(base, "all", "csv", "duckdb")
    (where.dir / "data/orders/2026-01.csv").write_text(
        'id,customer,total\n1,Ann,2.50\n2,"Smith, Bob",n/a\n3,Cid,4.00\n4,Dan\n')
    show("errors-run", "elver run orders.yaml", BAD_ROWS, where=where)
    show("errors-show", "elver errors orders.yaml orders", where=where)
    where = place(base, "one", "csv", "duckdb")
    write_file(where.dir / "sales/2026-04.csv", ("id", "day", "amount"),
               [(7, "2026-04-01", "5.00"), (8, "2026-04-02", "n/a")])
    show("files-bad", "elver run sales.yaml", SALES, (1,), where)
    show("files-rejected", "elver run sales.yaml", SALES + "settings: { max_rejected: 10 }\n", where=where)
    print("output")
