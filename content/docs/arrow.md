title: Arrow
description: Read and write Arrow IPC files, also called Feather, with Elver: folders, types, compression and every setting.
kind: docs
lead: Reads and writes Arrow IPC files, also called Feather V2. They hold their own types, so nothing has to be guessed.
about: Arrow IPC, Feather, pyarrow, Polars, batches, types
---
{{routes}}

There is no download of this connector yet. [Build it from source](install.html#build-from-source).

## What it can do

@support arrow

## Two forms of Arrow

- **The file form** has a footer that says where each batch is, so it can be read in parts.
- **The stream form** has no footer. It is what programs send each other.

Elver reads both, whatever the name of the file says. [`format`](#write-format) chooses which one it writes.

## Which tables a path gives

| `path` | Tables |
|---|---|
| `data/orders.arrow` | `orders` |
| `data` | One for each file, and one for each subfolder with all files in it |
| `data/2026-*.arrow` | One for each file that matches |

- **`stream: orders`** loads everything the path finds as one table.
- **Folders such as `country=IN`** do not make tables of their own. Their files belong to the folder above, and `country` is a column. [`partitions: false`](#read-partitions) turns this off.
- **Folders are searched** for `.arrow`, `.ipc` and `.feather`. Names that start with a dot are left out.

## Files with different columns

- **Columns are matched by name,** in any order. A column that a file lacks is empty for its rows.
- **If the types differ,** the wider one is used. If neither holds all values, the load fails.

## Types when reading

| In the file | Type |
|---|---|
| Whole numbers up to 64 bits | `smallint`, `int` or `bigint`, whichever holds them all |
| Unsigned 64 bits | `decimal(20,0)` |
| Half, float, double | `real`, `real`, `double` |
| Decimal | `decimal` up to 38 digits, or else `numeric` |
| String, large string, string view | `text` |
| JSON, UUID | `json`, `uuid` |
| Other bytes | `binary` |
| Date, time | `date`, `time` |
| Timestamp | `timestamptz` if it has a time zone, or else `timestamp` |
| Dictionary, run-end encoded | The type of its values |
| List, struct, map | `json` |
| Interval, duration, null | `text` |

- **A type that is none of these,** such as a union, refuses the file and names the column.
- **Times finer than a microsecond** make a bad row, unless you set [`nanoseconds`](#read-nanoseconds).
- **A date in milliseconds** that has a time of day makes a bad row.
- **`NaN` and infinity** inside a list, struct or map make a bad row, because JSON has no such numbers.
- **Bytes inside a list, struct or map** become `\x` and hex, as text in the JSON.
- **A stream whose schema changes part-way** is refused. Split it where it changes.

## Types when writing

Each column keeps its type, and JSON and UUIDs are marked as such. `numeric` without a precision is written as text, because Arrow decimals have a fixed one. Elver reads it back as `numeric`. Columns are not dictionary-encoded.

## Only new files

`read: resume` remembers each file by its name, size and time of change.

- **A file that changes after it was loaded** is an error, because its rows would be loaded twice. Put new rows in new files.
- **Write a file under another name first,** and rename it when it is complete.
- **Loaded files can be deleted.**

## Only newer rows

With a cursor, such as `read: { cursor: updated_at }`, all files are read and the rows after the last value are kept. A file says nothing about the values in its batches, so Elver reads that column to find the highest one.

## Where files are written

| `path` | Result |
|---|---|
| `out` | A folder for each table: `out/orders/orders-000001.arrow`, and one more file for each load that adds rows |
| `out/{schema}/{table}` | A folder for each schema, and one for each table in it |
| `out/{stream}.arrow` | One file for each table |
| `out/orders.arrow` | One file, for one table |

- **A load appears in one step,** when it is complete.
- **Keep the folder `.elver`** next to the files. It says what is already there.
- **A replace refuses** if the folder holds files that Elver did not write.
- **Replacing a folder,** or adding several files to it at once, needs a file system that can swap two folders, such as ext4, XFS, Btrfs or APFS. On others, use `out/{stream}.arrow`.
- **A new column** is only in new files. Elver reads old and new ones together. Other programs may need to be told.

## Folders for values, and several files

```yaml part
to:
  arrow:
    path: "out/{schema}/{table}"
    partition_by: [country, month(day)]
    max_file_size: 256MB
```

This writes files such as `out/public/orders/country=IN/day_month=2026-01/public.orders-000001.arrow`. Polars, pyarrow and others read such folders, and so does Elver.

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

`path` can also be an address such as `s3://acme-lake/orders`, to read and to write. RustFS and MinIO work, and as beta also Amazon S3, Google Cloud Storage, Azure, Cloudflare R2, and one file at an `https://` address to read. A large file on the web needs a server that can send parts of it. [Stores, logins and limits](cloud.html).

## Speed

Batches are read at the same time, in both forms. Only the columns you load are decoded. A batch is not divided between lanes, so a file of many batches is read faster than a file with one. [`batch_rows`](#write-batch-rows) sets their size.

A file that is compressed as a whole, such as `orders.arrow.gz`, is refused. Arrow compresses the batches inside the file, and every form of that is read.

@speed arrow

[How it was measured](speed.html).

## Settings for reading

Each with an example and what it changes.

@settings arrow read

## Settings for writing

@settings arrow write
