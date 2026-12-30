title: Shell pipes
description: Load what another program prints, or send rows to one, with path "-" in Elver.
kind: docs
lead: Load what another program prints, or send rows to one, without a file in between.
about: stdin, stdout, standard input and output, gzip, curl, path "-"
---
> **Newer than version 0.1.0.** Until the next release, [build Elver and its connectors from source](install.html#build-from-source).

Set `path: "-"`, with the quotes. It works with every connector for files: Arrow, Avro, CSV, Excel, fixed-width and logfmt, JSON and Parquet. For fixed-width and logfmt, set `format`.

Elver can also start the program itself, and know whether it succeeded: see [Programs](programs.html).

## Load from a pipe

Standard input is one table. It is called `stdin` unless you set `stream`.

```yaml title="load.yaml"
from: { csv: { path: "-", stream: orders } }
to:   { duckdb: { path: shop.duckdb } }
streams: [orders]
```

Any program that prints rows can stand before the pipe.

```sh title="In your shell"
cat orders.csv | elver run load.yaml
```

- **All settings work,** such as `types`. What was compressed with gzip or zstd is recognised.
- **CSV is separated by commas** unless you set `delimiter`, because there is no file name to go by.
- **`read: resume` is refused.** Whatever comes in is new. To add it to a table, set `write: append` and `read: full`.
- **No input at all** is an error.

```text title="It prints"
Loaded 1 stream. 5,000 rows in 0.1 s, 61k rows/s

  stream  result   rows   time  rows/s  rejected
  orders  loaded  5,000  0.0 s    217k         -
```

What comes in is first copied to a temporary file, so that it can be read by several lanes, and again after a failure. That needs room for all of it. `TMPDIR` names another directory. A file is read directly, without a copy:

```sh title="In your shell"
elver run load.yaml < orders.csv
```

## If the first program fails

A program that dies looks as if it had finished. Elver sees only that nothing more comes, and loads what there was. If that matters, write a file first, and load it only if that worked:

```sh title="In your shell"
./report.sh > orders.csv &&
  elver run load.yaml < orders.csv
```

`set -o pipefail` makes the script fail, but only after the rows were loaded.

## Send to a pipe

Standard output takes one table, and always all of its rows.

```yaml title="export.yaml"
from: { duckdb: { path: shop.duckdb } }
to:   { csv: { path: "-" } }
streams: [orders]
```

Send it to a program, or add it to a file.

```sh title="In your shell"
elver run export.yaml | gzip > orders.csv.gz
elver run export.yaml >> all-orders.csv
```

- **Nothing is written before the load is complete.** Until then, the rows are in a temporary file. A load that fails before that writes nothing.
- **What is there already stays,** so `>>` adds to a file. Each time, the first line holds the column names again, unless you set `header: false`.
- **Progress and results** go to standard error, also with `--json`.
- **Refused:** `errors`, `profile: large`, `partition_by`, `max_file_rows` and `max_file_size`.

## If the reader stops early

A pipe cannot say what arrived. If the program behind it stops in the middle, as `head` does, the run fails and Elver does not send the rows again by itself:

```text title="elver run export.yaml | head -1"
failed: orders: sink csv: whoever reads standard
    output stopped early; 73728 of 7745109 bytes
    were written
  destination changed: unknown, the last commit got
    no answer, and this destination keeps no record
    of what was sent, so it is not tried again
  next: check what arrived before running again,
    because every run sends all rows
```

## Other commands

| Command | With standard input |
|---|---|
| `elver check` | Never reads it |
| `elver plan` | Needs a file: `elver plan load.yaml < orders.csv`. A pipe is refused, because the run after it would find nothing |
| `elver preview` | Reads it. What came from a pipe is gone afterwards |

A file that is really called `-` is `./-`.
