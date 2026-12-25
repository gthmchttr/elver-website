title: Load only what is new
description: Use a cursor column to load only the rows that were added or changed since the last run.
kind: docs
lead: When a column grows with every change, such as a time of update, each run can load just the rows above the last value.
about: by a time or a rising number
---
## Choose a cursor

A good cursor grows whenever a row is added or changed: a time of update, or a rising number for rows that never change. Integers, decimals, dates, timestamps and text work. Floats do not.

`merge` updates rows that exist already and adds the others. It needs a key, which Elver takes from the source's primary key. If the source has none, name it with `key: id`.

```yaml title="new.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { duckdb: { path: warehouse.db } }
streams: [orders]
defaults:
  read: { cursor: updated_at }
  write: merge
```

## Run it twice

The first run loads the whole table. After one row was added and one changed, the next run loads 8 rows: those two, and the last few minutes once more, in case a row arrived late.

@output new-2

`status` shows how far the table is loaded.

@output new-status

## Merge or append

`append` suits rows that are written once, such as events. More rows with the newest value may still arrive, so append leaves the rows with that value for a later run. None is loaded twice, and Elver says when rows wait.

@output append-1

A cursor whose values are unique avoids the wait.

## What a cursor cannot see

- **Deleted rows.** They stay in the destination. Use `read: full`, or [follow the changes](follow-postgres.html) in Postgres.
- **Rows saved late with an older value.** Merge finds them if the cursor is a time and they are at most five minutes late. Append does not look back.
- **Changes that leave the cursor alone.** If a program updates a row but not its `updated_at`, the change is missed.

A full read now and then, with `read: full` and `write: replace`, closes all of these gaps.
