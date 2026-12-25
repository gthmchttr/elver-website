title: DuckDB
description: Read from and write to DuckDB 2 database files with Elver.
kind: docs
lead: Reads from and writes to DuckDB 2 database files. DuckDB itself is built in.
about: database files
---
## Connect

A destination file is created if it does not exist, and so are schemas and tables.

```yaml title="orders.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { duckdb: { path: warehouse.db } }
streams: [orders, customers]
```

## What it can do

| Mode | Supported |
|---|---|
| `read: full`, `cursor` | Yes |
| `read: resume` | No: DuckDB keeps no change log to continue from. Use a cursor |
| `write: append`, `replace`, `merge` | Yes |
| `together` | Yes, as a source and as a destination |

## Settings

| Setting | Default | Meaning |
|---|---|---|
| `path` | required | The database file |
| `memory_limit` | 80% of the machine's | The most memory DuckDB may use, such as `4GB` |
| `threads` | one for each core | How many threads DuckDB uses |

On a small or shared machine, set both.

```yaml part
to:
  duckdb:
    path: warehouse.db
    memory_limit: 4GB
    threads: 2
```

## Types

Most types arrive as what they are. These are different:

| In DuckDB | Read as |
|---|---|
| `HUGEINT`, `UHUGEINT`, `BIGNUM` | Exact text |
| `TIMESTAMP WITH TIME ZONE` | Timestamp in UTC |
| Lists, structs, maps and unions | JSON |
| `INTERVAL`, `BIT`, times in nanoseconds | Text, as DuckDB writes it |
| `GEOMETRY`, `VARIANT` | Refused. Leave the column out, or convert it in a view |

## Good to know

- **One program at a time.** Close other programs that have the file open before you load into it.
- **One file cannot be both source and destination** of a pipeline.
- **Tables created by Elver have no primary key.** To merge from one, name the key yourself with `key`.
- **Your own tables keep** their keys, indexes, defaults, comments and extra columns, and views keep working.
- **A table that a foreign key points to** cannot be replaced. Use `merge`.
- **The order of rows is not kept.**
