title: DuckDB
description: Read from and write to DuckDB 2 database files with Elver: locks, memory, types and every setting.
kind: docs
lead: Reads from and writes to DuckDB 2 database files. DuckDB is built in, so nothing else has to be installed.
about: locks, memory, types
---
{{routes}}

## What it can do

| Mode | Supported |
|---|---|
| `read: full`, `cursor` | Yes |
| `read: resume` | No: DuckDB keeps no change log to continue from. Use a cursor |
| `write: append`, `replace`, `merge` | Yes |
| `together` | Yes, as a source and as a destination |

## One program per file

DuckDB lets one program write a file, or several read it.

- **While Elver loads into a file,** no other program can have it open. Close notebooks and the `duckdb` command first.
- **While Elver reads a file,** others can read it, but nothing can change it.
- **A file that is busy** is tried again for a while before the run fails.
- **One file cannot be both** source and destination of a pipeline.

## Memory and disk

- **DuckDB may use 80% of the memory** of the machine. Larger work goes to disk, next to the file. Set `memory_limit` when other programs share the machine.
- **It uses every processor core,** unless `threads` says otherwise.

## Schemas and names

A table without a schema is in `main`. A destination creates the file, schemas and tables that do not exist.

`streams: all` keeps the schema in the name, so tables arrive in a schema `main` elsewhere. List them by name, and they arrive in the default schema of the destination.

```yaml part
streams: [orders, customers]
```

## Types when reading

| In DuckDB | Read as |
|---|---|
| Whole numbers, floats, `BOOLEAN`, `DECIMAL`, `VARCHAR`, `BLOB`, `UUID`, `JSON`, `DATE`, `TIME`, `TIMESTAMP` | The same |
| `ENUM` | Text |
| `UBIGINT` | Decimal of 20 digits |
| `HUGEINT`, `UHUGEINT`, `BIGNUM` | Exact text |
| `TIMESTAMP WITH TIME ZONE` | Timestamp in UTC |
| Lists, arrays, structs, maps and unions | JSON |
| `INTERVAL`, `BIT`, times in nanoseconds | Text, as DuckDB writes it |
| `GEOMETRY`, `VARIANT` | Refused. Leave the column out, or convert it in a view |

A row with an infinite date is a bad row, because no other system can hold it.

## Types when writing

- **Exact numbers that are too long for a decimal** become `VARCHAR`, with the comment `elver:numeric` on the column. Read back with Elver, they are numbers again.
- **`TIMESTAMP_S` and `TIMESTAMP_MS` columns** are refused as a target, because they would cut off fractions of a second.

## Keys

- **New tables have no primary key or index,** because DuckDB cannot widen a column that has one. Add a key when the shape of the table is final.
- **To merge from a table without a key,** name it yourself.

```yaml part
streams:
  - orders: { read: full, write: merge, key: id }
```

## Your own tables

- **They keep** their keys, indexes, defaults, comments and extra columns, and views keep working.
- **A table that a foreign key points to** cannot be replaced. Use `merge`.
- **The order of rows is not kept.**

## Settings

They are the same for a source and a destination.

@settings duckdb both
