title: How loading works
description: Staging, atomic commits, parallel lanes, crashes, and large loads.
kind: docs
lead: What happens between `elver run` and the moment your rows appear.
about: commits, crashes, lanes
---
## One commit

Rows first go to a staging area in the destination, where nobody can see them. When all of them have arrived, one atomic commit does three things together:

- makes the new rows visible,
- saves where the load ended,
- stores a receipt that says the commit happened.

Either all three happen or none do. The destination refuses to commit if the number of staged rows differs from the number sent.

A source never pretends to be finished. Every part ends with its row count, so a source that crashes is not mistaken for one that ran out of rows.

## Many lanes

A table is split into parts that do not overlap, and several parts move at the same time. Each has its own lane: a reader, a direct connection between the two programs, and a writer. There is one lane for each processor core, unless `parallelism` says otherwise.

| System | How reading is split | How writing is shared |
|---|---|---|
| Postgres | Ranges of disk blocks | Each lane has its own connection |
| ClickHouse | Parts of a table, and ranges of rows in a part | Each lane has its own connection |
| MySQL | Ranges of the primary key | Each lane has its own connection |
| SQL Server | Ranges of the first column of an index | Each lane has its own connection |
| Delta Lake | Files and row groups. One lane for a Change Data Feed | Lanes write files, and one commit adds them |
| Iceberg | Files and row groups | Lanes write files, and one commit adds them |
| Kafka | Partitions | Lanes send messages in one transaction for each topic |
| DuckDB | Ranges of row numbers | Lanes fill one staging table together |
| SQLite | Ranges of row numbers | One lane, because SQLite allows one writer |
| CSV, JSON | Parts of a large plain file, or several files | Lanes fill one file together |
| Parquet | Row groups | Lanes fill one file together |
| Arrow | Batches | Lanes fill one file together |
| Avro | Blocks | Lanes fill one file together |
| Fixed-width and logfmt | Parts of a plain file, and several files | Lanes fill it together |
| Excel | Several workbooks | Lanes write a workbook one after another |

All lanes read the same moment, so changes made during a load cause no missing or repeated rows. The order of rows is not kept. Set `parallelism: 1` if it matters.

## After a crash

Run the pipeline again. The next run finds out what happened and carries on.

| The crash came | What the destination holds | What the next run does |
|---|---|---|
| Before the commit | The old data, unchanged | Clears the staging area and loads again |
| During the commit | All of it or none of it | Looks for the receipt, then continues or loads again |
| After the commit | The new data | Starts from the saved position |

MySQL ends a transaction whenever a table is made or changed. New tables and replaced ones are therefore filled under another name, and one `RENAME TABLE` puts all of them in place. That is the commit.

In a database, the receipts live in a small table called `_etl_commits`. Next to files, they live in the folder `.elver`. Keep them: they are how Elver knows what is already there.

A Delta table keeps its receipts in its own log, and an Iceberg table in its properties, in the same commit as the rows.

In Kafka, each commit is a transaction, with its receipt in the topic `_elver_<topic>`. Consumers need `isolation.level=read_committed`. [What is guaranteed](kafka.html#what-is-guaranteed)

SQL Server can change its tables within a transaction, so tables, rows and receipts are committed in one, from staging tables that are filled first.

A rerun neither duplicates nor loses rows in the range being loaded.

## Changes in a log

With `read: resume` on Postgres, Elver tells the source after each commit which part of its log it may let go. MySQL, MariaDB and SQL Server keep no place for a reader, and delete their log after a set time. If the source has already dropped changes that were never loaded, the run stops and says so. It never skips over them.

## Large loads

With `profile: small`, each stream is one commit, and a failure starts it again. With `profile: large`, a stream is split into several atomic commits, and a failure continues after the last one. Replace still shows the new contents only at the end.

`large` needs a key or cursor that the source can look up quickly. If a full read is continued after a failure, its rows come from two moments in time.

The default, `auto`, picks for you by size.

## Several tables at one moment

Tables that belong together, such as orders and their lines, can be loaded as one. With `together: true`, Elver reads all streams from the same moment and commits them in one step.

```yaml part
settings: { together: true }
```

## Rows that do not fit

A row that cannot be read stops the run, and the commit it belongs to does not happen.

@output files-bad

If a few bad rows are fine, allow a number of them with `max_rejected`. Elver then loads the rest and says what it left out.

@output files-rejected

With `errors: true`, it also saves them, so that you can [correct and load them](bad-rows.html).

Values are never rounded or cut without your permission. A Postgres `numeric` without a fixed precision arrives as exact text, for example.

## When a table changes shape

Elver makes the changes that lose nothing: it adds a column, widens a type or allows empty values. It refuses the rest and says why. A column that disappears from the source stays in the destination, empty for new rows. Columns you add to the destination yourself keep their values when rows are merged.
