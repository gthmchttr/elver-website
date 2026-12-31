title: DuckDB
description: Read from and write to DuckDB 2 database files with Elver: locks, memory, types and every setting.
kind: docs
lead: Reads from and writes to DuckDB 2 database files. DuckDB is built in, so nothing else has to be installed.
about: locks, memory, types
---
## Settings at a glance

Each name leads to what it does, what it accepts and an example.

@glance duckdb

## What it can do

@support duckdb

## New and changed rows

DuckDB keeps no log of changes. Elver finds them with a cursor: a column that grows with every new or changed row, such as `updated_at`. Each run reads the rows above the highest value so far.

```yaml part
settings: { read: { cursor: updated_at }, write: merge, key: id }
```

- **For rows that never change,** a rising `id` with `write: append` is enough.
- **Deleted rows** are not noticed. Load everything now and then with `read: full` and `write: replace`.
- [What a cursor cannot see](connectors.html#read-cursor)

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

Elsewhere, `main` becomes the default schema of the destination, such as `public` in Postgres. Other schemas keep their names. [How names travel](pipeline-file.html#names-in-the-destination).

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

A row with an infinite date is a [bad row](bad-rows.html), because no other system can hold it.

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

## Speed

@speed duckdb

[How it was measured](speed.html).

## Settings for the file

They are the same for a source and a destination.

@settings duckdb both

## Settings for reading

@settings duckdb read

## With other connectors

{{routes}}
