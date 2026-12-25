title: SQLite
description: Read from and write to SQLite files with Elver.
kind: docs
lead: Reads from and writes to SQLite database files. SQLite itself is built in.
about: database files
needs: either=sqlite
---
## This load

@when to=sqlite
The file is created if it does not exist.

@choice yaml

## Tables that come from a schema {when: from=postgres,duckdb to=sqlite}

SQLite has no schemas. A table that comes from one needs a new name, with `as`.

```yaml part
streams:
  - billing.invoices: { as: billing_invoices }
```

## Settings for reading {when: from=sqlite}

@settings sqlite read

## Settings for writing {when: to=sqlite}

@settings sqlite write

## Types when reading {when: from=sqlite}

In SQLite each value has a type of its own. Elver goes by the declared type of the column and checks every value against it. One that does not fit is a rejected row.

Dates kept as numbers are not guessed. Say what they are with `types`: `unix_seconds`, `unix_millis`, `unix_micros` or `julian_day`.

## Types when writing {when: to=sqlite}

Decimals become text, because SQLite would keep only about 15 digits of a number. Convert them to compare them as numbers.

```sql title="In sqlite3"
SELECT * FROM orders WHERE CAST(total AS REAL) > 10;
```

## Good to know when writing {when: to=sqlite}

- **One writer at a time.** Loads into SQLite use one lane, and other programs cannot write until the load is over.
- **A merge creates the primary key** of a new table. A replace does not.
- **Your own tables keep** their indexes, constraints, defaults and extra columns. Triggers fire as usual.
- **A replace deletes and inserts** all rows, so delete and insert triggers both fire.
- **Values that SQLite cannot hold are refused:** NaN, and dates outside the years 0 to 9999.
- **The file keeps its size** after a load. `VACUUM` gives unused space back.

## What it can do

| Mode | Supported |
|---|---|
| `read: full`, `cursor` | Yes |
| `read: resume` | No: SQLite keeps no change log to continue from. Use a cursor |
| `write: append`, `replace`, `merge` | Yes |
| `together` | Yes, as a source and as a destination |
