title: DuckDB
description: Read from and write to DuckDB 2 database files with Elver.
kind: docs
lead: Reads from and writes to DuckDB 2 database files. DuckDB itself is built in.
about: database files
needs: either=duckdb
---
## This load

@when to=duckdb
The file is created if it does not exist, and so are schemas and tables.

@choice yaml

## Settings

They are the same for a source and a destination.

@settings duckdb both

## Types when reading {when: from=duckdb}

Most types arrive as what they are. These are different:

| In DuckDB | Read as |
|---|---|
| `HUGEINT`, `UHUGEINT`, `BIGNUM` | Exact text |
| `TIMESTAMP WITH TIME ZONE` | Timestamp in UTC |
| Lists, structs, maps and unions | JSON |
| `INTERVAL`, `BIT`, times in nanoseconds | Text, as DuckDB writes it |
| `GEOMETRY`, `VARIANT` | Refused. Leave the column out, or convert it in a view |

## Good to know when reading {when: from=duckdb}

- **One program at a time.** Close other programs that have the file open before you load into it.
- **One file cannot be both source and destination** of a pipeline.
- **Tables created by Elver have no primary key.** To merge from one, name the key yourself with `key`.

## Good to know when writing {when: to=duckdb}

- **One program at a time.** Close other programs that have the file open before you load into it.
- **One file cannot be both source and destination** of a pipeline.
- **Your own tables keep** their keys, indexes, defaults, comments and extra columns, and views keep working.
- **A table that a foreign key points to** cannot be replaced. Use `merge`.
- **The order of rows is not kept.**

## What it can do

| Mode | Supported |
|---|---|
| `read: full`, `cursor` | Yes |
| `read: resume` | No: DuckDB keeps no change log to continue from. Use a cursor |
| `write: append`, `replace`, `merge` | Yes |
| `together` | Yes, as a source and as a destination |
