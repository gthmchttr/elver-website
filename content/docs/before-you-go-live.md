title: Before you go live
description: What to check before a pipeline runs on its own.
kind: docs
lead: A short list to go through before a pipeline runs on its own.
about: what to check first
---
## Read the plan once

Go through the last table line by line. It names every choice and its reason.

@example plan

## Nothing goes missing

- **A cursor does not see deleted rows,** or rows saved late with an older value. [What a cursor cannot see](connectors.html#read-cursor).
- **Put new rows in new files.** With `read: resume`, a file that changes after it was loaded is an error.
- **A condition in `where`** leaves a row in the destination when it no longer matches, unless you use `replace`.
- **The name of a pipeline is its memory.** If you rename the file, set `name` to the old name. Otherwise Elver starts from the beginning, or refuses to append.

## Check the first load

Run the same query on both sides and compare. A count finds missing rows, and a sum finds wrong values.

```sql title="On both sides"
SELECT count(*), max(id), sum(total) FROM orders;
```

Elver itself compares the number of rows sent and received before every commit.

## Safe connections and few rights

- **Use `sslmode: verify-full`** for ClickHouse, Postgres, MySQL and SQL Server on a network you do not trust.
- **Give Elver a user of its own** with only the rights it needs, in [ClickHouse](clickhouse.html#rights), [Postgres](postgres.html#rights), [MySQL](mysql.html#rights) and [SQL Server](sqlserver.html#rights).
- **Keep passwords in environment variables,** not in the file.

## Room for the load

- **Disk space:** a replace holds the old and the new rows for a moment.
- **Postgres:** an index on the key makes merging into a large table faster. Tables created by Elver have none.
- **MySQL:** without `local_infile = ON`, loads into it are [slower](mysql.html#how-rows-arrive).
- **Delta tables:** run `VACUUM` with another program now and then. With `read: resume`, keep the versions that are not loaded yet.
- **Iceberg tables:** expire snapshots and join small files with another program now and then. With `read: resume`, keep the snapshots that are not loaded yet.
- **Kafka:** consumers of topics that Elver writes set `isolation.level=read_committed`. With `read: resume`, run more often than the topics forget.
- **Files of SQLite and DuckDB** cannot be written by another program during a load.
- **If you use CDC with Postgres,** set `max_slot_wal_keep_size`. [Why](postgres.html#cdc).
- **If you use CDC with MySQL or MariaDB,** set `binlog_expire_logs_seconds` to several days. [Why](mysql.html#cdc).
- **If you use CDC with SQL Server,** set `CHANGE_RETENTION` to several days. [Why](sqlserver.html#cdc).

## Tables that exist already

- **Your own columns:** `replace` fills a table anew. Use `merge` to keep the values of columns you added.
- **`NOT NULL`:** if the source allows empty values, Elver allows them in the destination too. The plan says so.

## Someone notices a failure

- [Alert on the exit code](schedule.html#notice-a-failure). Elver sends no messages of its own.
- Run the pipeline again after a failure. It continues where it stopped, and no row is loaded twice.
