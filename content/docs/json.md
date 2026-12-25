title: JSON
description: Read and write JSON Lines and JSON arrays with Elver: nested objects, types and every setting.
kind: docs
lead: Reads and writes JSON files: one object on each line, or an array of objects. Plain, or compressed with gzip or zstd.
about: lines, arrays, nested objects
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
| `data/orders.json` | `orders` |
| `data` | One for each file, and one for each subfolder with all files in it |
| `data/2026-*.json` | One for each file that matches |

- **`stream: orders`** loads everything the path finds as one table.
- **Folders are searched** for `.ndjson`, `.jsonl` and `.json`, also with `.gz` or `.zst` after it. Names that start with a dot are left out.

## Records and columns

- **Each key of an object is a column.** Objects and lists inside it become one JSON column, unchanged.
- **A missing key is no value,** the same as `null`.
- **A key that first appears after the sampled rows** has no column, so its row is rejected. Set its type, or `sample_rows: 0`.
- **A key that is there twice** in one object rejects the row.

## The answer of an API

If the list is inside an object, such as `{"data": {"items": [...]}}`, say where.

```yaml part
from:
  json:
    path: answer.json
    records: data.items
```

## Types

| Values in the first 10,000 rows | Type |
|---|---|
| `true`, `false` | `bool` |
| Whole numbers | `bigint` |
| Other numbers | `double` if it holds each one exactly, or else `numeric` |
| Text | `date`, `timestamp` or `timestamptz` if all values are, or else `text` |
| Objects, lists and mixed kinds | `json` |

Set `decimal` for money. [All types you can set](types.html#types-you-can-set-for-files).

```yaml part
from:
  json:
    path: data
    types: { orders: { total: "decimal(12,2)" } }
```

A value that does not fit is never changed. Its row is rejected, with the file, the line and the column.

## Only new files

`read: resume` remembers each file by its name, size and time of change.

- **A file that changes after it was loaded** is an error, because its rows would be loaded twice. Put new rows in new files.
- **Write a file under another name first,** and rename it when it is complete.
- **Loaded files can be deleted.**

## Where files are written

| `path` | Result |
|---|---|
| `out` | A folder for each table: `out/orders/orders-000001.ndjson`, and one more file for each load that adds rows |
| `out/{stream}.json` | One file for each table |
| `out/orders.json` | One file, for one table |

- **A load appears in one step,** when it is complete.
- **Keep the folder `.elver`** next to the files. It says what is already there.
- **A replace refuses** if the folder holds files that Elver did not write.

## How values are written

| Type | In the file |
|---|---|
| Whole numbers and decimals | A number with all its digits. Some programs round those with more than 15 |
| Dates and times | `"2026-01-31"`, `"10:30:00"`, `"2026-01-31T10:30:00Z"` |
| JSON | The value itself |
| Bytes | Text such as `"\\x00ff"` |
| Floats without a number | `"NaN"`, `"Infinity"`, `"-Infinity"` |

## Speed

A large file with one object on each line is read in several parts at once. A list, or a compressed file, is read from start to end. One record can have up to 128 MB.

## Settings for reading

Each with an example and what it changes.

@settings json read

## Settings for writing

Each with an example and what it changes.

@settings json write
