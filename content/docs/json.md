title: JSON
description: Read and write JSON Lines and JSON arrays with Elver.
kind: docs
lead: Reads and writes JSON files: one object on each line, or an array of objects. Plain, or compressed with gzip or zstd.
about: lines or arrays, plain or compressed
needs: either=json
---
## This load


@when from=json
`path` decides which tables there are: a file is one table, and in a folder each file or subfolder is one.

@when to=json
Each table gets a folder in `out`, with one more file for each load that adds rows.

@choice yaml

## Which tables a path gives {when: from=json}

| `path` | Tables |
|---|---|
| `data/orders.json` | `orders` |
| `data` | One for each file, and one for each subfolder with all files in it |
| `data/2026-*.json` | One for each file that matches |

Add `stream: orders` to load everything it finds as one table.

## Objects and lists {when: from=json}

Each key of an object becomes a column. Objects and lists inside it become one JSON column.

## Settings for reading {when: from=json}

Each with an example and what it changes.

@settings json read

## Settings for writing {when: to=json}

Each with an example and what it changes.

@settings json write

## Good to know when reading {when: from=json}

- **A key that first appears after the sampled rows** has no column, so its row is rejected. Set its type, or `sample_rows: 0`.
- **A missing key is no value,** the same as `null`.
- **A list, or a compressed file, is read by one lane.** Large files are fastest with an object on each line.

## Good to know when writing {when: to=json}

- **Numbers keep all their digits.** Some programs that read the files round those with more than 15.
- **Keep the folder `.elver`** next to the files you write. It says what is already there.

## What it can do

| Mode | Supported |
|---|---|
| `read: full`, `cursor` | Yes |
| `read: resume` | Yes: loads the files that are new since the last run |
| `write: append` | Yes, in a folder. It adds a file |
| `write: replace` | Yes |
| `write: merge` | No: files have no keys, so a row cannot be found and changed |
| `together` | As a source. Files cannot be committed in one step |
