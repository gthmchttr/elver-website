title: Before you go live
description: What to check before a pipeline runs on its own.
kind: docs
lead: A short list to go through before a pipeline runs on its own.
about: what to check first
---
## Choose the right pair

| Your data | Read and write |
|---|---|
| Small tables | `full` and `replace` |
| Large Postgres tables | `resume` and `merge`, with `together: true` |
| Large tables in SQLite or DuckDB | `cursor` and `merge` |
| Events that never change | `cursor` and `append` |
| New files in a folder | `resume` and `append` |

`elver plan` shows what will happen before anything does. Read its last table once, line by line.

## Nothing goes missing

- **A cursor does not see deleted rows,** or rows saved late with an older value. See [what a cursor cannot see](load-only-new.html#what-a-cursor-cannot-see).
- **The name of a pipeline is its memory.** If you rename the file, set `name` to the old name. Otherwise Elver starts from the beginning, or refuses to append.
- **Set the types of money columns** in CSV files to `decimal`.

## The source stays healthy

- **Set `max_slot_wal_keep_size`** in Postgres if you use `resume`, and [drop the slot](follow-postgres.html#retire-a-pipeline) of a pipeline you retire.
- **Do not `TRUNCATE` tables that you follow.** They would have to be copied again.
- **Use `sslmode: verify-full`** when the database is on a network you do not trust.

## The destination has room

- **Disk space:** a replace holds the old and the new rows for a moment.
- **An index on the key:** in Postgres, it makes merging into a large table faster. Tables created by Elver have none.
- **Locked files:** no other program can open a DuckDB file, or write to a SQLite file, while Elver loads into it.
- **Your own columns:** `replace` fills a table anew. Use `merge` to keep the values of columns you added.
- **`NOT NULL`:** if the source allows empty values, Elver allows them in the destination too. The plan says so.

## Someone notices a failure

- [Alert on the exit code](schedule.html#notice-a-failure). Elver sends no messages of its own.
- Run the pipeline again after a failure. It continues where it stopped, and no row is loaded twice.
