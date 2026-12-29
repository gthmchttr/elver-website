title: Parquet
description: Read and write Parquet files with Elver: folders, types, compression and every setting.
kind: docs
lead: Reads and writes Parquet files. They hold their own types, so nothing has to be guessed.
about: GeoParquet, geometry, WKB, maps, folders, types, row groups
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
- **Folders such as `country=IN`** do not make tables of their own. Their files belong to the folder above, and `country` is a column. [`partitions: false`](#read-partitions) turns this off.
- **Folders are searched** for `.parquet`, `.parq` and `.pq`. Names that start with a dot are left out.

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
- **Bytes inside a list, struct or map** become `\x` and hex, as text in the JSON.

## Types when writing

Each column keeps its type, and JSON and UUIDs are marked as such. `numeric` without a precision is written as text, because Parquet decimals have a fixed one. Elver reads it back as `numeric`.

## GeoParquet

> **Newer than version 0.1.0.** Until the next release, [build the connector from source](install.html#build-from-source).

Name the column that holds geometries, and the files are [GeoParquet](https://geoparquet.org) 1.1. GeoPandas, GDAL and other programs then find the geometries and the area they cover.

```yaml part
to:
  parquet:
    path: places
    geometry: geometry
```

- **The column has to be binary, with geometries as WKB.** In PostGIS, `ST_AsBinary` makes them. EWKB is refused. If a value is no geometry, the load fails.
- **Coordinates are longitude and latitude** unless you set [`crs`](#write-crs) to the whole definition of another system. JSON can go into the pipeline file as it is, and `python3 -c "import pyproj; print(pyproj.CRS('EPSG:27700').to_json())"` prints it. Elver does not convert coordinates.
- **Reading GeoParquet** gives the geometries as they are stored: WKB as bytes, other kinds as JSON. The coordinate system is not passed on. Set `geometry` and `crs` again to write another GeoParquet file.

## Only new files

`read: resume` remembers each file by its name, size and time of change.

- **A file that changes after it was loaded** is an error, because its rows would be loaded twice. Put new rows in new files.
- **Write a file under another name first,** and rename it when it is complete.
- **Loaded files can be deleted.**

## Only newer rows

With a cursor, such as `read: { cursor: updated_at }`, Elver skips the row groups whose statistics or folder names show that they hold nothing new.

## Where files are written

| `path` | Result |
|---|---|
| `out` | A folder for each table: `out/orders/orders-000001.parquet`, and one more file for each load that adds rows |
| `out/{schema}/{table}` | A folder for each schema, and one for each table in it |
| `out/{stream}.parquet` | One file for each table |
| `out/orders.parquet` | One file, for one table |

- **A load appears in one step,** when it is complete.
- **Keep the folder `.elver`** next to the files. It says what is already there.
- **A replace refuses** if the folder holds files that Elver did not write.
- **Replacing a folder,** or adding several files to it at once, needs a file system that can swap two folders, such as ext4, XFS, Btrfs or APFS. On others, use `out/{stream}.parquet`.
- **A new column** is only in new files. DuckDB reads old and new ones together with `union_by_name`.

## Folders for values, and several files

```yaml part
to:
  parquet:
    path: "out/{schema}/{table}"
    partition_by: [country, month(day)]
    max_file_size: 256MB
```

This writes files such as `out/public/orders/country=IN/day_month=2026-01/public.orders-000001.parquet`. DuckDB, Spark and others read such folders, and so does Elver.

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

Row groups are read at the same time, and a large one is divided between lanes. Only the columns you load are read.

While writing, each lane keeps one row group in memory. Set [`row_group_rows`](#write-row-group-rows) lower to use less.

@speed parquet

[How it was measured](speed.html).

## Compression

Files compressed with snappy, zstd, gzip, brotli or lz4 can be read. Encrypted ones cannot.

## Settings for reading

Each with an example and what it changes.

@settings parquet read

## Settings for writing

@settings parquet write
