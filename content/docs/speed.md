title: Speed
description: How fast Elver loads data between CSV, JSON, Postgres, SQLite and DuckDB, compared with other tools.
kind: docs
lead: How long the same load takes with Elver and with other tools, some faster and some slower.
about: compared with other tools
---
## Your source and destination

@choice speed

`psql` and `sqlite3` use one processor core. Elver, DuckDB and Polars use all of them. Elver also saves where the load ended, checks that every row arrived, and shows a table only when it is complete.

## How it was measured

- **Data:** the table `lineitem` of the TPC-H benchmark, 16 columns, from 100 thousand to 6 million rows. As CSV, 6 million rows are 766 MB.
- **Machine:** 4 processor cores and 16 GB of memory, with source, destination and tool on the same one. Postgres 18 runs in a container.
- **Time:** from the start of the command to its end. It is the median of three runs, or one run if a load takes longer than 30 seconds. Loads that take longer than 2.5 minutes are stopped.
- **CPU:** the processor time of the tool and of Postgres together.
- **Memory:** the most that the tool used at one time, without Postgres.
- **Check:** after each load, the number of rows, two sums and the earliest date were compared with the source.

Your data and your machine will give other numbers.

@tools

pandas, dlt, Sling and ingestr were measured on some routes only. A graph shows every tool that was measured on that route.

## Make it faster

- **Load only what is new.** The fastest row is the one that is not loaded. [Use a cursor](load-only-new.html), or `read: resume`.
- **Load fewer columns.** With `columns`, databases do not even read the others.

@when from=files
- **Split compressed files.** A large compressed file is read by one lane. Several smaller ones are read at the same time.

@when from=json
- **Write one object on each line.** A large list is read by one lane.

@when to=sqlite
- **SQLite takes one writer at a time,** so the whole load uses one lane.

@when to=postgres
- **Merging into a large table needs an index on the key.** Drop other indexes before a first large load, and create them again after it.

@when from=postgres
- **Views are read by one lane.** Tables are read in several parts.

- **Set `parallelism`** to the number of processor cores that Elver may use. It uses all of them by default.
