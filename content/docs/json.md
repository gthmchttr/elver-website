title: JSON
description: Read and write JSON Lines and JSON arrays with Elver.
kind: docs
lead: Reads and writes JSON files: one object on each line, or an array of objects. Plain, or compressed with gzip or zstd.
about: lines or arrays, plain or compressed
---
## Connect

Each key of an object becomes a column. Objects and lists inside it become one JSON column.

```yaml title="events.yaml"
from: { json: { path: data/events.ndjson } }
to:   { duckdb: { path: warehouse.db } }
streams: [events]
```

A folder or a pattern works as well. Each file is then a stream, and a subfolder is one stream of all files in it. Add `stream: events` to load everything as one table.

### The answer of an API

If the list is inside an object, such as `{"data": {"items": [...]}}`, say where.

```yaml part
from:
  json:
    path: answer.json
    records: data.items
```

### Write JSON

A folder gets one more file for each load. `out/{stream}.json` is one file for each stream.

```yaml title="export.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { json: { path: out } }
streams: [orders]
```

## What it can do

| Mode | Supported |
|---|---|
| `read: full`, `cursor` | Yes |
| `read: resume` | Yes: loads the files that are new since the last run |
| `write: append` | Yes, in a folder. It adds a file |
| `write: replace` | Yes |
| `write: merge` | No: files have no keys, so a row cannot be found and changed |
| `together` | As a source. Files cannot be committed in one step |

## Settings for reading

| Setting | Default | Meaning |
|---|---|---|
| `path` | required | A file, a folder or a pattern |
| `stream` | | Load everything as one stream with this name |
| `records` | | The keys that lead to the list of records, like `data.items` |
| `types` | | Types of columns, like `{ price: "decimal(12,2)" }` |
| `sample_rows` | `10000` | How many rows to look at for the other types. `0` for all |
| `key` | | The columns that identify a row, for `merge` |

## Settings for writing

| Setting | Default | Meaning |
|---|---|---|
| `path` | required | A folder, or a file like `out/{stream}.json` |
| `format` | `lines` | `lines`: an object on each line. `array`: one array of objects |
| `compression` | from the file name | `none`, `gzip` or `zstd` |

## Good to know

- **A key that first appears after the sampled rows** has no column, so its row is rejected. Set its type, or `sample_rows: 0`.
- **A missing key is no value,** the same as `null`.
- **Numbers keep all their digits.** Some programs that read the files round those with more than 15.
- **A list, or a compressed file, is read by one lane.** Large files are fastest with an object on each line.
- **Keep the folder `.elver`** next to the files you write. It says what is already there.
