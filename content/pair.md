@when to=kafka
> **Consumers need `isolation.level=read_committed`.** Kafka's own default is `read_uncommitted`: such a consumer also gets rows of loads that failed, and gets them again when the load is repeated.

## Example

@when from=clickhouse,delta,duckdb,mysql,postgres,sqlite,sqlserver
This loads two tables from {{from}} into {{to}}. Save it as `{{file}}`.

@when from=kafka
This loads the topics `orders` and `customers` into {{to}}. Their values are JSON. A run reads what is there when it begins, and ends: run it as often as you need new rows, or [keep it running](follow.html). Save it as `{{file}}`.

@when from=delta
Each folder in `lake` is one table.

@when from=iceberg
The tables are those of the namespace `lake`.

@when from=files
This loads two tables from {{from}} into {{to}}. Each subfolder of `data` is one table. Save it as `{{file}}`.

@pair yaml

@when to=iceberg
`catalog` is the address of an Iceberg REST catalog. The one here runs on this machine and has no login. [How to name and log in to yours](iceberg.html#the-catalog).

@when from=iceberg to=arrow,avro,clickhouse,csv,delta,duckdb,excel,json,kafka,lines,mysql,parquet,postgres,sqlite,sqlserver
`catalog` is the address of an Iceberg REST catalog. The one here runs on this machine and has no login. [How to name and log in to yours](iceberg.html#the-catalog).

@when to=kafka
A topic cannot be replaced, so the pipeline names `write`. With `full` and `append`, every run sends all rows again.

@environment

Then run it. `check` reaches both ends, `plan` says what will happen and why, and `run` loads.

<div class="steps"><div class="term"><p class="cmd">elver check {{file}}</p><p class="cmd">elver plan {{file}}</p><p class="cmd">elver run {{file}}</p></div></div>

This is what `run` prints:

@pair run

## Settings

Only `from`, `to` and `streams` are needed. Everything else has a default, and every name links to an example.

### What to load, and how

These go under `settings` for all tables, or under one table for that table alone.

@options stream

These go under `settings` and apply to the whole load. `name` stands at the top of the file.

@options load

### Source: {{from}}

They go under `from`, next to the name of the connector.

@options from

### Destination: {{to}}

They go under `to`, next to the name of the connector.

@options to

## Speed

@pair speed

[How it was measured](speed.html), and what makes a load faster.

## Limits

### Reading from {{from}}

@when from=postgres
- **Versions:** Postgres 15 to 19.
- **Deletes** are only noticed by `read: resume`, which is CDC (change data capture): it reads the change log. A cursor cannot see them.
- **Views** are read by one lane. Tables are read in several parts at once.
- **Tables cannot be emptied, dropped or altered** while they are read. Reading and writing them is fine.
- **Infinite dates**, `NaN` in a `numeric` with a precision, and the time `24:00:00` cannot be loaded. Such a row counts as a bad row.
- **Connection poolers** such as PgBouncer must be in session mode.

@when from=mysql
- **Versions:** MySQL 8.0 and newer, MariaDB 10.11 and newer.
- **Deletes** are only noticed by `read: resume`, which is CDC (change data capture): it reads the binary log. A cursor cannot see them.
- **CDC** needs the binary log with whole rows, and a primary key, or a unique index on columns that are `NOT NULL`, on each table. [What it needs](mysql.html#cdc).
- **With `read: resume`,** `where` is not possible, and views are not followed. Neither are tables whose rows a foreign key deletes or updates, before MySQL 9.6 and in MariaDB.
- **Views, and tables whose primary key does not start with a number or text,** are read by one lane.
- **Tables cannot be altered, emptied or dropped** while they are read. Reading and writing them is fine.
- **Dates without a month or day,** such as `0000-00-00`, make a bad row, unless you set `zero_dates`.

@when from=clickhouse
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **Versions:** tested with ClickHouse 26.8 and 26.12. Elver uses the HTTP interface, port 8123 or 8443, not port 9000.
- **No change log:** `read: resume` is not possible. Use a cursor for new and changed rows.
- **Deletes** are only noticed when the whole table is loaded.
- **Only a `ReplacingMergeTree` reports a key.** Name the `key` for other tables if you want to merge.
- **`ReplacingMergeTree`, `SummingMergeTree` and other engines that combine rows** are read with `FINAL`, by one query. Views are read by one query too.
- **A table that merges all the time** can need several tries.
- **A read-only user** needs `readonly = 2` and `SELECT` on `system.parts`. [Rights](clickhouse.html#rights)
- **`AggregateFunction` columns** are refused. Read them through a view.

@when from=clickhouse to=clickhouse
- **A table cannot be loaded into itself.** Name another database or another table.

@when from=sqlserver
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **Versions:** SQL Server 2017 and newer, tested with 2019, 2022 and 2025 on Linux. Azure SQL is not tested.
- **Logins** of SQL Server and of Microsoft Entra ID work. Windows logins do not.
- **Snapshot isolation** has to be allowed in the database, unless you set `consistency`. [How to](sqlserver.html#before-the-first-load)
- **Deletes** are only noticed by `read: resume`, which is CDC (change data capture) through Change Tracking. A cursor cannot see them.
- **CDC** needs change tracking on the database and on each table, and a primary key. [What it needs](sqlserver.html#cdc).
- **With `read: resume`,** `where` is not possible, and views and tables in memory are not followed.
- **Views and tables without an index** are read by one lane.
- **Tables cannot be altered or emptied** while they are read, or the load fails. Writing them is fine.
- **A time with seven digits after the point** loses the last one. `elver plan` names such columns.

@when from=sqlite
- **No change log:** `read: resume` is not possible. Use a cursor for new and changed rows.
- **Deletes** are only noticed when the whole table is loaded.
- **Views and `WITHOUT ROWID` tables** are read by one lane.
- **Without a write-ahead log,** other programs cannot commit until the read is over.
- **Dates kept as numbers** are read as numbers, unless you set `types`.

@when from=duckdb
- **Versions:** database files of DuckDB 2.
- **No change log:** `read: resume` is not possible. Use a cursor for new and changed rows.
- **Deletes** are only noticed when the whole table is loaded.
- **No other program can write to the file** while it is read.
- **`GEOMETRY` and `VARIANT` columns** are refused. Leave them out, or convert them in a view.
- **Views** are read by one lane.

@when from=delta
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **No `where` yet.**
- **A Delta table has no primary key.** Name the `key` under `delta` if you want to merge.
- **Updates and deletes** are loaded by `read: resume` only with a Change Data Feed and `key`. Without them, it stops after an update or delete, with `read in full again`. [Details](delta.html#resume-from-the-last-version)
- **`void`, `interval` and `variant` columns** are refused.
- **A read that loses files to `VACUUM`** starts again.

@when from=delta to=delta
- **A table cannot be loaded into itself.** Name another folder.

@when from=iceberg
- **Beta:** tested with Apache's own test catalog, not yet with others.
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **A REST catalog is needed.** Glue and S3 Tables are not supported.
- **No `where` yet.**
- **Name the `key`** under `iceberg` if you want to merge and the tables have no identifier fields.
- **`read: resume` loads added rows only.** If rows were changed or deleted, it stops with `read in full again`. [Details](iceberg.html#resume-from-the-last-snapshot)
- **Data files in Avro or ORC,** format version 4, and types such as `variant` or `geometry` are refused.
- **A read that loses files because a snapshot expired** starts again.

@when from=duckdb to=duckdb
- **One file cannot be both** source and destination.

@when from=kafka
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **Versions:** Kafka 3.9 and newer, tested with 3.9 and 4.4. Redpanda is tested by hand.
- **No cursor and no `where`.** Use `read: resume`.
- **Without `value`,** each message is loaded as it is, as bytes.
- **`protobuf`** and schemas that refer to other schemas are refused.
- **A topic forgets.** If rows expire before they are loaded, `resume` asks for a full load.
- **A run ends** at the last message that was there when it began.

@when from=kafka to=kafka
- **A topic cannot be loaded into itself.** Here the copy gets the prefix `copy.`.
- **With `value: json`,** the key of a message is not loaded, unless `changes` is `true`.

@when from=csv
- **Files must be UTF-8.**
- **A compressed file is read by one lane.** Several smaller ones are faster than a large one.
- **Money needs a type.** Without `decimal`, amounts are read as floats.
- **A file that changes after it was loaded** is an error with `read: resume`. Put new rows in new files.
- **No keys:** name them with `key` if you want to merge.

@when from=arrow
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **A file compressed as a whole,** such as `.arrow.gz`, is refused.
- **Union types** are refused.
- **Times finer than a microsecond** make a bad row, unless you set `nanoseconds`.
- **`NaN` and infinity** inside a list, struct or map make a bad row.
- **A file that changes after it was loaded** is an error with `read: resume`. Put new rows in new files.
- **No keys:** name them with `key` if you want to merge.

@when from=avro
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **The top of the schema** has to be a record.
- **A block or a row larger than 256 MB** and `bzip2` compression are refused.
- **Times finer than a microsecond** make a bad row, unless you set `nanoseconds`.
- **A file that changes after it was loaded** is an error with `read: resume`. Put new rows in new files.
- **No keys:** name them with `key` if you want to merge.

@when from=excel
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **One sheet of each workbook** is the table. Without `sheet`, it is the first one that is not hidden.
- **A workbook is read by one lane.** Several smaller ones are faster than a large one.
- **A formula that was never calculated,** and an error such as `#DIV/0!`, make a bad row.
- **Password-protected workbooks** cannot be read.
- **Money needs a type.** Without `decimal`, amounts are read as floats.
- **A file that changes after it was loaded** is an error with `read: resume`. Put new rows in new files.
- **No keys:** name them with `key` if you want to merge.

@when from=lines
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **A file needs `format`** unless its name ends in `.fwf` or `.logfmt`. All tables of one side have the same format.
- **Files must be UTF-8.** A line can have up to 128 MB.
- **Fixed-width files need `columns`.** Widths are characters, not bytes.
- **A key that is not among the first rows** of logfmt rejects its row. Set its type, or `sample_rows: 0`.
- **A compressed file is read by one lane.** Several smaller ones are faster than a large one.
- **A file that changes after it was loaded** is an error with `read: resume`. Put new rows in new files.
- **No keys:** name them with `key` if you want to merge.

@when from=json
- **Files must be UTF-8.** One record can have up to 128 MB.
- **A list or a compressed file is read by one lane.** One object on each line is faster.
- **A key that first appears after the sampled rows** rejects its row. Set its type, or `sample_rows: 0`.
- **A file that changes after it was loaded** is an error with `read: resume`. Put new rows in new files.
- **No keys:** name them with `key` if you want to merge.

@when from=parquet
- **Encrypted files** cannot be read.
- **Times finer than a microsecond** make a bad row, unless you set `nanoseconds`.
- **`NaN` and infinity** inside a list, struct or map make a bad row.
- **A file that changes after it was loaded** is an error with `read: resume`. Put new rows in new files.
- **No keys:** name them with `key` if you want to merge.

### Writing to {{to}}

@when to=kafka
- **Consumers need `isolation.level=read_committed`.**
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **No `replace`:** a topic cannot be emptied and filled in one step. Use `append`, or `merge` into a compacted topic.
- **Streams are committed one by one,** so `together: true` is refused.
- **Each value is a JSON object.** Avro is not written.
- **A topic that exists is left as it is.** For `merge` it needs `cleanup.policy=compact`.

@when to=mysql
- **Versions:** MySQL 8.0 and newer, MariaDB 10.11 and newer.
- **The fastest way in** needs `local_infile = ON` on the server. Without it, rows go in with `INSERT`, which is slower.
- **Tables need the engine InnoDB.**
- **A table that a foreign key points to** cannot be replaced if that would delete or change rows of other tables. Use `merge`.
- **Text in a key** can have at most 768 characters, and less if the key has several columns.
- **Exact numbers** can have up to 65 digits, 30 of them after the point. Dates start with the year 1000. There is no `NaN` and no infinity.
- **Proxies** that hand each transaction to another connection do not work.
- **Disk space:** a replace holds the old and the new rows for a moment.

@when to=clickhouse
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **Versions:** tested with ClickHouse 26.8 and 26.12. ClickHouse Cloud cannot be a destination.
- **Tables must be of the MergeTree family,** not `Replicated` or `Shared`, in a database with the engine `Atomic`. Views and `Distributed` tables are refused.
- **Tables are not committed together,** because ClickHouse has no transactions.
- **`append` moves one partition at a time,** so a reader can see part of a load.
- **`merge` writes a new copy of the table,** which needs time and disk space.
- **Do not write to a table by other means** while Elver merges into it or replaces it, or rows can be lost.
- **Materialized views** on a target do not see the rows that Elver loads.
- **`Array`, `Map`, `Tuple`, `JSON` and computed columns** of an existing table cannot be written.
- **Dates and timestamps** go from 1900 to 2299.

@when to=delta
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **Tables are not committed together,** because each has a log of its own.
- **`merge` needs deletion vectors** and no Change Data Feed. New tables are made that way. [What is refused](delta.html#what-is-refused)
- **The keys of a merge** stay in memory until its commit.
- **The type of a column** never changes.
- **Old files** stay until another program runs `VACUUM`.

@when to=iceberg
- **Beta:** tested with Apache's own test catalog, not yet with others.
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **A REST catalog is needed.** Glue and S3 Tables are not supported.
- **Tables are not committed together.** Each commits on its own.
- **`merge` needs format version 2.** Tables of version 3 can be appended to and replaced. New tables have version 2. [What is refused](iceberg.html#what-is-refused)
- **The keys of a merge** stay in memory until its commit.
- **Types only become wider:** `int` to `bigint`, `real` to `double`, and more digits in a `decimal`.
- **Old snapshots and small files** stay until another program removes or joins them.

@when to=sqlserver
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **Versions:** SQL Server 2017 and newer, tested with 2019, 2022 and 2025 on Linux. Azure SQL is not tested.
- **Logins** of SQL Server and of Microsoft Entra ID work. Windows logins do not.
- **A table that a foreign key points to** cannot be replaced if that would delete or change rows of other tables. Use `merge`.
- **Text in a key** can have at most 850 characters. Keys that differ only in trailing spaces, or in case or accents where the column ignores them, make a merge fail.
- **Computed, `rowversion`, `geometry`, `geography` and encrypted columns** cannot be written.
- **Dates** go from year 1 to 9999. There is no `NaN` and no infinity.
- **One load at a time** writes a table. A second one waits.

@when to=postgres
- **Versions:** Postgres 15 to 19.
- **New tables have no primary key or index.** Add them after the first load. An index on the key makes merging into a large table faster.
- **A table that a foreign key points to** cannot be replaced. Use `merge`.
- **Disk space:** a replace holds the old and the new rows for a moment.

@when to=duckdb
- **Versions:** database files of DuckDB 2.
- **No other program can open the file** during a load.
- **New tables have no primary key or index.**
- **A table that a foreign key points to** cannot be replaced. Use `merge`.
- **The order of rows is not kept.**

@when to=sqlite
- **One lane:** SQLite allows one writer at a time, and other programs cannot write during a load.
- **Decimals are stored as text,** because SQLite would keep only about 15 digits. Compare them with `CAST(total AS REAL)`.
- **No schemas:** `billing.invoices` becomes `billing_invoices`, unless you choose a name with `as`.
- **`NaN`, and dates outside the years 0 to 9999,** are refused.
- **New tables have a primary key only with `write: merge`.**

@when to=files
- **No `merge`:** files have no keys, so a row cannot be found and changed.
- **Tables are not committed together.** Each appears when it is complete.
- **`append` needs a folder.** It adds a file for each load, or several with `partition_by` or a limit for the size.
- **Keep the folder `.elver`** next to the files. It says what is already there.

@when to=text
- **Files do not hold types.** Set them again when you read the files.

@when to=arrow
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **`numeric` without a precision** is written as text, because Arrow decimals have a fixed one.
- **A new column** is only in new files. Some programs need to be told to read files with different columns together.

@when to=avro
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **`numeric` and `json`** are written as strings, which other programs read as strings.
- **A column name** with other characters than letters, digits and `_` is written in another form. Elver reads the name back.
- **`zstd`** is not read by DuckDB and Polars. The default, `snappy`, is.
- **A new column** is only in new files. Some programs need to be told to read files with different columns together.

@when to=lines
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **A value that would read back as something else** fails the load. Nothing is ever cut.
- **Fixed-width:** `text`, `json`, `binary` and `numeric` have no widest value, so such a table needs `columns`.
- **logfmt:** a null leaves the key out.
- **A new column** is only in new files.

@when to=excel
- **No download yet:** [build this connector from source](install.html#build-from-source).
- **A sheet holds 1,048,576 rows,** the header among them, and 16,384 columns. A folder gets a new workbook when a sheet is full. A single file that would pass a limit is refused.
- **A cell holds 32,767 characters.** A longer value fails the load.
- **What a cell cannot hold exactly** is written as text, such as a very large `bigint`.
- **No time zones:** a `timestamptz` is written as its time in UTC.
- **One lane writes a workbook** at a time, so the order of rows is not kept.

@when to=parquet
- **`numeric` without a precision** is written as text, because Parquet decimals have a fixed one.
- **A new column** is only in new files. Some programs need to be told to read files with different columns together.

## Guide

Every way to load from {{from}} to {{to}}. Each file here is complete: copy it, and change the names.

@guide

## Types

What each type becomes on this route. Values are never rounded or cut.

@pair types

## Read next

- [{{from}}](from.html) as a source, in detail

@when other
- [{{to}}](to.html) as a destination, in detail

@when from=files
- [Files in a cloud or on the web](cloud.html)

@when from=delta
- [Files in a cloud](cloud.html)

@when from=sql to=delta
- [Files in a cloud](cloud.html)

@when from=sql to=files
- [Files in a cloud](cloud.html)

- [Bad rows](bad-rows.html): allow, save and correct them
- [Run it on a schedule](schedule.html), or [keep it running](follow.html)
- [Before you go live](before-you-go-live.html)
- [When something fails](troubleshooting.html)
