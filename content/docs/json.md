title: JSON
description: Read and write JSON Lines and JSON arrays with Elver: GeoJSON, nested objects, types and every setting.
kind: docs
lead: Reads and writes JSON files: one object on each line, an array of objects, or GeoJSON. Plain, or compressed with gzip or zstd.
about: lines, arrays, nested objects, GeoJSON, geometry, maps
---
{{routes}}

## What it can do

@support json

## Which tables a path gives

| `path` | Tables |
|---|---|
| `data/orders.json` | `orders` |
| `data` | One for each file, and one for each subfolder with all files in it |
| `data/2026-*.json` | One for each file that matches |

- **`stream: orders`** loads everything the path finds as one table.
- **Folders such as `country=IN`** do not make tables of their own. Their files belong to the folder above, and `country` is a column. [`partitions: false`](#read-partitions) turns this off.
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

## GeoJSON

> **Newer than version 0.1.0.** Until the next release, [build the connector from source](install.html#build-from-source).

A file that ends in `.geojson` is read as GeoJSON. Any other file is with `format: geojson`. Each feature becomes a row:

- **`properties`** become the columns.
- **`geometry`** becomes a column with JSON, as it is in the file. Set `geometry` to give the column another name.
- **`id`** becomes the column `id`, if features have one.

```yaml part
from:
  json: { path: places.geojson }
```

A geometry with a wrong type or shape is a [bad row](bad-rows.html). Elver does not check whether rings are closed, or whether coordinates are longitude and latitude. The old member `crs` is left out, so coordinates are loaded as they are.

To write GeoJSON, set the format. The column `geometry` must hold GeoJSON geometries, as JSON or text:

```yaml part
to:
  json: { path: "out/{stream}.geojson", format: geojson }
```

A column `id` becomes the id of the feature, and all other columns its properties.

## Types

| Values in the first 10,000 rows | Type |
|---|---|
| `true`, `false` | `bool` |
| Whole numbers | `bigint` |
| Other numbers | `double` if it holds each one exactly, or else `numeric` |
| Text | `date`, `timestamp` or `timestamptz` if all values are, or else `text` |
| Objects, lists and mixed kinds | `json` |

Set `decimal` for money. [All types you can set](types.html#types-you-can-set-for-text-files-and-excel).

```yaml part
from:
  json:
    path: data
    types: { orders: { total: "decimal(12,2)" } }
```

A value that does not fit is never changed. Its row is a [bad row](bad-rows.html), reported with the file, the line and the column.

## Only new files

`read: resume` remembers each file by its name, size and time of change.

- **A file that changes after it was loaded** is an error, because its rows would be loaded twice. Put new rows in new files.
- **Write a file under another name first,** and rename it when it is complete.
- **Loaded files can be deleted.**

## Where files are written

| `path` | Result |
|---|---|
| `out` | A folder for each table: `out/orders/orders-000001.ndjson`, and one more file for each load that adds rows |
| `out/{schema}/{table}` | A folder for each schema, and one for each table in it |
| `out/{stream}.json` | One file for each table |
| `out/orders.json` | One file, for one table |

- **A load appears in one step,** when it is complete.
- **Keep the folder `.elver`** next to the files. It says what is already there.
- **A replace refuses** if the folder holds files that Elver did not write.
- **Replacing a folder,** or adding several files to it at once, needs a file system that can swap two folders, such as ext4, XFS, Btrfs or APFS. On others, use `out/{stream}.json`.

## How values are written

| Type | In the file |
|---|---|
| Whole numbers and decimals | A number with all its digits. Some programs round those with more than 15 |
| Dates and times | `"2026-01-31"`, `"10:30:00"`, `"2026-01-31T10:30:00Z"` |
| JSON | The value itself |
| Bytes | Text such as `"\\x00ff"` |
| Floats without a number | `"NaN"`, `"Infinity"`, `"-Infinity"` |

## Folders for values, and several files

```yaml part
to:
  json:
    path: "out/{schema}/{table}"
    partition_by: [country, month(day)]
    max_file_size: 256MB
```

This writes files such as `out/public/orders/country=IN/day_month=2026-01/public.orders-000001.ndjson`. DuckDB, Spark and others read such folders, and so does Elver.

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

A large file with one object on each line is read in several parts at once. A list, or a compressed file, is read from start to end. One record can have up to 128 MB.

@speed json

[How it was measured](speed.html).

## Settings for reading

Each with an example and what it changes.

@settings json read

## Settings for writing

Each with an example and what it changes.

@settings json write
