title: CSV
description: Read and write CSV files with Elver: folders, compression, types and every setting.
kind: docs
lead: Reads and writes CSV files, plain or compressed with gzip or zstd.
about: folders, types, compression
---
## Settings at a glance

Each name leads to what it does, what it accepts and an example.

@glance csv

## What it can do

@support csv

## Which tables a path gives

| `path` | Tables |
|---|---|
| `data/orders.csv` | `orders` |
| `data` | One for each file, and one for each subfolder with all files in it |
| `data/2026-*.csv` | One for each file that matches |

- **`stream: orders`** loads everything the path finds as one table.
- **Folders such as `country=IN`** do not make tables of their own. Their files belong to the folder above, and `country` is a column. [`partitions: false`](#read-partitions) turns this off.
- **Folders are searched** for `.csv`, `.tsv` and `.txt`, also with `.gz` or `.zst` after it. Names that start with a dot are left out.
- **Files of one table may differ in their columns.** They are matched by name, and a column that a file lacks is empty for its rows.

## What a file has to look like

- **UTF-8,** with or without a byte order mark. Lines end in LF or CRLF.
- **A field in quotes** may hold delimiters, line breaks and doubled quotes.
- **An empty field is no value.** An empty field in quotes is empty text.
- **A quote that is never closed** always fails the load.

A file without a header needs names for its columns:

```yaml part
from:
  csv:
    path: data
    header: false
    columns: [id, name, total]
```

## Types

Without a type, Elver looks at the first 10,000 rows. It finds true and false, whole numbers, floats, dates such as `2026-01-31`, and timestamps, and only if nothing is lost. Everything else stays text: `007`, `1.10`, `01/02/2026`.

Set `decimal` for money, and `text` for codes that look like numbers. [All types you can set](types.html#types-you-can-set-for-text-files-and-excel).

```yaml part
from:
  csv:
    path: data
    types: { orders: { total: "decimal(12,2)", code: text } }
```

## When a value does not fit

It is never rounded, cut or turned into nothing. The load stops and names the file, the line and the column.

@output files-bad

Correct the file and run again, allow some bad rows with `max_rejected: 10`, or save them with `errors: true`. [Bad rows](bad-rows.html) shows how.

A row with fewer fields than the others is a bad row too, unless [`short_rows`](#read-short-rows) says otherwise.

## Only new files

`read: resume` remembers each file by its name, size and time of change.

- **A file that changes after it was loaded** is an error, because its rows would be loaded twice. Put new rows in new files.
- **Write a file under another name first,** and rename it when it is complete.
- **Loaded files can be deleted.**

## Where files are written

| `path` | Result |
|---|---|
| `out` | A folder for each table: `out/orders/orders-000001.csv`, and one more file for each load that adds rows |
| `out/{schema}/{table}` | A folder for each schema, and one for each table in it |
| `out/{stream}.csv` | One file for each table |
| `out/orders.csv` | One file, for one table |

- **A load appears in one step,** when it is complete.
- **Keep the folder `.elver`** next to the files. It says what is already there.
- **A replace refuses** if the folder holds files that Elver did not write.
- **Replacing a folder,** or adding several files to it at once, needs a file system that can swap two folders, such as ext4, XFS, Btrfs or APFS. On others, use `out/{stream}.csv`.

## Folders for values, and several files

```yaml part
to:
  csv:
    path: "out/{schema}/{table}"
    partition_by: [country, month(day)]
    max_file_size: 256MB
```

This writes files such as `out/public/orders/country=IN/day_month=2026-01/public.orders-000001.csv`. DuckDB, Spark and others read such folders, and so does Elver.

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

`path` can also be an address such as `s3://acme-lake/orders`, to read and to write. RustFS and MinIO work, and as beta also Amazon S3, Google Cloud Storage, Azure, Cloudflare R2, and one file at an `https://` address to read. [Stores, logins and limits](cloud.html).

## Speed

One large plain file is read in several parts at once. A compressed file is read from start to end, so several smaller ones are faster than a large one.

@speed csv

[How it was measured](speed.html).

## Settings for reading

@settings csv read

## Settings for writing

@settings csv write

## With other connectors

{{routes}}
