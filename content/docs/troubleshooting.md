title: When something fails
description: Common errors of Elver, what they mean and how to fix them.
kind: docs
lead: Every failure says three things: what happened, whether the destination changed, and what to do next. These are the most common ones.
about: errors, and how to fix them
---
## After any failure

Correct the cause and run the pipeline again. It continues where it stopped, and no row is loaded twice.

- `elver check orders.yaml` tries the file and both connections. Nothing is loaded.
- `elver status orders.yaml` shows past runs and what went wrong in the last one.
- If a server is briefly out of reach, Elver tries again by itself before it gives up.

## A server cannot be reached

Check the host and the port, and that a firewall lets you through. In a container, `localhost` is the container itself, so use the name of the other machine.

@failure refused

## The password is wrong

Check the variable that holds the address. Characters such as `@`, `/` or `#` in a password have to be encoded in a URL. It is easier to give `password` as a setting of its own.

@failure password

## A variable is not set

The variable exists in your shell, but not where Elver runs, or its name is misspelled. Use `export`, and in cron load the file with your variables first.

@failure variable

## A connector is not installed

Each connector is a program of its own. Install it with `elver install`, or [build it](install.html#build-from-source) and put it in the same directory as `elver`.

@failure connector

## A table is not found

Elver suggests the closest name. For a table outside the default schema, write the schema too: `billing.invoices`.

@failure stream

## merge needs a key

`merge` has to know which rows are the same, and the source does not say. Name the column with `key`, or use another way to write.

@failure key

```yaml part
streams:
  - orders: { read: full, write: merge, key: id }
```

## merge into files

Files have no keys, so a row cannot be found and changed. Use `replace`, or `append` to add files.

@failure merge

## resume without a change log

SQLite and DuckDB keep no record of what changed. [Use a cursor](connectors.html#read-cursor) instead.

@failure resume

## The condition in where is wrong

The database checks it before anything moves, and says what it does not know. Write the condition in the SQL of the source, with its names of columns.

@failure where

## A value does not fit its type

The file, the line and the column are named, and nothing was loaded. Correct the value, set another type, leave out a few bad rows with `max_rejected`, or [save them](bad-rows.html) with `errors`.

@failure bad-value

## Everything is in one column

The fields are separated by something other than a comma. Set `delimiter`.

@failure semicolons

```yaml part
from:
  csv:
    path: data
    delimiter: ";"
```

## A file changed after it was loaded

Loading it again would repeat its old rows. Put new rows in a new file. If the change was a correction, load the table once with `read: full` and `write: replace`.

@failure changed-file

## A table has no primary key

Postgres then cannot say which row was changed or deleted. Add a primary key, or use `read: full`.

@failure no-key

## The first run waits

Before Postgres starts to track changes, it waits until every transaction that is open at that moment has ended, on the whole server. This finds the ones that are open longest:

```sql title="In psql"
SELECT pid, now() - xact_start AS open_for, state, left(query, 60)
FROM pg_stat_activity WHERE xact_start IS NOT NULL ORDER BY xact_start;
```

## A table was emptied with TRUNCATE

The table has to be copied again from the beginning. Do what the message says.

@failure truncate

## SQL Server does not allow reading one moment

A load from SQL Server stops until the database allows snapshot isolation. Run this once, as an administrator:

```sql title="In SQL Server"
ALTER DATABASE shop SET ALLOW_SNAPSHOT_ISOLATION ON;
```

[Before the first load](sqlserver.html#before-the-first-load) says what else is possible.

## The DuckDB file is in use

DuckDB lets one program at a time change a file. Close the other one, often a notebook or the `duckdb` command.

@failure in-use

## A foreign key points to the table

Replacing the table would touch rows of other tables. Use `merge`, which updates it in place.

@failure referenced

## The file was renamed

The name of the file is the name of the pipeline, and with it Elver finds its saved place. Give the file its old name back, or set it with `name`.

@failure renamed

```yaml part
name: orders
```

## It is slower than expected

See [what makes a load fast](speed.html#make-it-faster).

## Report a problem

Open an [issue on GitHub](https://github.com/gthmchttr/elver/issues) with the output of `elver run orders.yaml --json` and `elver connectors`. Passwords are never in the output. Table and column names are.
