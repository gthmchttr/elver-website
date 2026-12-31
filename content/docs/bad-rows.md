title: Bad rows
description: What Elver does with rows it cannot load: stop, skip or save them, and how to correct them.
kind: docs
lead: A bad row is one that cannot be loaded without changing it. You decide whether it stops the load, is left out, or is saved for later.
about: limits, saved rows, corrections
---
## What makes a row bad

- **A value that does not fit its column,** such as `n/a` where a number is expected.
- **A cell with an error,** such as `#DIV/0!` in an Excel sheet, unless [`error_cells`](excel.html#read-error-cells) says otherwise.
- **A row of a CSV file with too few or too many fields.** `short_rows: "null"` [fills the missing ones](csv.html#read-short-rows) instead.
- **No value** where the destination or the key needs one.
- **A value that no other system can hold,** such as the date `infinity` in Postgres, `0000-00-00` in MySQL or a text in SQL Server that is not valid UTF-16.

## Three ways to treat them

| Setting | What happens |
|---|---|
| Nothing set | The first bad row stops the load of its table, and nothing changes |
| `max_rejected: 100` | Up to 100 bad rows of each table are left out and reported |
| `errors: true` | Bad rows are saved in a table of their own, up to 1,000 of each table |

A limit can also be a share, such as `2%`, or `all`. If every row of a full read is bad, the load fails, so that a mistake cannot empty your table. Only `max_rejected: all` allows that.

## Save them

```yaml title="orders.yaml"
from:
  csv:
    path: data
    types: { orders: { total: "decimal(12,2)" } }
to: { duckdb: { path: warehouse.duckdb } }
streams: [orders]
settings: { errors: true }
```

@output errors-run

The bad rows of `orders` are now in `orders_errors`. To use another name, write `errors: "bad_{stream}"`.

| Column | What it holds |
|---|---|
| `id` | The same for the same bad row, whenever it is found |
| `run_id`, `rejected_at` | The run that found it, and when |
| `source`, `line` | The file or table, and the line in it if there is one |
| `column_name`, `reason` | What is wrong |
| `raw` | The row as it was |
| `format`, `header` | `csv`, `json` or `logfmt`, and the header of the CSV file |

- **CSV and JSON rows** are kept exactly as they stand in the file.
- **Rows of fixed-width and logfmt files** are saved in logfmt files.
- **Rows of Arrow, Avro, Excel and Parquet files, of Delta and Iceberg tables and of databases, and messages of Kafka,** are kept as JSON objects.

## Correct and load them

`elver errors` writes the saved rows out again, in the format they had.

@output errors-show

1. Save them to a file: `elver errors orders.yaml orders > fix.csv`
2. Correct the file.
3. Load it with a pipeline of its own, which names the table and the key:

```yaml title="fix.yaml"
from:
  csv:
    path: fix.csv
    stream: orders
    types: { orders: { total: "decimal(12,2)" } }
to: { duckdb: { path: warehouse.duckdb } }
streams: [orders]
settings: { write: merge, key: id }
```

If `orders.yaml` replaces the table on each run, correct the source too. Its next run removes these rows again.

## Good to know

- **In databases,** bad rows are saved in the same commit as the good ones.
- **In Delta Lake, Iceberg and ClickHouse,** they are in a table of their own, with its own commit.
- **In Kafka,** they are messages in the topic `orders_errors`, added again by each run that finds them.
- **In files,** they are written just before the good ones. If a load is interrupted between the two, a bad row can be there twice, but none is lost.
- **With `write: replace`,** the saved rows are replaced too, so they are always those of the last load.
- **With a cursor or `resume`,** a bad row is not read again until it changes. Save bad rows there, or they are only counted.
- **With `columns`,** what is not loaded is not saved either.
- **A file that cannot be read to its end** always fails the load, for example if a quote is never closed.
