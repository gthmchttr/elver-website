title: CSV
description: Read and write CSV files with Elver: folders, compression, types and settings.
kind: docs
lead: Reads and writes CSV files, plain or compressed with gzip or zstd.
about: files and folders, plain or compressed
---
## Connect

`path` decides which tables there are.

| `path` | Streams when reading |
|---|---|
| `data/orders.csv` | `orders` |
| `data` | One for each file, and one for each subfolder with all files in it |
| `data/2026-*.csv` | One for each file that matches |

Add `stream: orders` to load everything it finds as one table.

```yaml title="orders.yaml"
from: { csv: { path: data/orders.csv } }
to:   { duckdb: { path: warehouse.db } }
streams: [orders]
```

| `path` | Result when writing |
|---|---|
| `out` | A folder for each stream, with one more file for each load |
| `out/{stream}.csv` | One file for each stream |

```yaml title="export.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { csv: { path: out } }
streams: [orders]
```

## What it can do

| Mode | Supported |
|---|---|
| `read: full`, `cursor` | Yes |
| `read: resume` | Yes: loads the files that are new since the last run |
| `write: append` | Yes, in a folder. It adds a file |
| `write: replace` | Yes |
| `write: merge` | No: files have no keys, so a row cannot be found and changed |
| `together` | As a source. Files cannot be committed in one step |

## Settings for reading

| Setting | Default | Meaning |
|---|---|---|
| `path` | required | A file, a folder or a pattern |
| `stream` | | Load everything as one stream with this name |
| `delimiter` | `,` | Between fields. A tab for `.tsv` files |
| `quote` | `"` | Around fields. Empty if quotes have no meaning |
| `header` | `true` | The first row holds the column names |
| `columns` | | Column names, for files without a header |
| `skip_rows` | `0` | Lines to leave out at the top of each file |
| `null` | empty | What stands for no value: a text, or a list of them |
| `quoted_null` | `false` | Treat it as no value inside quotes too |
| `types` | | Types of columns, like `{ price: "decimal(12,2)" }` |
| `infer_types` | `true` | Work out the other types. If `false`, they are text |
| `sample_rows` | `10000` | How many rows to look at for that. `0` for all |
| `key` | | The columns that identify a row, for `merge` |

`types` and `key` apply to all streams, or are given for each:

```yaml part
types: { orders: { price: "decimal(12,2)" }, items: { code: text } }
key:   { orders: id, items: [order_id, line] }
```

## Settings for writing

| Setting | Default | Meaning |
|---|---|---|
| `path` | required | A folder, or a file like `out/{stream}.csv` |
| `delimiter` | `,` | Between fields. A tab for `.tsv` files |
| `quote` | `"` | Around fields that need it |
| `header` | `true` | Write the column names first |
| `null` | empty | What to write for no value |
| `compression` | from the file name | `none`, `gzip` or `zstd` |

## Types

You can set `text`, `bool`, `smallint`, `int`, `bigint`, `real`, `double`, `decimal(12,2)`, `numeric`, `date`, `time`, `timestamp`, `timestamptz`, `uuid`, `json` and `binary`.

Without a type, Elver finds true and false, whole numbers, floats, dates and timestamps, and only if nothing is lost. Everything else stays text: `007`, `1.10`, `01/02/2024`.

## Good to know

- **Set `decimal` for money.** Otherwise amounts are read as floats.
- **A value that does not fit is never changed.** Its row is rejected, and the load fails unless `max_rejected` allows it.
- **An empty field is no value.** An empty field in quotes is empty text.
- **One large compressed file is read by one lane.** Several smaller ones are faster.
- **Files must be UTF-8.**
- **Keep the folder `.elver`** next to the files you write. It says what is already there.
