title: Load only what is new
description: Use a cursor column to load only the rows that were added or changed since the last run.
kind: docs
lead: When a column grows with every change, such as a time of update, each run can load just the rows above the last value.
about: by a time or a rising number
needs: from=databases scenario=changed,new
---
## Choose a cursor

A good cursor grows whenever a row is added or changed: a time of update, or a rising number for rows that never change. Integers, decimals, dates, timestamps and text work. Floats do not.

@when from=postgres,sqlite scenario=changed
`merge` updates rows that exist already and adds the others. It finds them by the primary key of the source.

@when from=duckdb scenario=changed
`merge` updates rows that exist already and adds the others. It finds them by their key. Tables in DuckDB often have none, so name it with `key: id`.

@when scenario=new
`append` adds rows and leaves the others alone, so it suits rows that never change.

@choice yaml

## The first run

It loads the whole table.

@choice run

## The next run

@when scenario=changed
After one order was added, one changed and ten were deleted, the next run loads the first two, and the last five minutes once more, in case a row arrived late.

@when scenario=new
After one order was added, the next run loads just that one.

@when from=duckdb scenario=new
More rows with the newest value may still arrive. {{from}} does not say that `id` is unique, so the newest row waits for a later run, and none is loaded twice.

@choice again

`status` shows how far each table is loaded.

@choice status

## What a cursor cannot see

- **Deleted rows.** They stay in the destination. Use `read: full` with `write: replace` to remove them.

@when from=postgres
- **In Postgres,** `read: resume` sees deleted rows too. [Follow the changes](follow-postgres.html).

@when scenario=changed
- **Rows saved more than five minutes late** with an older value.

@when scenario=new
- **Rows saved late with an older value.** Append does not look back.

- **Changes that leave the cursor alone.** If a program updates a row but not its `updated_at`, the change is missed.

A full read now and then closes all of these gaps.

## Cursors that are not unique {when: scenario=new}

With `append`, the rows with the newest value wait for a later run, because more of them may still arrive. Elver says when rows wait. A cursor whose values are unique, such as a primary key, avoids the wait.

@output append-1

## Several key columns {when: to=databases scenario=changed}

Name them all if one column does not identify a row.

```yaml part
streams:
  - order_items:
      read: { cursor: updated_at }
      write: merge
      key: [order_id, line]
```

## A cursor for each table

`defaults` apply to every table that does not say otherwise.

```yaml part
streams:
  - customers
  - events:
      read: { cursor: id }
      write: append
defaults: { read: { cursor: updated_at } }
```
