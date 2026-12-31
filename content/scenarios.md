# all
title: Everything each time
@when from=tables to=tables
Every run loads both tables in full and replaces the old copy in one step. It is the simplest way, and it is always complete.

@when from=kafka to=tables
Every run loads all messages that both topics have, and replaces the old copy in one step.

@when to=kafka
Every run reads both tables in full and adds them to the topics.

@when to=tables
- **Good for** tables that load in a few minutes.

@when from=tables to=tables
- **Later runs** bring over every row that was added, changed or deleted.

@when to=kafka
- **Each run sends every row again,** because a topic is a log. Use it to send a table once.

# changed
title: New and changed rows
Each run loads the rows whose `updated_at` is above the last value. Rows that exist are updated, the others are added.

- **It needs** a column that grows with every change, here `updated_at`.

@when from=clickhouse,duckdb
- **`key: id`** says which rows are the same. {{from}} tables often have no primary key to tell.

@when from=delta
- **`key: id`** under `delta` says which rows are the same. A Delta table has no primary key.

@when from=iceberg
- **`key: id`** under `iceberg` says which rows are the same. These tables have no identifier fields.

- **Deleted rows stay** in {{to}}. Load everything now and then to remove them.
- **Late rows:** the last five minutes are read again on each run, so a row that arrives a little late is not missed.

@when to=kafka
- **The topics are compacted.** A row that changed is a new message with the same key, and Kafka keeps the last one for each key in the end.

@when to=postgres
- **For large tables,** create an index on the key: `CREATE UNIQUE INDEX ON orders (id);`

@when to=mysql,sqlserver
- **A table that Elver creates here** gets `id` as its primary key.

# new
title: New rows only
Each run adds the rows whose `id` is above the last one, and leaves the others alone.

- **Good for** rows that never change, such as events and logs.
- **It does not see** rows that were changed or deleted, or that arrive late with a lower `id`.

@when from=clickhouse,delta,duckdb,iceberg
- **The newest row waits** for the next run, because {{from}} does not say that `id` is unique. No row is loaded twice.

@when from=mysql,postgres,sqlite,sqlserver
- **Use a unique column.** If several rows can share the newest value, they wait for the next run, so that none is missed.

# added
title: Rows added since the last run
@when from=delta
Each run adds the rows that were written to the tables since the version that the last run read.

@when from=iceberg
Each run adds the rows that were added to the tables since the snapshot that the last run read.

@when from=kafka
Each run adds the messages that came since the last one. The destination keeps the offsets.

- **It needs** no column that grows.

@when from=kafka
- **Run it as often as you need new rows,** or [keep it running](follow.html). A run ends at the last message that was there when it began.
- **If messages expired** before they were loaded, Elver stops and asks for a full load.

@when from=iceberg
- **If rows were changed or deleted,** it stops with `read in full again`.
- **If snapshots expired** before they were loaded, it stops too.

@when from=delta
- **If rows were updated or deleted,** it stops with `read in full again`.

@when from=delta to=databases
- **With a Change Data Feed and `key`,** [every change](#follow) can be loaded.

# follow
title: Every change, with deletes
The first run copies the tables. Each later one loads every insert, update and delete since then, so the copy equals the original.

@when from=kafka
- **The topics are tables:** `changes: true` says that the key of a message is the key of a row, and that a message without a value deletes it.
- **A run ends** at the last message that was there when it began. Run it as often as needed, or [keep it running](follow.html).

@when to=kafka
- **The topics in Kafka are compacted.** A deleted row is a message without a value.

@when from=mysql,postgres
- **This is CDC:** the changes are read from the log of {{from}}, not found by searching the tables.

@when from=sqlserver
- **This is CDC,** through Change Tracking: {{from}} says which rows changed, and the tables are not searched for them.

@when from=delta
- **This is CDC,** through the Change Data Feed of each table.
- **It needs** `delta.enableChangeDataFeed` on each table, and `key` under `delta`.
- **If `VACUUM` or the cleaning of the log removes** versions that were not loaded, Elver stops with `read in full again`.

@when from=postgres
- **It needs** a few settings in Postgres first: [prepare Postgres](postgres.html#cdc).

@when from=mysql
- **It needs** the binary log with whole rows, a user with the right to read it, and a key on each table: [prepare MySQL](mysql.html#cdc).

@when from=sqlserver
- **It needs** snapshot isolation, change tracking on the database and on each table, and a primary key on each table: [prepare SQL Server](sqlserver.html#cdc).

@when from=mysql,postgres to=mysql,postgres,sqlite,sqlserver,duckdb
- **`together: true`** lets all tables share one place in the log, and commits their changes at once.

@when from=delta to=mysql,postgres,sqlite,sqlserver,duckdb
- **`together: true`** commits the changes of all tables at once.

@when from=sqlserver to=mysql,postgres,sqlite,sqlserver,duckdb
- **`together: true`** is for tables that belong together: each commit then holds whole transactions.

@when from=postgres
- **Set `max_slot_wal_keep_size` in Postgres.** It keeps its log until Elver has read it, so a pipeline that stops running can fill the disk.

@when from=mysql
- **Keep the binary log long enough.** MySQL deletes it after `binlog_expire_logs_seconds`, whether Elver has read it or not. If more time than that passes between two runs, the tables must be copied again.
- **Some changes need a new copy,** such as `TRUNCATE`. Elver stops and says why. [Which changes](mysql.html#when-a-table-is-copied-again)

@when from=sqlserver
- **Keep changes long enough.** SQL Server forgets them after `CHANGE_RETENTION`, whether Elver has read them or not. If more time than that passes between two runs, the tables must be copied again.
- **Some changes need a new copy,** such as `TRUNCATE TABLE`. Elver stops and says why. [Which changes](sqlserver.html#when-a-table-is-copied-again)

@when to=postgres
- **For large tables,** create an index on the key: `CREATE UNIQUE INDEX ON orders (id);`

# history
title: The history of every change
@when from=mysql,postgres,delta
Each run adds one row for every insert, update and delete since the last one.

@when from=kafka
Each run adds one row for every message since the last one, deletions included. `changes: true` says that the key of a message is the key of a row.

@when from=sqlserver
Each run adds one row for every row that was inserted, updated or deleted since the last one.

- **Two extra columns** describe the change: `_elver_deleted` is true if the row was deleted, and `_elver_seq` puts the changes in order.

@when from=mysql,postgres
- **This is CDC:** the changes are read from the log of {{from}}.

@when from=delta
- **This is CDC,** through the Change Data Feed of each table.
- **It needs** `delta.enableChangeDataFeed` on each table, and `key` under `delta`.

@when from=sqlserver
- **This is CDC,** through Change Tracking.
- **Not every value is kept.** {{from}} remembers which rows changed. Several changes of one row between two runs arrive as one, with the row as it is then.

@when from=postgres
- **It needs** a few settings in Postgres first: [prepare Postgres](postgres.html#cdc).

@when from=mysql
- **It needs** the binary log with whole rows, a user with the right to read it, and a key on each table: [prepare MySQL](mysql.html#cdc).

@when from=sqlserver
- **It needs** snapshot isolation, change tracking on the database and on each table, and a primary key on each table: [prepare SQL Server](sqlserver.html#cdc).

# files
title: Only new files
Each run adds the rows of the files that are new since the last one.

- **Put new rows in new files.** A file that changes after it was loaded is an error, because its rows would be loaded twice.
- **Write a file under another name first,** and rename it when it is complete.
- **Loaded files can be deleted.**

# update
title: New files, updating by key
Each run loads the files that are new since the last one. Rows whose `id` exists are updated, the others are added.

- **`key: id`** says which rows are the same.
- **Put corrections in new files.** A file that changes after it was loaded is an error.

# one
title: Many files into one table
Every file that matches the pattern becomes part of one table, `sales`. Every run loads all of them.

@when to=kafka
- **Each run sends all rows again** to the topic `sales`.

- **The files may differ in their columns.** They are matched by name.
- **To load only new files,** add `settings: { read: resume, write: append }`.

# keep
title: Everything, keeping deleted rows
Every run reads both tables in full, updates the rows that exist and adds the others.

- **Rows that were deleted** in {{from}} stay in {{to}}.

@when to=tables
- **Columns you added** to the tables in {{to}} keep their values.

@when from=kafka
- **With `changes: true`,** a full read gives the rows as they are now. It reads each topic twice, and needs memory for the keys.

@when to=kafka
- **The topics are compacted,** and each run writes the last row of every key.

# whole
title: The whole database

@when from=sqlite
`streams: all` takes every table.

@when from=kafka
`streams: all` takes every topic, except those of Elver and of Kafka itself. With `prefix`, it takes those that begin with it. The values of all of them have to be what `value` says.

@when from=mysql
`streams: all` takes every table of the database in the address. Without a database there, it takes those of all databases of the server, except its own.

@when from=clickhouse
`streams: all` takes every table of the database in the address. Without a database there, it takes those of all databases of the server, except its own.

@when from=delta
`streams: all` takes every table in the folder.

@when from=iceberg
`streams: all` takes every table of the namespace in `namespace`. Without `namespace`, it takes those of all namespaces of the catalog.

@when from=duckdb
`streams: all` takes every table of every schema. `streams: ["main.*"]` takes one schema.

@when from=sqlserver
`streams: all` takes every table of every schema of the database. `streams: ["dbo.*"]` takes one schema.

@when from=postgres
`streams: all` takes every table of every schema. `streams: ["public.*"]` takes one schema.

@when from=tables to=mysql,postgres,sqlite,sqlserver,duckdb
- **`together: true`** copies all tables as of the same moment, and commits them at once.

@when to=kafka
- **Each topic** is committed on its own.

@when from=postgres,duckdb,sqlserver to=kafka
- **Topics have no schemas.** A table of the default schema arrives under its own name, and `billing.invoices` in the topic `billing_invoices`.

@when to=files
- **Each table** appears when it is complete.

@when to=clickhouse
- **Each table** commits on its own, because ClickHouse has no transactions.

@when to=delta
- **Each table** commits on its own, because every Delta table has a log of its own.

@when to=iceberg
- **Each table** commits on its own.

@when from=postgres to=iceberg
- **A schema becomes a namespace:** `public.orders` arrives in the namespace `public`, not in `warehouse`. To choose, list the table with `as`.

@when from=duckdb to=iceberg
- **A schema becomes a namespace:** `main.orders` arrives in the namespace `main`, not in `warehouse`. To choose, list the table with `as`.

@when from=sqlserver to=iceberg
- **A schema becomes a namespace:** `dbo.orders` arrives in the namespace `dbo`, not in `warehouse`. To choose, list the table with `as`.

@when from=postgres to=delta
- **Folder names keep their schema,** as in `warehouse/public.orders`. To choose a name, list the table with `as`.

@when from=duckdb to=delta
- **Folder names keep their schema,** as in `warehouse/main.orders`. To choose a name, list the table with `as`.

@when from=sqlserver to=delta
- **Folder names keep their schema,** as in `warehouse/dbo.orders`. To choose a name, list the table with `as`.

@when from=postgres to=postgres
- **Schemas stay:** `public.orders` arrives as `public.orders`, and `billing.invoices` as `billing.invoices`.

@when from=postgres to=duckdb
- **The schema `public` becomes `main`,** the default of DuckDB. Others stay: `billing.invoices` arrives as `billing.invoices`.

@when from=postgres to=mysql
- **Tables of the schema `public`** arrive in the database of the address. Another schema becomes a database: `billing.invoices` arrives in the database `billing`.

@when from=postgres to=sqlserver
- **The schema `public` becomes `dbo`,** the default of SQL Server. Others stay: `billing.invoices` arrives as `billing.invoices`.

@when from=duckdb to=sqlserver
- **The schema `main` becomes `dbo`,** the default of SQL Server. Others stay as they are.

@when from=sqlserver to=postgres
- **The schema `dbo` becomes `public`,** the default of Postgres. Others stay: `billing.invoices` arrives as `billing.invoices`.

@when from=sqlserver to=duckdb
- **The schema `dbo` becomes `main`,** the default of DuckDB. Others stay: `billing.invoices` arrives as `billing.invoices`.

@when from=sqlserver to=mysql
- **Tables of the schema `dbo`** arrive in the database of the address. Another schema becomes a database: `billing.invoices` arrives in the database `billing`.

@when from=sqlserver to=sqlserver
- **Schemas stay:** `dbo.orders` arrives as `dbo.orders`, and `billing.invoices` as `billing.invoices`.

@when from=sqlserver to=sqlite
- **SQLite has no schemas.** `dbo.orders` arrives as `orders`, and `billing.invoices` as `billing_invoices`.

@when from=sqlserver to=files
- **Names keep their schema,** as in `out/dbo.orders`. To choose the folders, write `{schema}` and `{table}` in `path`.

@when from=duckdb to=postgres
- **The schema `main` becomes `public`,** the default of Postgres. Others stay as they are.

@when from=duckdb to=duckdb
- **Schemas stay:** `main.orders` arrives as `main.orders`.

@when from=duckdb to=mysql
- **Tables of the schema `main`** arrive in the database of the address. Another schema becomes a database.

@when from=postgres to=sqlite
- **SQLite has no schemas.** `public.orders` arrives as `orders`, and `billing.invoices` as `billing_invoices`.

@when from=duckdb to=sqlite
- **SQLite has no schemas.** `main.orders` arrives as `orders`, and a table of another schema gets its name in front: `billing_invoices`.

@when from=postgres to=files
- **Names keep their schema,** as in `out/public.orders`. To choose the folders, write `{schema}` and `{table}` in `path`.

@when from=duckdb to=files
- **Names keep their schema,** as in `out/main.orders`. To choose the folders, write `{schema}` and `{table}` in `path`.

@when from=postgres,sqlserver to=clickhouse
- **A schema becomes a database:** `billing.invoices` arrives in the database `billing`. The default schema goes to the database of the address.

@when from=clickhouse to=sqlite
- **SQLite has no schemas,** so tables arrive by their names alone.

- **To rename a table,** list it by itself with `as`.

# move
title: Move for good
Copy the tables once, add what Elver does not copy, compare, and point your program at {{to}}.

1. Stop the programs that write to {{from}}.
2. Load the tables. List them by name.

@when to=postgres
3. Add the keys, foreign keys and indexes.

@when to=mysql,sqlserver
3. Add the foreign keys and indexes. `write: merge` has already created the primary keys.

@when to=duckdb
3. Add the keys. {{to}} cannot add a foreign key to a table that exists.

@when to=sqlite
3. Add the indexes. `write: merge` has already created the primary keys.

4. Run the same query on both sides and compare the results.
5. Connect your program to {{to}}.

# columns
title: A few columns only
Loads two columns of `customers` into a table with another name.

- **The other columns** are not loaded, so this also keeps private data out of {{to}}.

# rows
title: Some rows only
Loads the orders for which a condition is true, and all customers. {{from}} applies the condition itself.

- **The condition** is written in the SQL of {{from}}. A row for which it gives no answer is left out, as in any SQL.
- **For all tables at once,** write `where` at the top, next to the address or file.
- **`elver plan` shows the condition** and has {{from}} check it, before anything moves.

@when to=clickhouse,delta,iceberg,duckdb,mysql,postgres,sqlite,sqlserver
- **With `write: merge` or `append`,** a row that no longer matches stays in {{to}}. Only `replace` removes it.

@when to=kafka
- **A row that no longer matches** stays in the topic.

@when from=mysql,postgres,sqlserver
- **Not with `read: resume`.** Use a cursor, or read everything.

- **Keep secrets out of it.** It is shown in the plan and saved in the destination.

# large
title: One very large table
The load is split into several commits. After a failure, the next run continues from the last one.

- **The rows appear** in {{to}} at the end, when all of them have arrived.
- **The parts are read at different moments.** Leave `profile` out if the whole table has to be from one moment.

@when from=clickhouse,delta,duckdb,iceberg
- **`key: id`** gives the load an order to continue in.

# values
title: Folders named after values
Every folder below `visits` is named after a country, such as `country=IN`. All files are one table, with a column `country`.

- **The type of the column** is worked out from the names of the folders.
- **Folders inside each other** give a column each: `country=IN/year=2026`.
- **With a cursor on such a column,** such as `read: { cursor: day }` and folders like `day=2026-01-31`, only newer folders are loaded.
- **To ignore the names,** set `partitions: false`.

# folders
title: A folder for each month
Writes the rows of each month into a folder of its own, such as `updated_at_month=2026-01`.

- **For another period,** use `year`, `day` or `hour` in place of `month`.
- **For each value of a column,** name it: `partition_by: country` gives folders such as `country=IN`. The column is then in the name of the folder and not in the files.
- **Several levels:** `partition_by: [country, month(updated_at)]`
- **Choose columns with few values.** Each folder gets at least one file for each load.

# split
title: Files of a limited size
Begins a new file after 2,000 rows. All files of a load appear in one step.

- **By size:** `max_file_size: 256MB`. The files come out close to that size.
- **With both,** whichever is reached first begins a new file.

# cloud
title: Files in RustFS, MinIO or S3 (beta)

@when from=stored to=stored
Reads from one folder of a bucket, and writes to another. Nothing else in the file changes.

@when from=stored to=sql
Reads the files of a bucket instead of a folder on this machine. Nothing else in the file changes.

@when from=sql to=stored
Writes to a bucket instead of a folder on this machine. Nothing else in the file changes.

- **Beta** means that Amazon S3 is tested with servers that act like it, and not in the cloud itself. [What is tested](cloud.html).
- **Logins** are found where the AWS tools keep them, such as `AWS_ACCESS_KEY_ID`.
- **The runs shown here** went to a RustFS server on a test machine.
- **RustFS and MinIO** use `s3://` too, and an `endpoint`. They are not beta.
- **Other clouds, as beta:** Google Cloud Storage has addresses with `gs://`, Azure with `az://`, and Cloudflare R2 with `s3://` and an `endpoint`.

@when from=files
- **From the web, as beta:** one file at an `https://` address can be read too.

@when to=files
- **Other programs see the new files one after another,** usually within seconds, if there are several.

- [All stores, logins and limits](cloud.html)

# skip
title: Everything but bad rows
Leaves out up to 10 rows of each table that cannot be read, lists them, and loads all others. More than 10 stop the load.

- **`types`** says what a column has to be. A value that does not fit makes its row a bad one.
- **The bad rows are listed** on every run until they are corrected.

# save
title: Everything, with bad rows apart
Loads all good rows of `orders` into `orders`, and saves the bad ones in `orders_errors`. Up to 1,000 bad rows of each table are allowed, unless `max_rejected` says otherwise.

@when from=guessed,kafka
- **Bad here:** an order whose `total` is not a number.

@when from=delta,iceberg,typed
- **Bad here:** an order without the `id` that `key` asks for.

@when from=sqlite
- **Bad here:** an order whose `total` is text, which SQLite allows in any column.

@when from=mysql
- **Bad here:** an order whose `updated_at` is `0000-00-00`, which is no date.

@when from=sqlserver
- **Bad here:** an order whose `note` holds half of a character, which `nvarchar` allows and which is not text.

@when from=postgres,duckdb
- **Bad here:** an order whose `updated_at` is `infinity`, which other systems cannot hold.

@when from=csv,json
- **Each bad row is kept** exactly as it stands in the file, with the file, the line and the reason.

@when from=typed
- **Each bad row is kept** as a JSON object, with the file, the row and the reason.

@when from=lines
- **Each bad row is kept** in a logfmt file, with the file, the line and the reason.

@when from=excel
- **Each bad row is kept** as a JSON object of its cells, with the file, the row and the reason.

@when from=clickhouse,delta,duckdb,iceberg,mysql,postgres,sqlite,sqlserver
- **Each bad row is kept** as a JSON object, with the table and the reason.

@when from=kafka
- **Each bad message is kept** as it was, with the topic, partition, offset and reason.

@when to=mysql,postgres,sqlite,sqlserver,duckdb
- **Both tables change** in the same commit.

@when to=clickhouse,delta,iceberg
- **`orders_errors`** is a table of its own, with its own commit.

@when to=sqlserver
- **To show the saved rows,** Elver reads them from SQL Server, so that database also needs [snapshot isolation](sqlserver.html#before-the-first-load).

@when to=files
- **`orders_errors`** is written just before `orders`.

@when to=kafka
- **`orders_errors`** is a topic of its own, with its own transaction.
- **Each run that finds the bad row adds it to the topic again,** with the same `id`.

- **To get them back,** run `elver errors orders.yaml orders`. [More about bad rows](bad-rows.html).
