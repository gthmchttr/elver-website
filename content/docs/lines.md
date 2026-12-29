title: Fixed-width and logfmt
description: Read and write fixed-width files and logfmt with Elver: columns and widths, keys, types and every setting.
kind: docs
lead: Reads and writes files with one row on each line: fixed-width files and logfmt, plain, gzip or zstd.
about: fixed width, fixed-width, fwf, flat files, mainframe, logfmt, log files, key=value
---
{{routes}}

There is no download of this connector yet. [Build it from source](install.html#build-from-source).

## The two formats

**A fixed-width file** gives every column a number of characters:

```text title="ledger.fwf"
id      name                total
00000001 Ann                       12.50
00000002 Zoë                        3.00
```

```yaml title="ledger.yaml"
from:
  lines:
    path: ledger.fwf
    header: true
    columns: [id: 8, _: 1, name: 20, total: 12]
to: { parquet: { path: out } }
streams: [ledger]
```

**A logfmt file** holds pairs of a key and a value:

```text title="app.logfmt"
time=2026-01-31T10:30:00Z level=info msg="order \"A-7\" paid" total=12.50 retry
```

```yaml title="app.yaml"
from: { lines: { path: app.logfmt } }
to: { duckdb: { path: warehouse.db } }
streams: [app]
```

[`format`](#read-format) is `fixed` or `logfmt`. A file needs it unless its name ends in `.fwf` or `.logfmt`, also with `.gz` or `.zst` after that. A folder, or a pattern like `logs/*`, needs it too. All tables of one side have the same format.

## What it can do

@support lines

## Which tables a path gives

| `path` | Tables |
|---|---|
| `data/orders.fwf` | `orders` |
| `data` | One for each file, and one for each subfolder with all files in it |
| `data/orders-*.fwf`, `data/**/*.log` | One for each file that matches |

- **`stream: orders`** loads everything the path finds as one table.
- **Folders such as `country=IN`** are a column `country`. [`partitions: false`](#read-partitions) turns this off.
- **Folders are searched** for `.fwf`, `.txt` and `.dat` with `format: fixed`, and for `.logfmt`, `.log` and `.txt` with `format: logfmt`, also with `.gz` or `.zst` after that.
- **[Standard input and output](pipes.html)** work with `path: "-"`. Set `format`.

## Fixed-width files

[`columns`](#read-columns) lists the names and their widths, in the order they have on the line. `_: 1` leaves a gap. Widths are characters, not bytes: `Zoë` is three wide.

- **Spaces and tabs around a value** are left out.
- **A blank column** is null.
- **A line that ends where a column ends** has null in the columns after that.
- **A line that ends inside a column** is a bad row, as it may have been cut off. [`short_rows`](#read-short-rows) can take what is there.
- **Text after the last column** makes a bad row. [`long_rows`](#read-long-rows) can leave it out.
- **Empty lines** are skipped. A line of blanks is a row.

## logfmt

Each key is a column.

- **A value without quotes** ends at the next space or tab.
- **A value in quotes** has the escapes of JSON, such as `\"` and `\n`.
- **A key without `=`** is `true`.
- **Null** is a key that is not there, or `key=`. `key=""` is empty text.
- **A key that is not among the first rows** rejects its row. Set its type in `types`, or `sample_rows: 0`.
- **A key that is there twice** rejects the row, unless [`duplicate_keys`](#read-duplicate-keys) says otherwise.

## Types

Without a type, Elver looks at the first 10,000 rows, and never chooses a type that changes what a value says: `007` stays text. [All types you can set](types.html#types-you-can-set-for-text-files-and-excel).

A later value that does not fit is never rounded, cut or turned into null. Its row is a bad row. Saved bad rows are logfmt files.

## Writing

A folder, or a path without the ending `.fwf` or `.logfmt`, needs `format`.

**Nothing is written that would read back as something else.** Such a value fails the load.

**Fixed-width.** Numbers are aligned to the right, everything else to the left. Without [`columns`](#write-columns), the widths come from the types, one after another without gaps:

| Type | Width |
|---|---|
| `bool` | 5 |
| `smallint`, `int`, `bigint` | 6, 11, 20 |
| `real`, `double` | 17, 25 |
| `decimal` | as its digits need |
| `date`, `time` | 14, 15 |
| `timestamp`, `timestamptz` | 29, 30 |
| `uuid` | 36 |
| `text`, `json`, `binary`, `numeric` | no widest value: set `columns` |

With `header`, a column is at least as wide as its name. The load fails for a value wider than its column, a value that begins or ends with a space or tab or holds a line break, and a value that is the same as `null`, such as empty text.

**logfmt.** A value is quoted if it is empty or holds a space, a control character, `"` or `=`. Null leaves the key out.

## Size and speed

- **A line** can have up to 128 MB. Files must be UTF-8.
- **Large plain files** are read in several parts at a time. A compressed file is read by one lane.

10 million rows, best of three runs:

| Route | Tool | Time | CPU | Memory |
|---|---|---|---|---|
| Fixed-width to Parquet | **Elver** | 1.37 s | 4.9 s | 163 MB |
| | DuckDB | 3.26 s | 12.1 s | 673 MB |
| logfmt to Parquet | **Elver** | 1.10 s | 4.1 s | 160 MB |
| | DuckDB | 10.75 s | 42.0 s | 499 MB |
| Parquet to fixed-width | **Elver** | 1.06 s | 3.0 s | 194 MB |
| | DuckDB | 2.92 s | 10.1 s | 753 MB |
| Parquet to logfmt | **Elver** | 1.00 s | 2.6 s | 190 MB |
| | DuckDB | 2.26 s | 7.4 s | 968 MB |

## Only new files

`read: resume` remembers each file by its name, size and time of change.

- **A file that changes after it was loaded** is an error, because its rows would be loaded twice. Put new rows in new files.
- **Write a file under another name first,** and rename it when it is complete.
- **Loaded files can be deleted.**

## Where files are written

| `path` | Result |
|---|---|
| `out` | A folder for each table: `out/orders/orders-000001.logfmt`, and one more file for each load that adds rows |
| `out/{schema}/{table}` | A folder for each schema, and one for each table in it |
| `out/{stream}.logfmt` | One file for each table |

- **A load appears in one step,** when it is complete.
- **Keep the folder `.elver`** next to the files. It says what is already there.
- **A replace refuses** if the folder holds files that Elver did not write.

## Folders for values, and several files

```yaml part
to:
  lines:
    format: logfmt
    path: "out/{schema}/{table}"
    partition_by: [country, month(day)]
    max_file_size: 256MB
```

This writes files such as `out/public/orders/country=IN/day_month=2026-01/public.orders-000001.logfmt`.

| `partition_by` | Folder | Columns it takes |
|---|---|---|
| `country` | `country=IN` | All but floats, JSON and binary |
| `year(day)` | `day_year=2026` | Dates and timestamps |
| `month(day)` | `day_month=2026-01` | Dates and timestamps |
| `day(at)` | `at_day=2026-01-31` | Dates and timestamps |
| `hour(at)` | `at_hour=2026-01-31 10` | Timestamps |

- **A column like `country`** is in the name of the folder and not in the files. With `month(day)`, `day` stays in the files.
- **No value** is `__HIVE_DEFAULT_PARTITION__`.
- **Choose columns with few values.** Each folder gets at least one file for each load.
- **To add rows with another `partition_by`,** use `write: replace` or another path.
- **On most Macs,** `country=IN` and `country=in` are the same folder. A load with both is refused there.
- **`max_file_rows`** is exact. Files come out close to `max_file_size`. Whichever is reached first begins a new file.

## In a cloud or on the web

`path` can also be an address such as `s3://acme-lake/orders`, to read and to write. RustFS and MinIO work, and as beta also Amazon S3, Google Cloud Storage, Azure, Cloudflare R2, and one file at an `https://` address to read. In a folder there, a file that replaces the only one gets a new name. [Stores, logins and limits](cloud.html).

## Settings for reading

Each with an example and what it changes.

@settings lines read

## Settings for writing

@settings lines write
