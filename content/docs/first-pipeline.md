title: Your first pipeline
description: Write a pipeline file, check it, and load two Postgres tables into DuckDB.
kind: docs
---
This page loads two tables from Postgres into a DuckDB file.

> **Planned:** the `elver` command and both connectors are still being built. The pipeline file is real: its format exists and is checked as described here.

## Write the file

Create a file called `orders.yaml`:

```yaml title="orders.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { duckdb: { path: warehouse.db } }
streams: [public.orders, public.customers]
```

Each name under `streams` is a schema and a table, joined by a dot.

`elver init` can write this file for you. It asks for the two systems, tests both and lists the tables it finds.

## Keep the password out of it

`${PG_URL}` stands for an environment variable. Set it in your shell, with the address of your own database:

```sh title="In your shell"
export PG_URL='postgres://user:password@localhost/shop'
```

The file holds no secrets, so you can share it or keep it in version control.

## Look before you load

Three commands show what will happen. None of them changes the destination.

| Command | What it does |
|---|---|
| `elver check` | Checks the file and connects to both systems |
| `elver plan` | Says how each table will be loaded, and why |
| `elver preview` | Shows a few rows |

If something is wrong, every problem is listed at once, with its line and column.

## Run it

`elver run` loads both tables. `elver status` says how the last runs went.

Run it again whenever you want fresh data.

## Choose how a table is loaded

Elver picks a way to load each table from what both sides support and the table's key. You can choose for yourself. This version merges only the orders that were updated since the last run:

```yaml title="orders.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { duckdb: { path: warehouse.db } }
streams:
  - public.orders:
      read: { cursor: updated_at }
      write: merge
      key: id
  - public.customers
```

[How loading works](loading.html) helps you choose, and [The pipeline file](pipeline-file.html) lists every option.
