title: Your first pipeline
description: Write a pipeline file, check it, and load two Postgres tables into DuckDB.
kind: docs
---
This page loads two tables from Postgres into a DuckDB file.

You need the `elver` command and the Postgres and DuckDB connectors. [Install Elver](install.html) shows how to get them.

## Write the file

Create a file called `orders.yaml`:

```yaml title="orders.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { duckdb: { path: warehouse.db } }
streams: [public.orders, public.customers]
```

Each name under `streams` is a schema and a table, joined by a dot.

Or let `elver init` write a new file to start from. It never overwrites one, and it lists every setting of the two connectors, with a line of help for each:

```sh title="In your shell"
elver init orders.yaml --from postgres --to duckdb
```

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
| `elver preview` | Shows a few rows of the source |

Each takes the name of the file, as in `elver check orders.yaml`. If something is wrong with the file, every problem is listed at once, with its line and column.

This is what `elver plan` says about the two tables:

```text title="elver plan orders.yaml"
public.orders  3 columns
public.customers  2 columns
  read      full                without a cursor, only a full read is sure to miss nothing
  write     replace             the whole table is read
  key       id                  the source's primary key
  commits   one                 a full read is one moment in time, so if it fails it starts again
  start     from the beginning  every run reads the whole table
```

## Run it

`elver run` loads both tables:

```text title="elver run orders.yaml"
Loaded 2 streams. 1,540 rows in 0.4 s, 3k rows/s

  stream            result   rows   time  rows/s  rejected
  public.orders     loaded  1,200  0.1 s     20k         -
  public.customers  loaded    340  0.1 s      5k         -
```

`elver status orders.yaml` says how the last runs went. Run the pipeline again whenever you want fresh data.

Press Ctrl-C to stop a run. The destination keeps what was committed, and nothing else.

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
