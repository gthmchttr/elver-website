title: Speed
description: How fast Elver loads 6 million rows between Arrow, Avro, CSV, Excel, JSON, Parquet, MySQL, Postgres, SQL Server, SQLite and DuckDB, compared with other tools.
kind: docs
lead: The time to load 6 million rows with Elver, next to the fastest other tool on the same route. Routes with Excel files have 1 million rows.
about: every route, and how it was measured
---
## All routes

@speeds

Each route has a graph with all tools and table sizes on its own page.

## How it was measured

- **Data:** the table `lineitem` of the TPC-H benchmark, 16 columns, from 100 thousand to 6 million rows. As CSV, 6 million rows are 766 MB. A sheet of Excel holds 1,048,576 rows, so routes with Excel files stop at 1 million rows.
- **Machine:** 4 processor cores and 16 GB of memory, with source, destination and tool on the same one. Postgres 18, MySQL 8.4 and SQL Server 2025 (CU11, Developer edition) run in containers, with the settings that these come with, except that Postgres writes its log for CDC (change data capture), with `wal_level = logical`, MySQL allows `LOAD DATA LOCAL`, and SQL Server may use 6 GB of memory and its source database allows snapshot isolation.
- **Settings of Elver:** all defaults. The pipeline names a source, a destination and a table, and nothing else, so the types of CSV and JSON are worked out as part of the time.
- **Settings of the others:** the faster ones where there is a choice. `mysql`, `psql` and `sqlite3` load into a table whose types are set, DuckDB may ignore the order of rows, and Polars reads databases over four connections. `mysql` writes a CSV file with tabs. `bcp` reads and writes tab-separated rows, so a second program reads or writes the files. A CSV file goes into SQL Server with `BULK INSERT`.
- **Parquet:** files are written with zstd by every tool.
- **Arrow and Avro:** Arrow files are written with LZ4 and Avro files with Snappy by every tool.
- **Time:** from the start of the command to its end. It is the median of three runs, or one run if a load takes longer than 30 seconds. Loads that take longer than 2.5 minutes are stopped, and so are loads that need more memory than the machine has, or than SQL Server may use. The tables say which it was. A table also says if a number of a shorter load comes from fewer than three runs.
- **Arrow, Avro and Excel files:** many tools other than Elver and DuckDB were not measured with 100 thousand rows. openpyxl and Sling take more than 2.5 minutes from Excel files to Excel files with 1 million rows, and are not in that table.
- **CPU:** the processor time of the tool and of the database servers together.
- **Memory:** the most that the tool used at one time, without the database servers. With `BULK INSERT`, the server does the work, so only the program that asks for it is counted.
- **Check:** after each load, the number of rows, two sums and the earliest date were compared with the source.

`mysql`, `mysqldump`, `bcp`, `psql` and `sqlite3` use one processor core. Elver, DuckDB, mysqlsh and Polars use all of them. Elver also saves where the load ended, checks that every row arrived, and shows a table only when it is complete.

Your data and your machine will give other numbers.

@tools

pandas, dlt, Sling and ingestr were measured on some routes only. A graph shows every tool that was measured on that route.

## Make it faster

- **Load only what is new.** [Use a cursor](connectors.html#read-cursor), or `read: resume`.
- **Load fewer columns.** With `columns`, databases do not even read the others.
- **Split compressed files.** A large compressed file is read by one lane. Several smaller ones are read at the same time.
- **Write JSON with one object on each line.** A large list is read by one lane.
- **Merging into a large Postgres table needs an index on the key.** Drop other indexes before a first large load, and create them again after it.
- **Read tables rather than views.** A view is read by one lane.
- **Set `parallelism`** to the number of processor cores that Elver may use. It uses all of them by default.
