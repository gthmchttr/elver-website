title: Parquet
description: Read and write Parquet files with Elver: folders, types, compression and every setting.
kind: docs
lead: Reads and writes Parquet files. They hold their own types, so nothing has to be guessed.
about: folders, types, row groups
---
{{routes}}

## What it can do

@support parquet

## Which tables a path gives

| `path` | Tables |
|---|---|
| `data/orders.parquet` | `orders` |
| `data` | One for each file, and one for each subfolder with all files in it |
| `data/2026-*.parquet` | One for each file that matches |

- **`stream: orders`** loads everything the path finds as one table.
- **Folders are searched** for `.parquet`, `.parq` and `.pq`. Names that start with a dot are left out.
- **Values that are only in folder names,** such as `year=2026/`, are not loaded.

## Files with different columns

- **Columns are matched by name,** in any order. A column that a file lacks is empty for its rows.
- **If the types differ,** the wider one is used. If neither holds all values, the load fails.

## Types when reading

| In the file | Type |
|---|---|
| Whole numbers up to 64 bits | `smallint`, `int` or `bigint`, whichever holds them all |
| Unsigned 64 bits | `decimal(20,0)` |
| Decimal | `decimal` up to 38 digits, or else `numeric` |
| Timestamp | `timestamptz` if it is in UTC, or else `timestamp` |
| List, struct, map | `json` |
| Interval | `text` |

- **Times finer than a microsecond** make a bad row, unless you set [`nanoseconds`](#read-nanoseconds).
- **Times of the old type `INT96`** are read to the microsecond.
- **`NaN` and infinity** inside a list, struct or map make a bad row, because JSON has no such numbers.

## Types when writing

Each column keeps its type, and JSON and UUIDs are marked as such. `numeric` without a precision is written as text, because Parquet decimals have a fixed one. Elver reads it back as `numeric`.

## Only new files

`read: resume` remembers each file by its name, size and time of change.

- **A file that changes after it was loaded** is an error, because its rows would be loaded twice. Put new rows in new files.
- **Write a file under another name first,** and rename it when it is complete.
- **Loaded files can be deleted.**

## Only newer rows

With a cursor, such as `read: { cursor: updated_at }`, Elver skips the row groups whose statistics show that they hold nothing new.

## Where files are written

| `path` | Result |
|---|---|
| `out` | A folder for each table: `out/orders/orders-000001.parquet`, and one more file for each load that adds rows |
| `out/{stream}.parquet` | One file for each table |
| `out/orders.parquet` | One file, for one table |

- **A load appears in one step,** when it is complete.
- **Keep the folder `.elver`** next to the files. It says what is already there.
- **A replace refuses** if the folder holds files that Elver did not write.
- **Replacing a folder** needs a file system that can swap two folders, such as ext4, XFS or Btrfs. On others, use `out/{stream}.parquet`.
- **A new column** is only in new files. DuckDB reads old and new ones together with `union_by_name`.

## Speed

Row groups are read at the same time, and a large one is divided between lanes. Only the columns you load are read.

While writing, each lane keeps one row group in memory. Set [`row_group_rows`](#write-row-group-rows) lower to use less.

## Compression

Files compressed with snappy, zstd, gzip, brotli or lz4 can be read. Encrypted ones cannot.

## Settings for reading

Each with an example and what it changes.

@settings parquet read

## Settings for writing

@settings parquet write
