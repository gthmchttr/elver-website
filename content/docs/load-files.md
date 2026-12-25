title: Load a folder of files
description: Load CSV or JSON files into a database, and only the new ones on later runs.
kind: docs
lead: Load every CSV or JSON file in a folder into one table. Later runs load only the files that are new.
about: CSV and JSON, new files only
---
## Write the file

- `path` is a file, a folder or a pattern.
- `stream: sales` puts everything it finds into one table. Without it, each file is a table of its own.
- `types` sets the type of a column. Set `decimal` for money.
- `read: resume` remembers which files were loaded.

```yaml title="sales.yaml"
from:
  csv:
    path: sales/*.csv
    stream: sales
    types: { amount: "decimal(12,2)" }
to: { duckdb: { path: warehouse.db } }
streams:
  - sales: { read: resume, write: append }
```

For JSON, write `json` instead of `csv`. Both also read files that end in `.gz` or `.zst`.

## See the types

Elver works out the other types from the first 10,000 rows. `preview` shows them above the data.

@output files-preview

## Load

The first run loads both files.

@output files-1

After `sales/2026-03.csv` was added, the next run loads just that one.

@output files-2

> **Write new rows to new files.** A file that changes after it was loaded is an error, because its rows would be loaded twice. Write a file under another name first, and rename it when it is complete.

## When a value does not fit

A value is never rounded, cut or turned into nothing. The load stops and names the file, the line and the column.

@output files-bad

Correct the file and run again, or allow some bad rows with `max_rejected: 10`. Elver then loads the others and lists what it left out.

@output files-rejected
