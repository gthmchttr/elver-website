title: Read and write modes
description: What each Elver connector can read and write, and what every mode does.
kind: docs
lead: Every load answers two questions: what to read, and how to write it.
about: incremental loads, upsert, full, cursor, resume, append, replace, merge, change data capture, CDC
---
## What each connector supports

@support all

`elver connectors` shows this for the versions you have installed, and `elver connectors sqlite` says why something is not possible.

## Web APIs

Four connectors load from web APIs. They are sources only, and go into every destination. `rest` is beta.

- [Frankfurter](frankfurter.html): exchange rates of central banks.
- [Nager.Date](nager.html): public holidays.
- [OpenHolidays](openholidays.html): public and school holidays.
- [Open-Meteo](open-meteo.html): weather history and forecasts.
- [National Weather Service](nws.html): US weather and alerts.
- [Any web API](rest.html): any other API that answers in JSON.

`read: resume` loads only new days in Frankfurter and Open-Meteo, new observations of the National Weather Service, and new rows or days in `rest` where the description says which they are. Nager.Date and OpenHolidays are always read in full. `write: merge` needs a database or Kafka as destination; into files, use `append`. Into Kafka, name `append` or `merge`, because a topic cannot be replaced. `read: cursor` is not possible with a web API.

[Iceberg](iceberg.html) is beta: it is tested with Apache's own test catalog, not yet with others.

## How new and changed rows are found

| Source | From what | New rows | Changed rows | Deleted rows |
|---|---|---|---|---|
| Postgres, `read: resume` | Its write-ahead log, by logical replication | Yes | Yes | Yes |
| MySQL, MariaDB, `read: resume` | Their binary log | Yes | Yes | Yes |
| SQL Server, `read: resume` | Change Tracking | Yes | Yes | Yes |
| Postgres, `read: { cursor: … }` | A column that grows | Yes | If the column grows with each change | No |
| MySQL, MariaDB, `read: { cursor: … }` | A column that grows | Yes | If the column grows with each change | No |
| SQL Server, `read: { cursor: … }` | A column that grows | Yes | If the column grows with each change | No |
| ClickHouse, SQLite, DuckDB | A column that grows, named by `cursor` | Yes | If the column grows with each change | No |
| Delta Lake, `read: resume` | Its log, by version | Yes | With a Change Data Feed and `key` | With a Change Data Feed and `key` |
| Delta Lake, `read: { cursor: … }` | A column that grows, named by `cursor` | Yes | If the column grows with each change | No |
| Iceberg, `read: resume` | Its snapshots | Yes | No. The load stops | No. The load stops |
| Iceberg, `read: { cursor: … }` | A column that grows, named by `cursor` | Yes | If the column grows with each change | No |
| Kafka, `read: resume` | Its offsets | Yes | With `changes: true` | With `changes: true` |
| Arrow, Avro, CSV, Excel, JSON, Parquet, fixed-width and logfmt, `read: resume` | The list of files loaded so far | In new files | No. Put corrections in new files | No |
| Any, `read: full` | The whole table | Yes | Yes | With `write: replace` |

- **Reading the log** is CDC (change data capture). It does not search the tables after the first copy, and sees every change.
- **CDC needs a few settings** on the server, in [Postgres](postgres.html#cdc) and in [MySQL and MariaDB](mysql.html#cdc).
- **Delta Lake** keeps a log for each table. [What `resume` reads from it](delta.html#resume-from-the-last-version).
- **Iceberg** says which rows a snapshot added. [What `resume` reads from it](iceberg.html#resume-from-the-last-snapshot).
- **Kafka** has offsets and no cursor. A run ends at the last message that was there when it began. [Topics that are tables](kafka.html#topics-that-are-tables).
- **SQLite and DuckDB** keep no log of changes that a program could read.
- **A cursor** needs only a column, such as `updated_at`, and an index on it makes each run faster.

## Which to use

| Your data | Read and write |
|---|---|
| Small tables | `full` and `replace` |
| Large tables in Postgres, MySQL or MariaDB | `resume` and `merge`, with `together: true` |
| Large tables in SQLite or DuckDB | `cursor` and `merge` |
| Events that never change | `cursor` and `append` |
| New files in a folder | `resume` and `append` |
| Topics of Kafka that hold events | `resume` and `append` |
| Compacted topics of Kafka | `changes: true`, `resume` and `merge` |

## read: full

Reads the whole table on every run. It is the simplest choice and always complete.

```yaml part
settings: { read: full }
```

## read: cursor

Reads the rows whose cursor is above the highest value so far. A good cursor grows whenever a row is added or changed: a time of update, or a rising number for rows that never change. Integers, decimals, dates, timestamps and text work. Floats do not.

```yaml part
settings: { read: { cursor: updated_at }, write: merge }
```

What a cursor cannot see:

- **Deleted rows.** They stay in the destination.
- **Rows saved late.** With `merge`, a time cursor looks back five minutes. `append` does not look back.
- **Changes that leave the cursor alone.** If a program updates a row but not its `updated_at`, the change is missed.

A full read now and then closes these gaps.

With `append`, rows that share the newest value wait for a later run, because more of them may still arrive. A cursor whose values are unique, such as a primary key, avoids the wait.

@output append-1

## read: resume

Continues from where the source itself says the last run ended. Like a cursor, it makes a load incremental.

- **Postgres:** a place in its change log, which covers updates and deletes. [Prepare Postgres](postgres.html#cdc) first.
- **MySQL and MariaDB:** a place in the binary log, which covers updates and deletes. [Prepare MySQL](mysql.html#cdc) first.
- **Arrow, Avro, CSV, Excel, JSON, Parquet, fixed-width and logfmt:** the list of files already loaded.
- **Delta Lake:** the version of each table. Updates and deletes need a Change Data Feed and `key`.
- **Iceberg:** the snapshot of each table. It reads added rows only.
- **Kafka:** the offsets of each partition. Updates and deletes need `changes: true`.
- **ClickHouse, SQLite and DuckDB** keep no such record. Use a cursor.

```yaml part
settings: { read: resume, write: merge }
```

## write: replace

Swaps the old contents for the new. The new rows appear all at once, at the end, however large the load is. A topic of Kafka cannot be replaced.

```yaml part
settings: { write: replace }
```

## write: append

Adds rows and leaves existing ones alone. It suits events, logs and anything that is written once. With files, it adds a new file to a folder. With Kafka, it adds messages.

```yaml part
settings: { read: { cursor: id }, write: append }
```

## write: merge

Finds rows by their key, also called an upsert. A row whose key exists is updated, and any other row is added. If a key arrives more than once in a load, the newest row wins.

The key is the primary key of the source. If it has none, name the columns:

```yaml part
streams:
  - order_items:
      read: { cursor: updated_at }
      write: merge
      key: [order_id, line]
```

## Which pairs work

| | `append` | `replace` | `merge` |
|---|---|---|---|
| `full` | Adds everything again on every run | A fresh copy | Updates and adds. Rows deleted in the source stay |
| `cursor` | Adds the new rows | Not possible | Updates and adds the new rows |
| `resume` in Postgres, MySQL, MariaDB | The history of every change | Not possible | An exact copy, deletes included |
| `resume` with files | Adds the rows of new files | Not possible | Updates and adds the rows of new files |
| `resume` in Kafka | Every message since the last run | Not possible | With `changes: true`, a table like the topic |

Into Kafka, `replace` is never possible, and `merge` needs a compacted topic.
