title: Read and write modes
description: What each Elver connector can read and write, and what every mode does.
kind: docs
lead: Every load answers two questions: what to read, and how to write it. Choose both for each stream.
about: what each connector supports
---
## This load

@choice yaml

@when scenario=all,whole,columns,large,skip,one
It reads everything (`full`) and swaps the old contents for the new (`replace`).

@when scenario=changed
It reads the rows above the last value (`cursor`), and updates or adds them (`merge`).

@when scenario=new
It reads the rows above the last value (`cursor`), and adds them (`append`).

@when scenario=follow
It continues in the log of Postgres (`resume`), and updates, adds and deletes rows (`merge`).

@when scenario=history
It continues in the log of Postgres (`resume`), and adds a row for each change (`append`).

@when scenario=files
It continues with the files that are new (`resume`), and adds their rows (`append`).

@when scenario=update
It continues with the files that are new (`resume`), and updates or adds their rows (`merge`).

@when scenario=keep
It reads everything (`full`), and updates or adds rows (`merge`).

## What each connector supports

| | [CSV](csv.html) | [DuckDB](duckdb.html) | [JSON](json.html) | [Postgres](postgres.html) | [SQLite](sqlite.html) |
|---|---|---|---|---|---|
| `read: full` | yes | yes | yes | yes | yes |
| `read: cursor` | yes | yes | yes | yes | yes |
| `read: resume` | new files | no | new files | every change | no |
| `write: append` | in a folder | yes | in a folder | yes | yes |
| `write: replace` | yes | yes | yes | yes | yes |
| `write: merge` | no | yes | no | yes | yes |
| `together` as a source | yes | yes | yes | yes | yes |
| `together` as a destination | no | yes | no | yes | yes |

`elver connectors` shows this for the versions you have installed, and `elver connectors sqlite` says why something is not possible.

## read: full {when: scenario=all,keep,whole,columns,large,skip,one}

Reads the whole table on every run. It is the simplest choice and always complete.

```yaml part
read: full
```

## read: cursor {when: scenario=changed,new}

Reads the rows whose cursor is above the highest value so far. It needs a column that grows with every change. Deleted rows are not noticed. See [load only what is new](load-only-new.html).

```yaml part
read: { cursor: updated_at }
```

## read: resume {when: from=postgres,csv,json scenario=follow,history,files,update}

Continues from where the source itself says the last run ended. SQLite and DuckDB keep no such record.

@when from=postgres
In Postgres, that is a place in its change log, which covers updates and deletes.

@when from=files
For files, it is the list of files already loaded.

```yaml part
read: resume
```

## write: replace {when: scenario=all,whole,columns,large,skip,one}

Swaps the old contents for the new. The new rows appear all at once, at the end, however large the load is.

```yaml part
write: replace
```

## write: append {when: scenario=new,history,files}

Adds rows and leaves existing ones alone. It suits events, logs and anything that is written once.

@when to=files
With files, it adds a new file to a folder.

```yaml part
write: append
```

## write: merge {when: to=databases scenario=changed,follow,update,keep}

Finds rows by their key. A row whose key exists is updated, and any other row is added. If a key arrives more than once in a load, the newest row wins. Files have no keys, so nothing can be merged into them.

```yaml part
write: merge
```

## Which pairs work

| | `append` | `replace` | `merge` |
|---|---|---|---|
| `full` | Adds everything again on every run | A fresh copy | Updates and adds. Rows deleted in the source stay |
| `cursor` | Adds the new rows | Not possible | Updates and adds the new rows |
| `resume` in Postgres | The history of every change | Not possible | An exact copy, deletes included |
| `resume` with files | Adds the rows of new files | Not possible | Updates and adds the rows of new files |
