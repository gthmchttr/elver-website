title: Iceberg
description: Read and write Apache Iceberg tables of a REST catalog with Elver: append, replace and merge, new rows by snapshot, refusals, types and every setting.
kind: docs
lead: Reads and writes Apache Iceberg tables of a REST catalog.
about: also Apache Iceberg, lakehouse, REST catalog, Polaris, Lakekeeper, Nessie, Unity Catalog, Spark, PyIceberg
---
> **Beta.** Tested with Apache's own test catalog, not yet with others.

## Settings at a glance

Each name leads to what it does, what it accepts and an example.

@glance iceberg

## What it can do

@support iceberg

`merge` works in tables of format version 2, and so do deletes of CDC (change data capture). Each table commits on its own, so several tables are not committed together. There is no `where` yet.

## What is tested

- **The catalog:** Apache's own test catalog. Elver speaks the Iceberg REST protocol, which Polaris, Lakekeeper, Nessie and Unity Catalog offer. It is not yet tested with them.
- **The files:** on this machine, in RustFS, and in Azurite, which acts like Azure. Amazon S3, Azure and other stores are not tested.
- **Not supported:** AWS Glue and S3 Tables, which want signed requests, catalogs that sign each request for a file, and tokens for Google Cloud Storage from the catalog.

## The catalog

`catalog` is the address of the catalog. Set `token` to log in with a bearer token, or `client_id` and `client_secret` to get tokens by OAuth.

```yaml part
to:
  iceberg:
    catalog: https://catalog.example.com/api/catalog
    warehouse: lake
    namespace: sales
    client_id: elver
    client_secret: "${CATALOG_SECRET}"
```

A stream `orders` is the table `orders` in the namespace of the setting `namespace`, and `raw.orders` is the one in `raw`. A namespace within another is written with dots: set `namespace: sales.raw`.

**The files** of the tables are read and written directly. If the catalog gives out logins for them, Elver uses them and renews them. It can do so for S3 and compatible stores, and for Azure. Otherwise the login comes from [`storage`](cloud.html#settings), at the top of the pipeline file. An `endpoint` or `region` there comes before that of the catalog.

## Load Postgres into Iceberg

This keeps a copy of two Postgres tables up to date. Each run loads the rows whose `updated_at` is new, updates those that exist and adds the others. The key is the primary key in Postgres.

```yaml title="orders.yaml"
from: { postgres: { url: "${PG_URL}" } }
to:
  iceberg:
    catalog: http://localhost:8181
    allow_http: true
    namespace: warehouse
streams: [orders, customers]
settings: { read: { cursor: updated_at }, write: merge }
```

```sh title="In your shell"
export PG_URL=postgres://user:password@localhost:5432/shop
elver run orders.yaml
```

The catalog here runs on this machine and has no login. The runs and their output are on [Postgres to Iceberg](postgres-to-iceberg.html#changed).

PyIceberg reads the tables.

```python title="PyIceberg"
from pyiceberg.catalog import load_catalog

catalog = load_catalog("shop", type="rest", uri="http://localhost:8181")
catalog.load_table("warehouse.orders").scan().to_arrow()
```

## How rows are written

- **Namespaces and tables** that are missing are made. New tables have format version 2.
- **`append`** adds files.
- **`replace`** also removes all other files from the table. Older snapshots stay readable.
- **`merge`** marks the old rows as deleted in files of positions and adds the new ones. Deletes of CDC work the same way.
- **A table is loaded completely or not at all.** Each commit holds its receipt, so the next run knows what is there.
- **Other programs may write to the table.** If one commits first, an append is tried again, and a merge or a replace works out again which rows it replaces. If the columns or partitions changed, or others were faster 100 times in a row, the load fails and starts again.
- **A merge** reads only the columns of the key, and only of files and row groups that can hold a match. It is fastest if the files are divided or sorted by something in the key. The keys stay in memory until the commit.
- **New columns, nulls and wider types** are allowed in the commit that needs them: `int` becomes `bigint`, `real` becomes `double`, and a `decimal` gets more digits before the point.
- **Old snapshots and small files** stay until another program removes or joins them. So do the files of a run that was stopped.

## Resume from the last snapshot

A read is of one snapshot of the table. `read: resume` continues after the snapshot of the last load.

- **It loads the rows that were added.** Rows that another program only moved to other files are not loaded again.
- **It stops with `read in full again`** if rows were changed or deleted, if snapshots expired that were not loaded yet, or if the table went back to an older snapshot or was made again.

## What is refused

| The table or the file | What Elver refuses | What helps |
|---|---|---|
| Format version 1 | Loading into it | `ALTER TABLE t SET TBLPROPERTIES ('format-version' = '2')` in Spark |
| Format version 3 | `merge` | `append` or `replace` |
| A `partition_by` that is not the one of the table | Loading into it | Leave `partition_by` out |
| A default for a column that the load lacks | Loading into it | Load the column too |
| A null for an identifier field | The row | Identifier fields cannot be null |
| Encryption | Loading into it | Load into a table without it |
| Data files in Avro or ORC, format version 4, types such as `variant` or `geometry` | Reading it | |
| Rows from before a column with a default was added | Reading them | |

Without `namespace`, the tables of all namespaces are found. A table that cannot be read stops this, so set `namespace` if the catalog has one.

## Types when reading

| In Iceberg | Read as |
|---|---|
| `boolean`, `int`, `long`, `float`, `double`, `string`, `binary`, `date`, `time`, `uuid`, `decimal` | The same |
| `timestamptz`, `timestamp` | Timestamp in UTC, and without a zone |
| `fixed` | Binary |
| Struct, list, map | JSON |

## Types when writing

| Type | New column |
|---|---|
| True or false, text, binary, date, time, UUID | The same |
| 16-bit and 32-bit integers | `int` |
| 64-bit integer | `long` |
| Floats | `float`, `double` |
| Decimal | `decimal`. More than 38 digits are refused |
| Timestamp in UTC, timestamp | `timestamptz`, `timestamp`, in microseconds |
| Exact decimal text, JSON | `string` |

A table property `elver-type.<id of the column>` says which type a `string` column had. Elver reads it back as that type.

## Speed

Files and row groups are read at the same time. Only the columns you load are read.

@speed iceberg

[How it was measured](speed.html).

## Settings of the catalog

They go under `from` and under `to`.

@settings iceberg both

## Settings for reading

@settings iceberg read

## Settings for writing

@settings iceberg write

## With other connectors

{{routes}}
