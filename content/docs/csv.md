title: CSV
description: Read and write CSV files with Elver: folders, compression, types and settings.
kind: docs
lead: Reads and writes CSV files, plain or compressed with gzip or zstd.
about: files and folders, plain or compressed
needs: either=csv
---
## This load


@when from=csv
`path` decides which tables there are: a file is one table, and in a folder each file or subfolder is one.

@when to=csv
Each table gets a folder in `out`, with one more file for each load that adds rows.

@choice yaml

## Which tables a path gives {when: from=csv}

| `path` | Tables |
|---|---|
| `data/orders.csv` | `orders` |
| `data` | One for each file, and one for each subfolder with all files in it |
| `data/2026-*.csv` | One for each file that matches |

Add `stream: orders` to load everything it finds as one table.

## Types {when: from=csv}

You can set `text`, `bool`, `smallint`, `int`, `bigint`, `real`, `double`, `decimal(12,2)`, `numeric`, `date`, `time`, `timestamp`, `timestamptz`, `uuid`, `json` and `binary`.

Without a type, Elver finds true and false, whole numbers, floats, dates and timestamps, and only if nothing is lost. Everything else stays text: `007`, `1.10`, `01/02/2024`.

## Settings for reading {when: from=csv}

Each with an example and what it changes.

@settings csv read

## Settings for writing {when: to=csv}

Each with an example and what it changes.

@settings csv write

## Good to know when reading {when: from=csv}

- **Set `decimal` for money.** Otherwise amounts are read as floats.
- **A value that does not fit is never changed.** Its row is rejected, and the load fails unless `max_rejected` allows it.
- **An empty field is no value.** An empty field in quotes is empty text.
- **One large compressed file is read by one lane.** Several smaller ones are faster.
- **Files must be UTF-8.**

## Good to know when writing {when: to=csv}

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
