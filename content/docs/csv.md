title: CSV
description: Read and write CSV files with Elver: folders, compression, types and every setting.
kind: docs
lead: Reads and writes CSV files, plain or compressed with gzip or zstd.
about: folders, types, compression
---
{{routes}}

## What it can do

| Mode | Supported |
|---|---|
| `read: full`, `cursor` | Yes |
| `read: resume` | Yes: loads the files that are new since the last run |
| `write: append` | Yes, in a folder. It adds a file |
| `write: replace` | Yes |
| `write: merge` | No: files have no keys, so a row cannot be found and changed |
| `together` | As a source. Files cannot be committed in one step |

## Which tables a path gives

| `path` | Tables |
|---|---|
| `data/orders.csv` | `orders` |
| `data` | One for each file, and one for each subfolder with all files in it |
| `data/2026-*.csv` | One for each file that matches |

- **`stream: orders`** loads everything the path finds as one table.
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

Set `decimal` for money, and `text` for codes that look like numbers. [All types you can set](types.html#types-you-can-set-for-files).

```yaml part
from:
  csv:
    path: data
    types: { orders: { total: "decimal(12,2)", code: text } }
```

## When a value does not fit

It is never rounded, cut or turned into nothing. The load stops and names the file, the line and the column.

@output files-bad

Correct the file and run again, or allow some bad rows with `max_rejected: 10`. Elver then loads the others and lists what it left out.

## Only new files

`read: resume` remembers each file by its name, size and time of change.

- **A file that changes after it was loaded** is an error, because its rows would be loaded twice. Put new rows in new files.
- **Write a file under another name first,** and rename it when it is complete.
- **Loaded files can be deleted.**

## Where files are written

| `path` | Result |
|---|---|
| `out` | A folder for each table: `out/orders/orders-000001.csv`, and one more file for each load that adds rows |
| `out/{stream}.csv` | One file for each table |
| `out/orders.csv` | One file, for one table |

- **A load appears in one step,** when it is complete.
- **Keep the folder `.elver`** next to the files. It says what is already there.
- **A replace refuses** if the folder holds files that Elver did not write.
- **Replacing a folder** needs a file system that can swap two folders, such as ext4, XFS or Btrfs. On others, use `out/{stream}.csv`.

## Speed

One large plain file is read in several parts at once. A compressed file is read from start to end, so several smaller ones are faster than a large one.

## Settings for reading

Each with an example and what it changes.

@settings csv read

## Settings for writing

Each with an example and what it changes.

@settings csv write
