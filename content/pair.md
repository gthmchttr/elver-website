## Example

@when from=databases
This loads two tables from {{from}} into {{to}}. Save it as `{{file}}`.

@when from=files
This loads two tables from {{from}} into {{to}}. Each subfolder of `data` is one table. Save it as `{{file}}`.

@pair yaml

@when from=postgres to=postgres
The addresses, with their passwords, come from the environment:

@when from=postgres to=postgres
```sh title="In your shell"
export PG_URL=postgres://user:password@localhost:5432/shop
export TARGET_URL=postgres://user:password@localhost:5432/copy
```

@when from=postgres to=files,duckdb,sqlite
The address, with its password, comes from the environment:

@when from=postgres to=files,duckdb,sqlite
```sh title="In your shell"
export PG_URL=postgres://user:password@localhost:5432/shop
```

@when from=files,duckdb,sqlite to=postgres
The address, with its password, comes from the environment:

@when from=files,duckdb,sqlite to=postgres
```sh title="In your shell"
export PG_URL=postgres://user:password@localhost:5432/shop
```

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
- **Deletes** are only noticed by `read: resume`, which reads the change log. A cursor cannot see them.
- **Views** are read by one lane. Tables are read in several parts at once.
- **Tables cannot be emptied, dropped or altered** while they are read. Reading and writing them is fine.
- **Infinite dates**, `NaN` in a `numeric` with a precision, and the time `24:00:00` cannot be loaded. Such a row counts as a bad row.
- **Connection poolers** such as PgBouncer must be in session mode.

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

@when from=duckdb to=duckdb
- **One file cannot be both** source and destination.

@when from=csv
- **Files must be UTF-8.**
- **A compressed file is read by one lane.** Several smaller ones are faster than a large one.
- **Money needs a type.** Without `decimal`, amounts are read as floats.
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
- **Values that are only in folder names,** such as `year=2026/`, are not loaded.
- **Times finer than a microsecond** make a bad row, unless you set `nanoseconds`.
- **`NaN` and infinity** inside a list, struct or map make a bad row.
- **A file that changes after it was loaded** is an error with `read: resume`. Put new rows in new files.
- **No keys:** name them with `key` if you want to merge.

### Writing to {{to}}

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
- **No schemas:** a table from another schema needs a new name with `as`.
- **`NaN`, and dates outside the years 0 to 9999,** are refused.
- **New tables have a primary key only with `write: merge`.**

@when to=files
- **No `merge`:** files have no keys, so a row cannot be found and changed.
- **Tables are not committed together.** Each appears when it is complete.
- **`append` needs a folder.** It adds a file for each load.
- **Keep the folder `.elver`** next to the files. It says what is already there.

@when to=text
- **Files do not hold types.** Set them again when you read the files.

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

@when from=postgres to=files,duckdb,sqlite
- [{{to}}](to.html) as a destination, in detail

@when from=files,duckdb,sqlite
- [{{to}}](to.html) as a destination, in detail

- [Bad rows](bad-rows.html): allow, save and correct them
- [Run it on a schedule](schedule.html)
- [Before you go live](before-you-go-live.html)
- [When something fails](troubleshooting.html)
