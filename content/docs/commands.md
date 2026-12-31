title: Commands
description: Every elver command with its options, output and exit codes.
kind: docs
lead: Ten commands. Each explains itself with `--help`.
about: options, output, exit codes
---
## At a glance

| Command | What it does | Options |
|---|---|---|
| `elver connectors [name]` | Lists the installed connectors, or shows one in detail | `--json` |
| `elver install <connector>` | Installs connectors, or other versions of them | `--dir` |
| `elver upgrade [connector]` | Brings Elver and the installed connectors up to date, or only the ones you name | |
| `elver init [file]` | Writes a commented file to start from. Never overwrites one | `--from`, `--to` |
| `elver check <file>` | Reads the file and reaches both ends | `--json` |
| `elver preview <file> [stream]` | Shows a few rows of the source | `--rows` |
| `elver plan <file>` | Says what a run would do, and why | `--state`, `--json` |
| `elver run <file>` | Loads, once or [again and again](follow.html) | `--follow`, `--every`, `--state`, `--json` |
| `elver errors <file> <stream>` | Writes the saved bad rows out as they were | `--source` |
| `elver status [file]` | Shows past runs, and how far each stream is loaded | `--state`, `--json` |

## init

Writes a file to start from, with every setting explained in it. Without `--from` or `--to`, it asks: it lists the installed connectors that can be a source, or a destination, and takes a number or a name. Where nobody can answer, as in a script, it says what is missing and stops.

```sh title="In your shell"
elver init orders.yaml --from postgres --to duckdb
```

## connectors

Shows what each installed connector can read and write. Add a name to see its limits, its settings, and which of them can be set for one table.

@output connectors

A connector is a program called `elver-connector-<name>`. Elver looks for it next to itself, then in the directory that `ELVER_CONNECTORS` names, then in your `PATH`.

## install and upgrade

Get connectors, and newer versions, from the [releases](https://github.com/gthmchttr/elver/releases).

```sh title="In your shell"
elver install postgres duckdb   # the newest that work with Elver
elver install postgres@0.1.1    # a certain version
elver upgrade                   # Elver and all its connectors
elver upgrade postgres          # only this connector
```

- **Connectors go next to `elver`,** or where the one they replace is. `--dir` names another directory.
- **Each download** is compared with the checksums of the release and started once, before it takes its place. If anything goes wrong, nothing is changed.
- **Connectors you built yourself** are left alone, if there is no release of that name.
- **`HTTPS_PROXY`** is respected.

## check

Tells you whether the file is valid and both ends can be reached. A database also checks every `where`. No data moves. It never runs the program of [`run`](programs.html), which `plan`, `preview` and `run` each run once.

@example check

What it says when the source cannot be reached:

@example bad

## preview

Shows 10 rows of the first stream, or of the one you name. `--rows 3` shows three.

@example preview

## plan

Shows where each stream goes, every choice with its reason, and the condition in `where`. No data moves.

@example plan

## run

A stream that fails does not keep the others from loading.

@example run

Ctrl-C stops a run in good order, within about two seconds. The next run carries on from there.

`--follow` keeps it running and loads what is new, every 10 seconds or as often as `--every` says. [Keep loading](follow.html).

## errors

Writes out the bad rows that `errors: true` saved, in the format they had. Send them to a file to correct them.

@output errors-show

Rows of different kinds, such as those of two CSV files with different headers, cannot stand in one file. `--source` names the one you want. [More about bad rows](bad-rows.html).

## status

Without a file, it lists every pipeline that ran from this directory.

@example status

A run is `running`, `succeeded`, `failed`, `cancelled`, or `interrupted` if it was killed. With `--follow` it is `following`, and `stopped` at the end. The history is kept in `.elver/state.db` next to the pipeline file, or where `--state` says. It holds the last 200 runs of each pipeline.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Success, or `run --follow` was stopped |
| `1` | Something failed: a load, or reaching a system |
| `2` | Wrong command line, pipeline file or setting, or a missing connector. Nothing was loaded |
| `130` | Cancelled |

[Common failures and how to fix them](troubleshooting.html).

## Use it in scripts

Results go to standard output. Progress, warnings and failures go to standard error. Away from a terminal, everything is plain text without lines or color.

`--json` writes one document. It has a `status` of `succeeded`, `failed` or `cancelled`. Each failure says what happened, whether the destination changed, and what to do next.

`NO_COLOR` turns the color off.
