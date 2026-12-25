title: Copy a whole database
description: Move every table of a database into another database or into files, once or regularly.
kind: docs
lead: Move every table at once, one time or as often as you like.
about: every table, once or regularly
needs: from=databases scenario=whole,keep,follow
---
## Write the file

@when from=postgres to=sqlite scenario=whole
- `customers` finds `public.customers`, because `public` is the default schema of Postgres.
- A table in another schema, such as `billing.invoices`, needs a new name with `as`. SQLite has no schemas.

@when from=duckdb,sqlite scenario=whole
- `streams: all` takes every table of the source.

@when from=postgres to=duckdb,postgres,csv,json scenario=whole
- `streams: all` takes every table of every schema, except those of Postgres itself. `streams: ["public.*"]` takes one schema.

@when to=databases scenario=whole,follow
- `together: true` copies all tables as of the same moment and commits them at once.

@when scenario=follow
- `read: resume` copies everything on the first run, and only what changed on every later one. Postgres has to be [set up for it](follow-postgres.html).

@when scenario=keep
- `write: merge` updates and adds rows. Rows deleted in {{from}} stay in {{to}}.

@choice yaml

## Let Postgres write the list {when: from=postgres to=sqlite}

With many tables, let Postgres write them down. Rename any two that would get the same name.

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

@choice plan

## Load

@when to=databases scenario=whole,follow
All tables appear in {{to}} at once. If the run fails, {{to}} holds what it held before.

@when to=files
Each table appears when it is complete.

@when to=databases scenario=keep
Each table appears when it is complete.

@choice run

## Load again

@when scenario=whole
Every run copies everything again and replaces the old copy.

@when scenario=follow
Only the 12 rows that were added, changed or deleted are loaded.

@when scenario=keep
Everything is read again. Changed rows are updated.

@choice again

## Keep the copy exact with less work {when: from=postgres to=databases scenario=whole,keep}

Change `read` to `resume`. Later runs then load only what changed, deleted rows included. Postgres has to be [set up for it](follow-postgres.html).

```yaml part
defaults: { read: resume, write: merge }
options:  { together: true }
```

## Primary keys {when: to=databases}

`write: merge` gives the tables it creates in SQLite their primary keys. Tables that Elver creates in Postgres and DuckDB have none.

```yaml part
defaults: { read: full, write: merge }
```

## What is copied

Elver moves your data, not the rules around it.

| Copied | Not copied |
|---|---|
| Tables and rows | Foreign keys, unique rules and other indexes |
| `NOT NULL`, into databases | Default values, triggers and functions |
| Arrays and JSON, as JSON | View definitions: a view you list becomes a table |
| Decimals, exactly | Users and permissions |

If a program will work on the copy, create its tables and rules there first. Elver fills them and keeps the rules.
