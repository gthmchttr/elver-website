title: Avro
description: Read and write Avro files with Elver: folders, types, codecs and every setting.
kind: docs
lead: Reads and writes Avro files. Each file says which types its fields have, so nothing has to be guessed.
about: Avro, schema, codecs, snappy, unions, types
---
{{routes}}

There is no download of this connector yet. [Build it from source](install.html#build-from-source).

## What it can do

@support avro

## Which tables a path gives

| `path` | Tables |
|---|---|
| `data/orders.avro` | `orders` |
| `data` | One for each file, and one for each subfolder with all files in it |
| `data/2026-*.avro` | One for each file that matches |

- **`stream: orders`** loads everything the path finds as one table.
- **Folders such as `country=IN`** do not make tables of their own. Their files belong to the folder above, and `country` is a column. [`partitions: false`](#read-partitions) turns this off.
- **Folders are searched** for `.avro`, also with `.gz` or `.zst` after it. Names that start with a dot are left out.

## Files with different columns

- **Columns are matched by name,** in any order. A column that a file lacks is empty for its rows. Defaults in the schema are not used for it.
- **If the types differ,** the wider one is used. If neither holds all values, the load fails and names the file.

## Types when reading

The top of the schema has to be a record. Its fields are the columns. A field may be empty if its type is a union of `null` and one other type.

| In the file | Type |
|---|---|
| `boolean` | `bool` |
| `int`, `long` | `int`, `bigint` |
| `float`, `double` | `real`, `double` |
| `bytes`, `fixed` | `binary` |
| `string`, `enum` | `text` |
| `decimal` | `decimal` up to 38 digits, or else `numeric` |
| `big-decimal` | `numeric` |
| `date` | `date` |
| `time-millis`, `time-micros` | `time` |
| `timestamp-millis`, `timestamp-micros` | `timestamptz` |
| `local-timestamp-millis`, `local-timestamp-micros` | `timestamp` |
| `uuid` | `uuid` |
| `duration` | `text`, such as `P14M3DT3723.004S` |
| `null` | `text`, always empty |
| A union of several types | `json`, holding the value |
| `record`, `array`, `map` | `json` |

- **Times in nanoseconds** make a bad row if they are finer than a microsecond, unless you set [`nanoseconds`](#read-nanoseconds).
- **Inside JSON,** records and maps are objects, arrays are lists, and `bytes` become `\x` and hex, as text.
- **A value that does not fit its column,** such as a decimal with more digits than its schema allows, makes a bad row.
- **`NaN` and infinity** inside a record, array or map make a bad row, and so does a value nested more than 512 levels deep.
- **A corrupt file** fails the load and is never read in part.

## Compression

Blocks can be compressed with `deflate`, `snappy`, `zstd` or `xz`, or not at all. `bzip2` is refused. So is a block or a row larger than 256 MB.

A file compressed as a whole, such as `orders.avro.gz`, can be read too. It is read by one lane, so prefer compression inside the file for large ones.

## Types when writing

| Type | Written as |
|---|---|
| `bool` | `boolean` |
| `smallint`, `int` | `int` |
| `bigint` | `long` |
| `real`, `double` | `float`, `double` |
| `decimal(12,2)` | `bytes` with `decimal(12,2)` |
| `numeric` | `string`, marked as `numeric` |
| `text` | `string` |
| `json` | `string`, marked as `json` |
| `binary` | `bytes` |
| `date` | `int` with `date` |
| `time` | `long` with `time-micros` |
| `timestamptz` | `long` with `timestamp-micros` |
| `timestamp` | `long` with `local-timestamp-micros` |
| `uuid` | `string` with `uuid` |

- **Marks** are for Elver, which reads `numeric`, `json` and `smallint` back as such. Other programs read a string or an `int`.
- **Field names** in Avro may only hold letters, digits and `_`. A column such as `order id` is written as `order_x20_id`, with its own name beside it. Elver reads that back, and other programs see the new name.

## Only new files

`read: resume` remembers each file by its name, size and time of change.

- **A file that changes after it was loaded** is an error, because its rows would be loaded twice. Put new rows in new files.
- **Write a file under another name first,** and rename it when it is complete.
- **Loaded files can be deleted.**

## Only newer rows

With a cursor, such as `read: { cursor: updated_at }`, all files are read and the rows after the last value are kept. Avro files keep no statistics, so Elver reads that column to find the highest one.

## Where files are written

| `path` | Result |
|---|---|
| `out` | A folder for each table: `out/orders/orders-000001.avro`, and one more file for each load that adds rows |
| `out/{schema}/{table}` | A folder for each schema, and one for each table in it |
| `out/{stream}.avro` | One file for each table |
| `out/orders.avro` | One file, for one table |

- **A load appears in one step,** when it is complete.
- **Keep the folder `.elver`** next to the files. It says what is already there.
- **A replace refuses** if the folder holds files that Elver did not write.
- **Replacing a folder,** or adding several files to it at once, needs a file system that can swap two folders, such as ext4, XFS, Btrfs or APFS. On others, use `out/{stream}.avro`.
- **A new column** is only in new files. Elver reads old and new ones together. Other programs may need to be told.

## Folders for values, and several files

```yaml part
to:
  avro:
    path: "out/{schema}/{table}"
    partition_by: [country, month(day)]
    max_file_size: 256MB
```

This writes files such as `out/public/orders/country=IN/day_month=2026-01/public.orders-000001.avro`. Spark and others read such folders, and so does Elver.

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

Blocks are read and written by several lanes at the same time. Avro keeps rows together, so a whole block is read and unpacked even if you load only some columns.

While writing, each lane keeps one block in memory. Set [`block_rows`](#write-block-rows) lower to use less.

@speed avro

[How it was measured](speed.html).

## Settings for reading

Each with an example and what it changes.

@settings avro read

## Settings for writing

@settings avro write
