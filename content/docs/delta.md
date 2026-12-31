title: Delta Lake
description: Read and write Delta Lake tables with Elver: append, replace and merge, changes by version, refusals, types and every setting.
kind: docs
lead: Reads and writes Delta Lake tables, on this machine and in object stores.
about: also deltalake, lakehouse, Spark, Databricks, DuckDB, Change Data Feed, deletion vectors
---
## Settings at a glance

Each name leads to what it does, what it accepts and an example.

@glance delta

## What it can do

@support delta

`merge` works, and so do deletes of CDC (change data capture). Each table has a log of its own, so several tables are not committed together. There is no `where` yet.

## Which tables a path gives

`path` is a folder in which each table has a folder with its name. If `path` is a table itself, it is that one.

```yaml part
from:
  delta:
    path: s3://acme-lake/sales
    key: { orders: id }
```

**RustFS and MinIO** are tested as they are. Amazon S3, Google Cloud Storage, Azure and Cloudflare R2 are beta. A table cannot be on a web server. [Stores and logins](cloud.html).

## Load Postgres into a lake

This keeps a copy of two Postgres tables up to date. Each run loads the rows whose `updated_at` is new, updates those that exist and adds the others. The key is the primary key in Postgres.

```yaml title="orders.yaml"
from: { postgres: { url: "${PG_URL}" } }
to: { delta: { path: lake } }
streams: [orders, customers]
settings: { read: { cursor: updated_at }, write: merge }
```

```sh title="In your shell"
export PG_URL=postgres://user:password@localhost:5432/shop
elver run orders.yaml
```

For deletes too, use [`read: resume`](postgres-to-delta.html#follow). The runs and their output are on [Postgres to Delta Lake](postgres-to-delta.html#changed).

Spark and DuckDB read the tables in the folder.

```python title="Spark"
spark.read.format("delta").load("lake/orders").show()
```

```sh title="DuckDB, in your shell"
duckdb -c "SELECT count(*), sum(total) FROM delta_scan('lake/orders')"
```

## How rows are written

- **`append`** adds files.
- **`replace`** also removes all other files from the table. Older versions stay readable.
- **`merge`** marks the old rows as deleted in deletion vectors and adds the new ones. Deletes of CDC work the same way.
- **A table is loaded completely or not at all.** Each commit holds its receipt, so the next run knows what is there.
- **Other programs may write to the table.** If one commits first, Elver tries again. If it changes the columns or settings of the table, the load starts again.
- **A merge** reads only the columns of the key, and only of files and row groups that can hold a match. The keys stay in memory until the commit.
- **New columns and nulls** are allowed in the commit that needs them. The type of a column never changes.
- **Old files** stay until another program runs `VACUUM`.

New tables need reader version 3 and writer version 7, with deletion vectors and domain metadata. A name with a blank or one of `,;{}()=` also needs column mapping.

## Resume from the last version

A read is of one version of the table. `read: resume` continues after the version of the last load.

- **With a Change Data Feed** (`delta.enableChangeDataFeed`) and `key`, it loads inserts, updates and deletes, each as one row. An update that changes the key also deletes the old one. One lane reads them.
- **Without them,** it loads the rows that were added. `OPTIMIZE` is not a change. If rows were updated or deleted, it stops with `read in full again`.
- **It also stops** if the versions since the last load are gone, or if the table was made again.

## What is refused

A table that another program made needs the feature `domainMetadata` before Elver can load into it, also with `append`.

| The table has | What Elver refuses | What helps |
|---|---|---|
| No `domainMetadata` | Loading into it | `ALTER TABLE t SET TBLPROPERTIES ('delta.feature.domainMetadata' = 'supported')` |
| No deletion vectors | `merge` | `ALTER TABLE t SET TBLPROPERTIES ('delta.enableDeletionVectors' = 'true')` |
| A Change Data Feed | `merge` | `append`, or `ALTER TABLE t SET TBLPROPERTIES ('delta.enableChangeDataFeed' = 'false')` if nothing reads the feed |
| `delta.appendOnly` | `merge` and `replace` | `append`, or `ALTER TABLE t SET TBLPROPERTIES ('delta.appendOnly' = 'false')` |
| A constraint | Loading into it | `ALTER TABLE t DROP CONSTRAINT name` |
| Generated or numbered columns | Loading into it | Load into a new table, and compute the columns when you read it |
| A default for a column that the load lacks | Loading into it | Load the column too |
| Another feature that Elver cannot write | Loading into it | Load into a new table |
| `void`, `interval` or `variant` columns | Reading them | Remove the column from the table |

## Types when reading

| In Delta Lake | Read as |
|---|---|
| `boolean`, `integer`, `long`, `float`, `double`, `string`, `binary`, `date`, `decimal` | The same |
| `byte`, `short` | 16-bit integer |
| `timestamp`, `timestamp_ntz` | Timestamp in UTC, and without a zone |
| Struct, list, map | JSON |

## Types when writing

| Type | New column |
|---|---|
| True or false, numbers, text, binary, date | The same |
| Decimal | `decimal`. More than 38 digits are refused |
| Timestamp in UTC, timestamp | `timestamp`, `timestamp_ntz` |
| Exact decimal text, time, UUID, JSON | `string` |

The metadata `elver.type` of a `string` column says which type it had. Elver reads it back as that type.

## Speed

Files and row groups are read at the same time. Only the columns you load are read.

@speed delta

[How it was measured](speed.html).

## Settings for reading

@settings delta read

## Settings for writing

@settings delta write

## With other connectors

{{routes}}
