title: The pipeline file
description: Every setting of an Elver pipeline file, with its default and an example.
kind: docs
lead: One YAML file says what to load, from where, to where. Elver decides everything you leave out.
about: every setting, with examples
---
## The whole file

Only the first three parts are needed.

```yaml title="orders.yaml"
from: { postgres: { url: ${PG_URL} } }       # one connector, with its settings
to:   { duckdb: { path: warehouse.duckdb } } # one connector, with its settings
streams:                                     # what to load
  - customers
  - orders: { read: { cursor: updated_at } } # settings for this table alone
settings:                                    # settings for all tables, and for the load
  write: merge
  parallelism: 4
name: shop                                   # how the pipeline finds its saved place
```

For files in a cloud or on the web, `storage` holds [logins and servers](cloud.html#settings).

`elver plan orders.yaml` shows what Elver chose for everything else, and why.

| Setting | Under `settings` | Under one table |
|---|---|---|
| `read`, `write`, `key`, `columns`, `max_rejected`, `errors` | For every table that does not set its own | For that table |
| `as`, `from`, `to` | no | For that table |
| `together`, `profile`, `parallelism` | For the whole load | no |

## read

What to read on each run. [When to use which](connectors.html).

@accepts read

**If left out:** `full`. With `write: append` it is `resume`.

```yaml part
settings: { read: { cursor: updated_at } }
```

## write

How to write it. [When to use which](connectors.html).

@accepts write

**If left out:** `replace` with `read: full`, and `merge` with the others.

```yaml part
settings: { read: full, write: merge }
```

## key

The column or columns that identify a row. `merge` finds rows by it.

@accepts key

**If left out:** the primary key of the source.

```yaml part
streams:
  - orders: { write: merge, read: full, key: id }
  - order_items:
      read: full
      write: merge
      key: [order_id, line]
```

## as

Another name in the destination.

@accepts as

**If left out:** the same name, as the destination [would write it](#names-in-the-destination).

```yaml part
streams:
  - customers: { as: crm.people }
```

## from and to

Settings of the two connectors for one table, in place of those at the top of the file. What a table does not set stays as it is at the top.

Under `from`:

@accepts from

Under `to`:

@accepts to

```yaml part
from: { csv: { path: exports } }
to: { parquet: { path: lake } }
streams:
  - all
  - orders:
      from: { delimiter: ";" }
      to: { partition_by: country, max_file_size: 256MB }
  - customers:
      from: { path: "crm/2026-*.csv" }
      to: { path: "crm/{stream}.parquet", compression: snappy }
```

- **The most specific entry counts:** the name of a table, then `schema.*`, then `all`.
- **Settings of the connection,** such as an address or a database file, are the same for all tables. `elver connectors postgres` shows which those are.
- **A file connector can run a program** in place of `path`, with [`run`](programs.html). This is not in version 0.1.0: [build from source](install.html#build-from-source).

## where

Loads only the rows for which a condition is true. It is a setting of the source, which has to be a database: ClickHouse, MySQL, Postgres, SQL Server, SQLite or DuckDB.

```yaml part
streams:
  - customers
  - orders:
      from: { where: "status = 'paid' AND total > 100" }
```

- **The condition** is written in the SQL of the source, which applies it itself. A row for which it gives no answer is left out, as in any SQL.
- **At the top,** under `from`, it applies to every table, and each of them needs the columns it names. A table takes its own in place of that, or `where: null` to load all rows.
- **`elver check` and `elver plan`** have the database check it before anything moves.
- **If you change it,** `write: merge` reads everything again. `write: append` refuses until the old condition is back or the target is dropped. `write: replace` needs nothing.
- **A row that no longer matches** stays in the destination with `write: merge` or `append`. Only `replace` removes it.
- **A condition on the current time or on other tables** needs `read: full`. With a cursor, a row that starts to match later would be missed.
- **Not with `read: resume`** in Postgres, MySQL, MariaDB or SQL Server.
- **Keep secrets out of it.** It is shown in the plan and saved in the destination.

## columns

Load only these. The others are not even read.

@accepts columns

**If left out:** all columns.

```yaml part
streams:
  - customers: { columns: [id, name] }
```

## max_rejected

How many bad rows to leave out of each table before the load fails.

@accepts max_rejected

**If left out:** `0`, so one bad row stops the load. With `errors`, it is `1000`.

```yaml part
settings: { max_rejected: 100 }
```

## errors

Whether to save the bad rows, and where. [Bad rows](bad-rows.html) shows what is saved and how to correct it.

@accepts errors

**If left out:** `false`.

```yaml part
settings: { errors: true }
```

## together

Whether the tables are loaded as one. Files, Delta tables, Iceberg tables and topics of Kafka cannot be written this way.

@accepts together

**If left out:** `false`. Each table is read and committed on its own.

```yaml part
settings: { together: true }
```

## profile

How often to commit.

@accepts profile

**If left out:** `auto`.

```yaml part
settings: { profile: large }
```

## parallelism

How many lanes move data at a time.

@accepts parallelism

**If left out:** one for each processor core.

```yaml part
settings: { parallelism: 2 }
```

## name

The name under which the pipeline finds its saved place.

@accepts name

**If left out:** the file name without `.yaml`.

```yaml part
name: orders
```

## Names of tables

`orders` finds `public.orders`, if only one table has that name. Put a part that contains a dot itself in double quotes.

```yaml part
streams:
  - billing.invoices
  - 'public."odd.name"'
```

## Names in the destination

They follow the source, unless you choose one with `as`:

| Destination | `public.orders` in Postgres | `sales.orders` in Postgres |
|---|---|---|
| Postgres | `public.orders` | `sales.orders` |
| DuckDB | `main.orders` | `sales.orders` |
| MySQL | `orders` | `sales.orders` |
| SQL Server | `dbo.orders` | `sales.orders` |
| SQLite | `orders` | `sales_orders` |
| Files | `public.orders` | `sales.orders` |

- **The default schema** of the source becomes the default one of the destination: `public` in Postgres, `main` in DuckDB, `dbo` in SQL Server, and in MySQL the database in the address.
- **SQLite has no schemas,** so any other schema becomes the start of the name.
- **Files** keep the name you wrote, which `{stream}`, `{schema}` and `{table}` in a `path` can use.
- **No two tables** can have the same name in the destination.

## Many tables

`streams: all` takes every table of the source. A pattern takes those of one schema.

```yaml part
streams: ["public.*"]
```

Settings work there too. A table with an entry of its own takes that one.

```yaml part
streams:
  - all: { errors: true }
  - orders: { write: append, read: { cursor: id } }
```

## Variables

`${PG_URL}` is replaced by the environment variable. `${PG_HOST:-localhost}` falls back to `localhost`. Write `$$` for a dollar sign.

```yaml part
from:
  postgres:
    host: ${PG_HOST:-localhost}
    password: ${PGPASSWORD}
```

A variable that is not set and has no fallback is an error. Its content is always a single value: it cannot add settings.

## Mistakes in the file

All of them are reported at once, with their line and column.

@output bad-file

## YAML in short

- Only `true` and `false` are true and false. `no` and `on` are text.
- Put a number in quotes where text is meant: `password: "0123"`.
- Repeated keys, anchors, aliases and tags are refused.
