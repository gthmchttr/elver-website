title: Copy a whole database
description: Move every table of a Postgres database into one SQLite file, once or regularly.
kind: docs
lead: Move every table of a Postgres database into one SQLite file, once or as often as you like.
about: every table, once or regularly
---
## Write the file

List the tables under `streams`.

- `customers` finds `public.customers`, because `public` is the default schema of Postgres.
- A table in another schema, such as `billing.invoices`, needs a new name with `as`. SQLite has no schemas.
- `write: merge` gives the new tables their primary keys.
- `together: true` copies all tables as of the same moment.

```yaml title="shop.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { sqlite: { path: shop.db } }
streams:
  - customers
  - orders
  - billing.invoices: { as: billing_invoices }
defaults: { read: full, write: merge }
options:  { together: true }
```

With many tables, let Postgres write the list. Rename any two that would get the same name.

```sh title="In your shell"
psql "$PG_URL" -At -c "
  select '  - ' || schemaname || '.' || tablename
         || ': { as: ' || tablename || ' }'
  from pg_tables
  where schemaname not in
    ('pg_catalog', 'information_schema')
  order by 1"
```

## Look before you load

`plan` says what a run will do, and why. No data moves.

@output copy-plan

## Load

All tables appear in SQLite at once. If the run fails, the file holds what it held before.

@output copy-run

## Keep it in sync

Change `read` to `resume`. The first run copies everything, and every later run loads only what changed, including deleted rows. Postgres has to be [set up for it](follow-postgres.html).

```yaml part
defaults: { read: resume, write: merge }
```

## What is copied

Elver moves your data, not the rules around it.

| Copied | Not copied |
|---|---|
| Tables, rows and `NOT NULL` | Foreign keys, unique rules and other indexes |
| Primary keys, with `merge` | Default values, triggers and functions |
| Decimals, as exact text | View definitions: a view you list becomes a table |
| Arrays and JSON, as JSON text | Users and permissions |

If a program will work on the copy, create its tables and rules there first. Elver fills them and keeps the rules.
