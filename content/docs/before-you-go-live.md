title: Before you go live
description: What to check before a pipeline runs on its own.
kind: docs
lead: A short list to go through before a pipeline runs on its own.
about: what to check first
---
## Read the plan once

Go through the last table line by line. It names every choice and its reason.

@choice plan

## Nothing goes missing

@when scenario=changed,new
- **A cursor does not see deleted rows,** or rows saved late with an older value. See [what a cursor cannot see](load-only-new.html#what-a-cursor-cannot-see).

@when scenario=keep,update
- **Rows deleted in {{from}} stay** in {{to}}.

@when scenario=files,update
- **Put new rows in new files.** A file that changes after it was loaded is an error.

@when scenario=skip
- **Look at the rejected rows** after each run. They are not in {{to}}.

- **The name of a pipeline is its memory.** If you rename the file, set `name` to the old name. Otherwise Elver starts from the beginning, or refuses to append.

## Types of money columns {when: from=files}

Set them to `decimal`, or they are read as floats.

@when from=csv
```yaml part
from:
  csv:
    path: data
    types: { orders: { total: "decimal(12,2)" } }
```

@when from=json
```yaml part
from:
  json:
    path: data
    types: { orders: { total: "decimal(12,2)" } }
```

## The log of Postgres {when: from=postgres scenario=follow,history}

- **Set `max_slot_wal_keep_size`,** and [drop the slot](follow-postgres.html#retire-a-pipeline) of a pipeline you retire.
- **Do not `TRUNCATE` tables that you follow.** They would have to be copied again.

## A safe connection {when: either=postgres}

Use `verify-full` when the database is on a network you do not trust.

@when from=postgres
```yaml part
from: { postgres: { url: ${PG_URL}, sslmode: verify-full } }
```

@when to=postgres
```yaml part
to: { postgres: { url: ${PG_URL}, sslmode: verify-full } }
```

## Room and speed in Postgres {when: to=postgres}

- **Disk space:** a replace holds the old and the new rows for a moment.
- **An index on the key** makes merging into a large table faster. Tables created by Elver have none.

```sql title="In psql"
CREATE UNIQUE INDEX ON orders (id);
```

## The database file {when: to=duckdb,sqlite}

@when to=duckdb
- **No other program can open the DuckDB file** while Elver loads into it.

@when to=sqlite
- **No other program can write to the SQLite file** while Elver loads into it.

- **Disk space:** a replace holds the old and the new rows for a moment.

## The files you write {when: to=files}

- **Keep the folder `.elver`** next to them. It says what is already there.
- **Tables are not committed together.** Each appears when it is complete.

## Tables that exist already {when: to=databases}

- **Your own columns:** `replace` fills a table anew. Use `merge` to keep the values of columns you added.
- **`NOT NULL`:** if the source allows empty values, Elver allows them in the destination too. The plan says so.

## Someone notices a failure

- [Alert on the exit code](schedule.html#notice-a-failure). Elver sends no messages of its own.
- Run the pipeline again after a failure. It continues where it stopped, and no row is loaded twice.

## Which scenario fits

| Your data | Read and write |
|---|---|
| Small tables | `full` and `replace` |
| Large Postgres tables | `resume` and `merge`, with `together: true` |
| Large tables in SQLite or DuckDB | `cursor` and `merge` |
| Events that never change | `cursor` and `append` |
| New files in a folder | `resume` and `append` |
