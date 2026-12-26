# all
title: Everything each time
Every run loads both tables in full and replaces the old copy in one step. It is the simplest way, and it is always complete.

- **Good for** tables that load in a few minutes.
- **Later runs** bring over every row that was added, changed or deleted.

# changed
title: New and changed rows
Each run loads the rows whose `updated_at` is above the last value. Rows that exist are updated, the others are added.

- **It needs** a column that grows with every change, here `updated_at`.

@when from=duckdb
- **`key: id`** says which rows are the same. {{from}} tables often have no primary key to tell.

- **Deleted rows stay** in {{to}}. Load everything now and then to remove them.
- **Late rows:** the last five minutes are read again on each run, so a row that arrives a little late is not missed.

@when to=postgres
- **For large tables,** create an index on the key: `CREATE UNIQUE INDEX ON orders (id);`

# new
title: New rows only
Each run adds the rows whose `id` is above the last one, and leaves the others alone.

- **Good for** rows that never change, such as events and logs.
- **It does not see** rows that were changed or deleted, or that arrive late with a lower `id`.

@when from=duckdb
- **The newest row waits** for the next run, because {{from}} does not say that `id` is unique. No row is loaded twice.

@when from=postgres,sqlite
- **Use a unique column.** If several rows can share the newest value, they wait for the next run, so that none is missed.

# follow
title: Every change, with deletes
The first run copies the tables. Each later one loads every insert, update and delete since then, so the copy equals the original.

- **It needs** a few settings in Postgres first: [prepare Postgres](postgres.html#follow-changes).
- **`together: true`** lets all tables share one place in the log, and commits their changes at once.
- **Set `max_slot_wal_keep_size` in Postgres.** It keeps its log until Elver has read it, so a pipeline that stops running can fill the disk.

@when to=postgres
- **For large tables,** create an index on the key: `CREATE UNIQUE INDEX ON orders (id);`

# history
title: The history of every change
Each run adds one row for every insert, update and delete since the last one.

- **Two extra columns** describe the change: `_elver_deleted` is true if the row was deleted, and `_elver_seq` puts the changes in order.
- **It needs** a few settings in Postgres first: [prepare Postgres](postgres.html#follow-changes).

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

- **The files may differ in their columns.** They are matched by name.
- **To load only new files,** add `settings: { read: resume, write: append }`.

# keep
title: Everything, keeping deleted rows
Every run reads both tables in full, updates the rows that exist and adds the others.

- **Rows that were deleted** in {{from}} stay in {{to}}.
- **Columns you added** to the tables in {{to}} keep their values.

# whole
title: The whole database

@when from=postgres to=sqlite
SQLite has no schemas, so each table outside `public` needs a name of its own. List the tables:

@when from=duckdb,sqlite
`streams: all` takes every table.

@when from=postgres to=files,duckdb,postgres
`streams: all` takes every table of every schema. `streams: ["public.*"]` takes one schema.

@when to=databases
- **`together: true`** copies all tables as of the same moment, and commits them at once.

@when to=files
- **Each table** appears when it is complete.

@when from=postgres to=files,duckdb,postgres
- **Names keep their schema,** so `public.orders` stays `public.orders`. List a table by itself to rename it with `as`.

@when from=duckdb to=postgres
- **Tables arrive in a schema called `main`,** the default of DuckDB. List them instead, and they arrive in `public`.

@when from=duckdb to=files,duckdb
- **Names keep their schema,** such as `main.orders`. List a table by itself to rename it with `as`.

# move
title: Move for good
Copy the tables once, add what Elver does not copy, compare, and point your program at {{to}}.

1. Stop the programs that write to {{from}}.
2. Load the tables. List them by name.

@when to=postgres
3. Add the keys, foreign keys and indexes.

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

# large
title: One very large table
The load is split into several commits. After a failure, the next run continues from the last one.

- **The rows appear** in {{to}} at the end, when all of them have arrived.
- **The parts are read at different moments.** Leave `profile` out if the whole table has to be from one moment.

@when from=duckdb
- **`key: id`** gives the load an order to continue in.

# skip
title: Everything but bad rows
Leaves out up to 10 rows of each table that cannot be read, lists them, and loads all others. More than 10 stop the load.

- **`types`** says what a column has to be. A value that does not fit makes its row a bad one.
- **The bad rows are listed** on every run until they are corrected.

# save
title: Everything, with bad rows apart
Loads all good rows of `orders` into `orders`, and saves the bad ones in `orders_errors`. Up to 1,000 bad rows of each table are allowed, unless `max_rejected` says otherwise.

@when from=text
- **Bad here:** an order whose `total` is not a number.

@when from=parquet
- **Bad here:** an order without the `id` that `key` asks for.

@when from=sqlite
- **Bad here:** an order whose `total` is text, which SQLite allows in any column.

@when from=postgres,duckdb
- **Bad here:** an order whose `updated_at` is `infinity`, which other systems cannot hold.

@when from=text
- **Each bad row is kept** exactly as it stands in the file, with the file, the line and the reason.

@when from=parquet
- **Each bad row is kept** as a JSON object, with the file, the row and the reason.

@when from=databases
- **Each bad row is kept** as a JSON object, with the table and the reason.

@when to=databases
- **Both tables change** in the same commit.

@when to=files
- **`orders_errors`** is written just before `orders`.

- **To get them back,** run `elver errors orders.yaml orders`. [More about bad rows](bad-rows.html).
