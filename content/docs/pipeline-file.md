title: The pipeline file
description: Every setting of an Elver pipeline file, with its default and an example.
kind: docs
lead: One YAML file says what to load, from where, to where. Elver decides everything you leave out.
about: every setting, with examples
---
## The whole file

Five parts, and only the first three are needed.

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

`elver plan orders.yaml` shows what Elver chose for everything else, and why.

| Setting | Under `settings` | Under one table |
|---|---|---|
| `read`, `write`, `key`, `columns`, `max_rejected`, `errors` | For every table that does not set its own | For that table |
| `as` | no | For that table |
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

**If left out:** the same name.

```yaml part
streams:
  - customers: { as: crm.people }
```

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

Whether the tables are loaded as one. Files cannot be written this way.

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

`orders` finds `public.orders`, if only one table has that name. It arrives in the default schema of the destination. Put a part that contains a dot itself in double quotes.

```yaml part
streams:
  - billing.invoices
  - 'public."odd.name"'
```

## Many tables

`streams: all` takes every table of the source. A pattern takes those of one schema. If the destination has no schemas, list the tables instead.

```yaml part
streams: ["public.*"]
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
