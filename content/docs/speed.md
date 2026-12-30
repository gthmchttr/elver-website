title: Speed
description: How fast Elver reads and writes Arrow, Avro, ClickHouse, CSV, Delta Lake, DuckDB, Excel, Iceberg, JSON, Kafka, fixed-width, logfmt, MySQL, Parquet, Postgres, SQL Server and SQLite, compared with other tools.
kind: docs
lead: How fast each connector reads and writes 6 million rows, next to other tools that do the same work. Excel files have 1 million rows. The tables show where another tool is faster.
about: every connector, and how it was measured
---
## Reading

@speeds read

## Writing

@speeds write

## How it was measured

- **Reading** is from the source into nothing. Elver passes the rows to a test program that counts and drops them. A library keeps them all in memory, and a database program writes them to `/dev/null`.
- **Writing** is from memory into the destination. For Elver, a test program sends an uncompressed Arrow file from memory. A library starts from an Arrow table in memory, and a database program from a CSV or tab-separated file in memory.
- **Iceberg** is measured from and to Parquet files on a local disk. Reading is from a table into a Parquet file, and writing from a Parquet file into a table. Spark's time includes its start.
- **Time** of a command is from its start to its end, and Elver is timed as a whole command, with its start-up. A library is timed for the call alone, without start-up and loading the library. It is the median of three runs. A run that takes longer than 2.5 minutes, or needs more memory than the machine has, is stopped.
- **CPU** is the processor time of the tool and of the database server.
- **Memory** is the most used at one time, without the database server. For writing, the rows to be written are not counted.
- **Data:** the table `lineitem` of the TPC-H benchmark, 16 columns. Fixed-width files have no blanks at the ends of its comments, because Elver does not write such a value into them.
- **Machine:** 4 processor cores and 16 GB of memory, with databases and tools on the same one. Postgres 18, MySQL 8.4, SQL Server 2025 (CU11, Developer edition) and ClickHouse 26.12 run in containers, with the settings that these come with, except that Postgres writes its log for CDC (change data capture), MySQL allows `LOAD DATA LOCAL`, and the source database of SQL Server allows snapshot isolation.
- **Kafka** 4.4.0 runs on the same machine, with a topic of 4 partitions and rows as JSON, 2.19 GB in all. Elver writes in transactions. CPU and memory were not measured.
- **Settings:** Elver has its defaults. The others have the faster settings where there is a choice: DuckDB may ignore the order of rows, and Polars reads databases over four connections. Parquet files are written with zstd, Arrow files with LZ4 and Avro files with Snappy by every tool.
- **Check:** the number of rows and the sum of one column. A database program that writes to `/dev/null` is not checked, except `bcp`, which says how many rows it copied.

Your data and your machine will give other numbers.

@tools

## Make it faster

- **Load only what is new.** [Use a cursor](connectors.html#read-cursor), or `read: resume`.
- **Load fewer columns.** With `columns`, databases do not even read the others.
- **Split compressed files.** A large compressed file is read by one lane. Several smaller ones are read at the same time.
- **Write JSON with one object on each line.** A large list is read by one lane.
- **Merging into a large Postgres table needs an index on the key.** Drop other indexes before a first large load, and create them again after it.
- **Read tables rather than views.** A view is read by one lane.
- **Set `parallelism`** to the number of processor cores that Elver may use. It uses all of them by default.
