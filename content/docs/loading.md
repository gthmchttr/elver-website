title: How loading works
description: Append, replace, merge, incremental loads, change data capture, and what happens after a crash.
kind: docs
---
Every load answers two questions. What do we read? How do we write it? You can choose both for each stream, and Elver chooses whatever you leave open.

> **Planned:** the command that runs loads is still being built. This page describes how it works as designed.

## One commit

Rows first go to a staging area in the destination, where nobody can see them. When all of them have arrived, one atomic commit does three things together:

- makes the new rows visible,
- saves where the load ended,
- stores a receipt that says the commit happened.

Either all three happen or none do. The destination refuses to commit if the number of staged rows differs from the number sent.

A source never pretends to be finished. Every part ends with its row count, so a source that crashes is not mistaken for one that ran out of rows.

## Writing

### Append

Adds rows and leaves existing ones alone. It suits events, logs and anything that is written once.

In a directory of CSV or JSON files, append adds new files. A single file cannot be appended to.

### Replace

Swaps the old contents for the new. The new rows appear all at once, at the end, however large the load is.

### Merge

Finds rows by their key. A row whose key exists is updated, and any other row is added. If the same key arrives more than once in a load, the row with the highest cursor value wins, or the last one if there is no cursor.

Merge needs a key. Elver takes it from the source table, or from `key` in your file. CSV and JSON files have no keys, so nothing can be merged into them.

## Reading

### Everything

`read: full` reads the whole table each time. It is the simplest choice and always complete.

### Only what is new

`read: { cursor: updated_at }` reads the rows whose cursor moved since the last run. A good cursor is a column that grows whenever a row is added or changed, such as a time of update or a rising number. Decimal fractions stored as floats are not exact enough to be cursors.

```yaml part
streams:
  - public.orders:
      read: { cursor: updated_at }
      write: merge
```

Two things are good to know:

- A row can be saved late with an older cursor value, and then a cursor can miss it. Merge reads back a little further to catch such rows, five minutes by default. Only a full read closes the gap completely.
- With append, when several rows can share a cursor value, the rows at the newest value wait until a newer one appears. This way none is loaded twice.

A cursor does not see deleted rows. For those, read everything or capture changes.

### Every change

Some sources keep a log of what happened to each row. `read: resume` continues from the last position in that log. This is change data capture.

```yaml part
streams:
  - public.orders:
      read: resume
      write: merge
```

With `merge`, the destination follows the source: new rows, updates and deletes. With `append`, it keeps the full history, and two extra columns describe each change:

| Column | What it holds |
|---|---|
| `_elver_deleted` | `true` if the row was deleted |
| `_elver_seq` | A number that puts the changes in order |

Changes cannot be used with `replace`.

Postgres keeps such a log when it runs with `wal_level=logical`. SQLite and DuckDB keep none, so use a cursor there. For files, `resume` loads the files that are new since the last run.

After each commit, Elver tells the source which part of the log it may let go. If the source has already dropped changes that were never loaded, the run stops and says so. It never skips over them.

## After a crash

Run the pipeline again. The next run finds out what happened and carries on.

| The crash came | What the destination holds | What the next run does |
|---|---|---|
| Before the commit | The old data, unchanged | Clears the staging area and loads again |
| During the commit | All of it or none of it | Looks for the receipt, then continues or loads again |
| After the commit | The new data | Starts from the saved position |

The receipts live in a small table called `_etl_commits`, or in a manifest next to your files. Keep it: it is how Elver knows what is already there.

A rerun neither duplicates nor loses rows in the range being loaded.

## Large loads

With `profile: small`, each stream is one commit, and a failure starts it again. With `profile: large`, a stream is split into several atomic commits, and a failure continues after the last one. Replace still shows the new contents only at the end.

`large` needs a key or cursor that the source can look up quickly. If a full read is continued after a failure, its rows come from two moments in time.

The default, `auto`, picks for you by size.

## Several tables at one moment

Tables that belong together, such as orders and their lines, can be loaded as one. With `together: true`, Elver reads all streams from the same moment and commits them in one step.

```yaml part
options: { together: true }
```

## Rows that do not fit

A row that cannot be read stops the run, and the commit it belongs to does not happen. If a few bad rows are fine, allow a number of them with `max_rejected`. Elver then reports how many it left out and shows the first reasons.

Values are never rounded or cut without your permission. A Postgres `numeric` without a fixed precision arrives as exact text, for example.

## When a table changes shape

Elver makes the changes that lose nothing: it adds a column, widens a type or allows empty values. It refuses the rest and says why. A column that disappears from the source stays in the destination, empty for new rows. Columns you add to the destination yourself keep their values when rows are merged.
