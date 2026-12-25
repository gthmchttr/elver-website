title: Overview
description: Guides, reference and connectors for Elver, and a first pipeline file to start from.
kind: docs
---
<div class="result">{{choice yaml}}<div class="term"><p class="cmd">elver check {{file}}</p><p class="cmd">elver plan {{file}}</p><p class="cmd">elver run {{file}}</p></div></div>

@when scenario=all
Every run loads both tables in full and replaces the old copy in one step.

@when scenario=changed
Each run loads the rows whose `updated_at` is above the last value, updates those that exist and adds the others.

@when scenario=new
Each run adds the rows whose `id` is above the last one. It suits rows that never change, such as events.

@when scenario=follow
Each run loads every insert, update and delete since the last one, so the copy equals the original.

@when scenario=history
Each run adds one row for every insert, update and delete since the last one.

@when scenario=files
Each run adds the rows of the files that are new since the last one.

@when scenario=update
Each run loads the files that are new since the last one. Rows whose `id` exists are updated, the others are added.

@when scenario=one
Every file that matches the pattern becomes part of one table, `sales`. Every run loads it in full.

@when scenario=keep
Every run reads both tables in full, updates the rows that exist and adds the others. Rows that were deleted in {{from}} stay.

@when scenario=whole
Every run copies all tables in full.

@when scenario=columns
Loads two columns of `customers`, into a table called `customer_names`.

@when scenario=large
The load is split into several commits. After a failure, the next run continues from the last one.

@when scenario=skip
Leaves out up to 10 rows that cannot be read, lists them, and loads all others. More than 10 stop the load.

## Before the first run

@when either=postgres
Put the address of Postgres in an environment variable. The password then stays out of the file.

@when from=databases to=postgres
```sh title="In your shell"
export PG_URL=postgres://user:password@localhost:5432/shop
```

@when from=files to=postgres
```sh title="In your shell"
export PG_URL=postgres://user:password@localhost:5432/shop
```

@when from=postgres to=duckdb,sqlite,csv,json
```sh title="In your shell"
export PG_URL=postgres://user:password@localhost:5432/shop
```

@when from=postgres to=postgres
```sh title="In your shell"
export TARGET_URL=postgres://user:password@localhost:5432/copy
```

@when from=postgres scenario=follow,history
Postgres needs `wal_level = logical`, a user with the `REPLICATION` attribute, and a primary key on each table. [How to prepare it](follow-postgres.html#prepare-postgres).

@when from=files scenario=all,files,update,columns,skip,keep
Put the files in the folder `data`. Each subfolder is a table, with all files in it: `data/orders`, `data/customers`.

@when scenario=one
Put the files in the folder `sales`. They need the same columns.

@when from=duckdb,sqlite
Put the pipeline file next to the database file, or write the full path.

@when to=duckdb,sqlite
{{to}} needs no preparation: the file is created if it does not exist.

@when to=files
The folder `out` is created if it does not exist.

@when scenario=changed
Each table needs a column that grows with every change, here `updated_at`.

## The first run

@when scenario=all,changed,new,history,files,update,keep,skip
Both tables are loaded in full. Each appears in {{to}} in one step, when it is complete.

@when scenario=follow
Both tables are loaded in full and appear in {{to}} at the same moment.

@when scenario=one
Two files become one table, which appears in {{to}} in one step.

@when to=databases scenario=whole
All tables appear in {{to}} at the same moment.

@when to=files scenario=whole
Each table appears when it is complete.

@when scenario=columns
The table appears in {{to}} in one step, when it is complete.

@when scenario=large
The rows appear in {{to}} at the end, when all of them have arrived.

@choice run

## The next run

@when scenario=all,whole,large
Everything is loaded again, so rows that were added, changed or deleted in {{from}} are up to date.

@when scenario=one
One file was added. All of them are loaded again.

@when scenario=changed
One order was added, one changed and ten were deleted. The next run loads the first two, and the last five minutes once more, in case a row arrived late. It does not see deleted rows.

@when scenario=new
One order was added. The next run loads just that one.

@when from=duckdb scenario=new
{{from}} does not say that `id` is unique, so the row with the highest `id` waits for a later run, and none is loaded twice.

@when scenario=follow,history
One order was added, one changed and ten were deleted. The next run loads those 12 changes.

@when scenario=files,update
One file with two rows was added. The next run loads just that one.

@when scenario=keep
Everything is read again. Changed and added rows arrive, and deleted ones stay in {{to}}.

@when scenario=columns
Everything is loaded again. Other columns are not even read.

@when scenario=skip
Everything is loaded again, and the bad row is listed again until it is corrected.

@choice again

## Good to know

@when scenario=changed,new
- Deleted rows are not noticed. [What a cursor cannot see](load-only-new.html#what-a-cursor-cannot-see).

@when from=postgres scenario=follow,history
- Set `max_slot_wal_keep_size` in Postgres. It keeps its log until Elver has read it, so a pipeline that stops running can fill the disk.

@when from=files scenario=files,update
- A file that changes after it was loaded is an error. Put new rows in new files.

@when from=files
- Set the types of money columns to `decimal`. Otherwise amounts are read as floats.

@when to=sqlite
- SQLite allows one writer, so loads use one lane. Decimals are stored as text, because SQLite keeps only about 15 digits of a number.

@when to=duckdb
- Close other programs that have the DuckDB file open before you load into it.

@when to=postgres scenario=changed,follow,update,keep
- Tables created by Elver have no index. One on the key makes merging into a large table faster.

@when to=files
- Keep the folder `.elver` next to the files. It says what is already there.

@when from=postgres to=files,postgres,duckdb scenario=whole
- `streams: all` keeps the schema in the name, such as `public.orders`. List the tables to give them other names.

@when from=duckdb to=files,postgres,duckdb scenario=whole
- `streams: all` keeps the schema in the name, such as `main.orders`. List the tables to give them other names.

@when from=duckdb to=sqlite scenario=whole
- SQLite has no schemas, so `main.orders` becomes `orders`.

@when scenario=large
- The parts are read at different moments. Leave `profile` out if the whole table must be from one moment.

- `elver plan {{file}}` shows every choice with its reason before anything moves.

## Read next

@when scenario=all,columns
- [Your first pipeline](first-pipeline.html), step by step

@when scenario=changed,new
- [Load only what is new](load-only-new.html)

@when from=postgres scenario=follow,history
- [Follow changes in Postgres](follow-postgres.html)

@when from=files
- [Load a folder of files](load-files.html)

@when from=databases scenario=whole,keep
- [Copy a whole database](copy-a-database.html)

@when either=csv
- [CSV](csv.html): every setting with an example

@when either=duckdb
- [DuckDB](duckdb.html): every setting with an example

@when either=json
- [JSON](json.html): every setting with an example

@when either=postgres
- [Postgres](postgres.html): every setting with an example

@when either=sqlite
- [SQLite](sqlite.html): every setting with an example

- [Run it on a schedule](schedule.html), and what to check [before you go live](before-you-go-live.html)

## More

Other scenarios for {{from}} to {{to}}:

<ul class="others" id="others"></ul>

{{shelf}}
