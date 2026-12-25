title: Read and write modes
description: What each Elver connector can read and write, and what every mode does.
kind: docs
lead: Every load answers two questions: what to read, and how to write it.
about: full, cursor, resume, append, replace, merge
---
## What each connector supports

| | [CSV](csv.html) | [DuckDB](duckdb.html) | [JSON](json.html) | [Postgres](postgres.html) | [SQLite](sqlite.html) |
|---|---|---|---|---|---|
| `read: full` | yes | yes | yes | yes | yes |
| `read: cursor` | yes | yes | yes | yes | yes |
| `read: resume` | new files | no | new files | every change | no |
| `write: append` | in a folder | yes | in a folder | yes | yes |
| `write: replace` | yes | yes | yes | yes | yes |
| `write: merge` | no | yes | no | yes | yes |
| `together` as a source | yes | yes | yes | yes | yes |
| `together` as a destination | no | yes | no | yes | yes |

`elver connectors` shows this for the versions you have installed, and `elver connectors sqlite` says why something is not possible.

## Which to use

| Your data | Read and write |
|---|---|
| Small tables | `full` and `replace` |
| Large Postgres tables | `resume` and `merge`, with `together: true` |
| Large tables in SQLite or DuckDB | `cursor` and `merge` |
| Events that never change | `cursor` and `append` |
| New files in a folder | `resume` and `append` |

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

Continues from where the source itself says the last run ended.

- **Postgres:** a place in its change log, which covers updates and deletes. [Prepare Postgres](postgres.html#follow-changes) first.
- **CSV and JSON:** the list of files already loaded.
- **SQLite and DuckDB** keep no such record. Use a cursor.

```yaml part
settings: { read: resume, write: merge }
```

## write: replace

Swaps the old contents for the new. The new rows appear all at once, at the end, however large the load is.

```yaml part
settings: { write: replace }
```

## write: append

Adds rows and leaves existing ones alone. It suits events, logs and anything that is written once. With files, it adds a new file to a folder.

```yaml part
settings: { read: { cursor: id }, write: append }
```

## write: merge

Finds rows by their key. A row whose key exists is updated, and any other row is added. If a key arrives more than once in a load, the newest row wins.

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
| `resume` in Postgres | The history of every change | Not possible | An exact copy, deletes included |
| `resume` with files | Adds the rows of new files | Not possible | Updates and adds the rows of new files |
