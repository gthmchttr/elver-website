title: SQLite
description: Read from and write to SQLite files with Elver: locks, types, triggers and every setting.
kind: docs
lead: Reads from and writes to SQLite database files. SQLite 3.55 is built in, so nothing else has to be installed.
about: locks, types, triggers
---
## Settings at a glance

Each name leads to what it does, what it accepts and an example.

@glance sqlite

## What it can do

@support sqlite

## New and changed rows

SQLite keeps no log of changes that a program could read. Elver finds them with a cursor: a column that grows with every new or changed row, such as `updated_at`. Each run reads the rows above the highest value so far.

```yaml part
settings: { read: { cursor: updated_at }, write: merge }
```

- **For rows that never change,** a rising `id` with `write: append` is enough.
- **An index on the column** makes each run faster.
- **Deleted rows** are not noticed. Load everything now and then with `read: full` and `write: replace`.
- [What a cursor cannot see](connectors.html#read-cursor)

## Locks and other programs

| | With a write-ahead log | Without one |
|---|---|---|
| **While Elver reads** | Others can read and write | Others can read. Their commits wait |
| **While Elver writes** | Others can read. Writing waits | Writing waits, and during a large load reading too |

- **Elver never changes the journal mode** of your file.
- **`busy_timeout`** is how long Elver waits while another program holds the file.
- **Two loads into one file** take turns. The file `<file>-elver-lock` marks this, and is harmless when it is left behind.
- **One file can be both** source and destination.

## Types when reading

In SQLite each value has a type of its own. Elver goes by the declared type of the column and checks every value against it. One that does not fit makes a [bad row](bad-rows.html).

| Declared as | Read as |
|---|---|
| `INTEGER`, `BIGINT` and other names with `INT` | 64-bit integer |
| `SMALLINT`, `TINYINT` | 16-bit integer |
| `BOOLEAN` | True or false, from 1 and 0 |
| `REAL`, `DOUBLE`, `FLOAT` | 64-bit float |
| `DECIMAL(p,s)`, `NUMERIC(p,s)` | Decimal |
| `DECIMAL`, `NUMERIC` | Exact text |
| `TEXT`, `VARCHAR`, `CHAR` | Text |
| `DATE`, `TIME`, `DATETIME`, `TIMESTAMP`, `TIMESTAMPTZ` | The same, from ISO 8601 text |
| `UUID`, `JSON`, `BLOB` | The same |
| Nothing, or a name not listed | What all its values have in common. The column is scanned first |

A decimal that SQLite itself has turned into a float may already have lost digits.

## Dates kept as numbers

They are not guessed. Say what they are with `types`: `unix_seconds`, `unix_millis`, `unix_micros` or `julian_day`.

```yaml part
from:
  sqlite:
    path: app.db
    types: { "events.at": "unix_millis" }
```

## Types when writing

| Type | Stored as |
|---|---|
| Decimals | Text, with all their digits |
| Dates and times | ISO 8601 text. UTC ends in `+00:00` |
| UUID, JSON | Text |
| Whole numbers, true and false | Integer |
| Floats | Real |

SQLite has no decimal type and would keep only about 15 digits of a number. Convert decimals to compare them as numbers.

```sql title="In sqlite3"
SELECT * FROM orders WHERE CAST(total AS REAL) > 10;
```

`NaN`, and dates outside the years 0 to 9999, are refused.

## Tables from a schema

SQLite has no schemas. A table from the default schema of another database keeps its name, so `public.orders` arrives as `orders`. For another schema, the name begins with it: `billing.invoices` arrives as `billing_invoices`. Choose another name with `as`.

```yaml part
streams:
  - billing.invoices: { as: invoices }
```

## Your own tables

- **They keep** their indexes, constraints, defaults, triggers and extra columns, and views keep working.
- **A replace deletes and inserts** all rows, so delete and insert triggers both fire.
- **Foreign keys** are never cascaded. A load that would leave more rows pointing to nothing is refused.
- **A column that would change a value** refuses it, such as a `DECIMAL` column and a number with more than 15 digits. Declare it `TEXT`.
- **A merge creates the primary key** of a new table. A replace does not.

## Size and speed

- **Loads into SQLite use one lane,** because it allows one writer.
- **Tables are read in several parts at once.** Views and `WITHOUT ROWID` tables are read by one lane.
- **The file keeps its size** after a load. `VACUUM` gives unused space back.

@speed sqlite

[How it was measured](speed.html).

## Settings for reading

@settings sqlite read

## Settings for writing

@settings sqlite write

## With other connectors

{{routes}}
