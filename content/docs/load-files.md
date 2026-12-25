title: Load a folder of files
description: Load CSV or JSON files into a database or other files, and only the new ones on later runs.
kind: docs
lead: Load every file in a folder. Later runs can load only the files that are new.
about: CSV and JSON, new files only
needs: from=files scenario=files,update,one,skip
---
## Write the file

@when scenario=files,update,skip
- `path` is a file, a folder or a pattern. In a folder, each subfolder is a table with all files in it.

@when scenario=one
- `path` is a file, a folder or a pattern.
- `stream: sales` puts everything it finds into one table. Without it, each file is a table of its own.

@when scenario=files,update
- `read: resume` remembers which files were loaded.

@when scenario=update
- `key: id` says which rows are the same, so that newer ones replace older ones.

@when scenario=skip
- `types` sets the type of a column. A value that does not fit makes its row a bad one.
- `max_rejected` is the number of bad rows to accept in each table.

@choice yaml

Files that end in `.gz` or `.zst` are read as well.

## See the types

Elver works out the types from the first 10,000 rows. `preview` shows them above the data. [What each type becomes](types.html).

@choice preview

## Load

@choice run

## Load again

@when scenario=files,update
After one file with two rows was added, the next run loads just that one.

@when scenario=one
After one file was added, all of them are loaded again, and the table is replaced.

@when scenario=skip
Everything is loaded again. The bad row is listed until it is corrected.

@choice again

## Write new rows to new files {when: scenario=files,update}

A file that changes after it was loaded is an error, because its rows would be loaded twice. Write a file under another name first, and rename it when it is complete.

## Only new files, into one table {when: scenario=one}

Add `read: resume`, and later runs load only the files that are new.

```yaml part
streams:
  - sales: { read: resume, write: append }
```

## Set the types yourself {when: scenario=files,update,one}

Set `decimal` for money, and `text` for codes that look like numbers.

@when from=csv
```yaml part
from:
  csv:
    path: data
    types: { orders: { total: "decimal(12,2)", code: text } }
```

@when from=json
```yaml part
from:
  json:
    path: data
    types: { orders: { total: "decimal(12,2)" } }
```

## When a value does not fit

A value is never rounded, cut or turned into nothing. The load stops and names the file, the line and the column.

@output files-bad

Correct the file and run again, or allow some bad rows with `max_rejected: 10`. Elver then loads the others and lists what it left out.

## The answer of an API {when: from=json}

If the list is inside an object, such as `{"data": {"items": [...]}}`, say where.

```yaml part
from:
  json:
    path: answer.json
    records: data.items
```

## Files without a header {when: from=csv}

Give the columns their names.

```yaml part
from:
  csv:
    path: data
    header: false
    columns: [id, name, total]
```
