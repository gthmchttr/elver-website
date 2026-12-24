title: Introduction
description: What Elver is, what it does, and where to begin.
kind: docs
---
Elver is a command-line tool that loads data from A to B. A and B can each be files or a database. You describe the load in one short file, and Elver moves the rows.

> **Version 0.0.1, in early development.** The core, the pipeline file and the connector SDK exist. The `elver` command and the CSV, JSON, Postgres, SQLite and DuckDB connectors are still being built. These pages describe how Elver works as designed, and mark what is planned.

## What a pipeline looks like

```yaml title="orders.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { duckdb: { path: warehouse.db } }
streams: [public.orders, public.customers]
```

`from` is where the data is, `to` is where it goes, and `streams` lists the tables to load. Everything else has a default.

## What Elver takes care of

- **Correct loads.** New data becomes visible in one atomic commit, together with a note of where the load ended. A crash never leaves half a commit behind.
- **Loading only what is new.** Elver can read whole tables, only rows that moved since the last run, or every change a database records.
- **Speed.** Rows go directly from the source to the destination, in parallel, in a compact column format called Arrow.
- **Clear errors.** The whole file is checked before anything runs. You see every mistake at once, and no message repeats a value from your file.

## What it runs on

Elver runs on your machine, for as long as the load takes. There is no server to keep running. Scheduling, transforming data and object storage are outside its scope, and so is Windows.

## Where to go next

- [Your first pipeline](first-pipeline.html) goes from an empty file to a finished load.
- [The pipeline file](pipeline-file.html) lists every option.
- [How loading works](loading.html) explains append, replace, merge and what happens after a crash.
