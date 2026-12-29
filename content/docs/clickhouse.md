title: ClickHouse
description: Read from and write to ClickHouse with Elver: rights, how rows arrive, refusals, limits, types and every setting.
kind: docs
lead: Reads from and writes to ClickHouse over its HTTP interface.
about: also click house, MergeTree, ReplacingMergeTree, HTTP, rights, read-only user, types
---
{{routes}}

There is no download of this connector yet. [Build it from source](install.html#build-from-source).

## What it can do

@support clickhouse

It is tested with ClickHouse 26.8 and 26.12. ClickHouse keeps no change log for a table, so `read: resume` is refused: read with a cursor or in full. It has no transactions either, so each table commits on its own.

## Connect

Elver uses the HTTP interface: port `8123`, or `8443` with TLS, not the native port `9000`. A separate setting wins over the same part of the address.

```yaml part
from:
  clickhouse:
    url: https://loader@clickhouse.example.com/shop?sslmode=verify-full
    password: ${CLICKHOUSE_PASSWORD}
```

- **Only `verify-full` is safe** on a network you do not trust. The default, `prefer`, does not check who the server is.
- **Several hosts** in the address are tried in order.
- **Settings of the server or the user,** such as limits that cut results short, make no difference.

## Rights

Give Elver a user of its own, with only these rights.

```sql title="To read"
CREATE USER loader IDENTIFIED BY '...' SETTINGS readonly = 2;
GRANT SELECT ON shop.* TO loader;
GRANT SELECT ON system.parts TO loader;
```

A user who may only read needs `readonly = 2`: Elver sets its own query settings, which `readonly = 1` forbids.

```sql title="To write"
CREATE USER loader IDENTIFIED BY '...';
GRANT SELECT, INSERT, CREATE TABLE, DROP TABLE, ALTER TABLE ON shop.* TO loader;
GRANT SELECT ON system.parts TO loader;
GRANT SELECT ON system.processes TO loader;
```

## What is read

A stream is a table or a view.

- **A table of the MergeTree family** is read as the parts it had when the run opened. All its partitions, and all such tables of a run, show one moment. Large tables are read in parallel, by parts and by ranges of rows in a part.
- **A table that merges all the time** can need several tries: a read fails if a part is merged away while it is read, and runs again.
- **`ReplacingMergeTree`, `SummingMergeTree` and other engines that combine rows** are read with `FINAL`, by one query for each table. You get what counts, not what is left to merge. A view or a `Distributed` table on top of such a table is read as it answers, without `FINAL`.
- **Views and tables of other engines** are read by one query.
- **Keys:** only the sorting key of a `ReplacingMergeTree` is reported as a key. Name the `key` for other tables if you want to merge.
- **A cursor** can be a column of whole numbers, decimals, dates, timestamps or text.

## How rows arrive

Rows go into a table named `_elver_stage_…` next to the target and are counted there. The table `_etl_commits` keeps what is left to do, and `_elver_locks` the lock.

- **`append`** moves the partitions of the staging table into the target, one at a time. A reader can see some partitions of a load before the others.
- **`replace`** gives the staging table the name of the target, in one step.
- **`merge`** builds the whole new table from the rows that the load does not touch and the newest one for each key of the load, and exchanges it with the target in one step. It needs time and space for a copy of the table. If the target had several rows for a key of the load, one is left.
- **If a load stops in between,** the next one that writes the target finishes it first.
- **A table keeps** its engine, keys, partitions, indexes, projections, codecs, TTL, constraints, settings and comments. New columns, wider types and nulls are added with `ALTER`.

## What is refused

- **Targets** that are views, `Distributed`, `Replicated…`, `Shared…` or not of the MergeTree family.
- **Databases** with another engine than `Atomic`. ClickHouse Cloud has only `Shared…` tables, so it cannot be a destination.
- **`merge` into `SummingMergeTree`, `CollapsingMergeTree`** and other engines where many rows of one key count together. `append` works.
- **Loading into `Array`, `Map`, `Tuple`, `JSON`** and other nested columns, and into columns that ClickHouse computes. A target may have them if the load does not.
- **A value that a column cannot hold exactly,** such as -1 for `UInt32`, or half a second for `DateTime`.
- **Another type for a column of a key,** where ClickHouse does not take it.
- **`AggregateFunction` columns** of a source. Read them through a view with `finalizeAggregation` or a `-Merge` function.

## Limits

- **With `read: resume` and `write: merge`** from Postgres, MySQL or SQL Server, a delete fails if a column of the target other than the key is not `Nullable`. Nothing is committed.
- **Materialized views** on a target do not see the rows that Elver loads.
- **Do not write to a table by other means** while Elver merges into it or replaces it. Rows written just before it publishes are lost.
- **After a crash of the server, run the pipeline again soon.** A partition that was being moved can be in both tables. The next load drops the copy, unless the server has merged it in the meantime, which it can forget after about eight minutes.
- **Dates and timestamps** that are written go from 1900-01-01 to 2299-12-31.

## Types when reading

| In ClickHouse | Read as |
|---|---|
| `Bool` | True or false |
| `Int8`, `UInt8`, `Int16` | 16-bit integer |
| `UInt16`, `Int32` | 32-bit integer |
| `UInt32`, `Int64` | 64-bit integer |
| `UInt64` | Decimal of 20 digits |
| `Int128`, `Int256`, `UInt128`, `UInt256` | Exact decimal text |
| `Float32`, `BFloat16` | 32-bit float |
| `Float64` | 64-bit float |
| `Decimal` up to 38 digits | Decimal. A wider one is read as exact text |
| `String`, `Enum`, `IPv4`, `IPv6` | Text |
| `FixedString` | Binary, padding kept |
| `Date`, `Date32` | Date |
| `DateTime`, `DateTime64` without a zone | Timestamp without a zone |
| `DateTime` and `DateTime64` with a zone | Timestamp in UTC |
| `Time`, `Time64` | Time |
| `UUID` | UUID |
| `Array`, `Map`, `Tuple`, `Nested`, `JSON`, `Dynamic`, `Variant`, geometries | JSON |
| `Nullable(T)`, `LowCardinality(T)` | As `T` |

Text that is not valid UTF-8, JSON that does not parse, and times finer than a microsecond make a [bad row](bad-rows.html).

## Types when writing

| Type | New column |
|---|---|
| True or false | `Bool` |
| Whole numbers | `Int16`, `Int32`, `Int64` |
| Floats | `Float32`, `Float64` |
| Decimal | `Decimal(p, s)` |
| Exact decimal text | `String` with the comment `elver:numeric` |
| Text | `String` |
| Binary | `String` with the comment `elver:binary` |
| Date | `Date32` |
| Time | `Time64(6)` |
| Timestamp | `DateTime64(6)`, in UTC |
| Timestamp in UTC | `DateTime64(6, 'UTC')` |
| UUID | `UUID` |
| JSON | `String` with the comment `elver:json` |

Read back with Elver, columns with these comments have their type again.

## Speed

Large tables of the MergeTree family are read in several parts at once.

@speed clickhouse

[How it was measured](speed.html).

## Settings for the connection

They are the same for a source and a destination.

@settings clickhouse both

## Settings for reading

@settings clickhouse read

## Settings for writing

@settings clickhouse write
