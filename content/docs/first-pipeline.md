title: Your first pipeline
description: Load two tables from Postgres into DuckDB, step by step.
kind: docs
lead: Load two tables from Postgres into DuckDB, from an empty file to a finished load.
about: from an empty file to a finished load
---
## Write the file

A pipeline is one YAML file: where the data comes from, where it goes, and which tables to load.

- `${PG_URL}` is an environment variable, so the password stays out of the file.
- DuckDB creates `warehouse.db` if it does not exist.
- `orders` finds the table `public.orders`.

```yaml title="orders.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { duckdb: { path: warehouse.db } }
streams: [orders, customers]
```

```sh title="In your shell"
export PG_URL=postgres://user:password@localhost:5432/shop
```

`elver init orders.yaml --from postgres --to duckdb` writes such a file for you, with every setting explained in it.

## Check it

`check` reads the file and reaches both ends. No data moves.

@output first-check

If something is wrong, it says what, and what to do about it.

@output first-check-bad

Mistakes in the file come with their line and column, all at once.

@output bad-file

## Look at the data

`preview` shows a few rows of a table with the types Elver sees. It does not touch the destination.

@output first-preview

## See the plan

`plan` says what a run would do. Anything you left open in the file was decided by Elver, and the last column says why.

@output first-plan

## Load

Rows arrive in a staging area first. Each table appears in one step, when it is complete.

@output first-run

Run it again whenever you like. This pipeline replaces both tables with a fresh copy each time.

## Look back

`status` shows past runs, and how far each table is loaded.

@output first-status

## Where to go from here

- [Load only what is new](load-only-new.html) instead of the whole table
- [Copy a whole database](copy-a-database.html)
- [Before you go live](before-you-go-live.html)
