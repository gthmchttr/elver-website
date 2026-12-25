title: Commands
description: Every elver command with its options, output and exit codes.
kind: docs
lead: Seven commands. Each explains itself with `--help`.
about: options, output, exit codes
---
## At a glance

| Command | What it does | Options |
|---|---|---|
| `elver connectors [name]` | Lists the installed connectors, or shows one in detail | `--json` |
| `elver init [file]` | Writes a commented file to start from. Never overwrites one | `--from`, `--to` |
| `elver check <file>` | Reads the file and reaches both ends | `--json` |
| `elver preview <file> [stream]` | Shows a few rows of the source | `--rows` |
| `elver plan <file>` | Says what a run would do, and why | `--state`, `--json` |
| `elver run <file>` | Loads | `--state`, `--json` |
| `elver status [file]` | Shows past runs, and how far each stream is loaded | `--state`, `--json` |

## connectors

Shows what each installed connector can read and write. Add a name to see its limits and settings.

@output connectors

A connector is a program called `elver-connector-<name>`. Elver looks for it next to itself, then in the directory that `ELVER_CONNECTORS` names, then in your `PATH`.

## check

Tells you whether the file is valid and both ends can be reached. No data moves.

@choice check

What it says when the source cannot be reached:

@choice bad

## preview

Shows 10 rows of the first stream, or of the one you name. `--rows 3` shows three.

@choice preview

## plan

Shows where each stream goes, and every choice with its reason. No data moves.

@choice plan

## run

A stream that fails does not keep the others from loading.

@choice run

Ctrl-C stops a run in good order, within about two seconds. The next run carries on from there.

## status

Without a file, it lists every pipeline that ran from this directory.

@choice status

A run is `running`, `succeeded`, `failed`, `cancelled`, or `interrupted` if it was killed. The history is kept in `.elver/state.db` next to the pipeline file, or where `--state` says. It holds the last 200 runs of each pipeline.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Success |
| `1` | Something failed: a load, or reaching a system |
| `2` | Wrong command line, pipeline file or setting, or a missing connector. Nothing was loaded |
| `130` | Cancelled |

[Common failures and how to fix them](troubleshooting.html).

## Use it in scripts

Results go to standard output. Progress, warnings and failures go to standard error. Away from a terminal, everything is plain text without lines or color.

`--json` writes one document. It has a `status` of `succeeded`, `failed` or `cancelled`. Each failure says what happened, whether the destination changed, and what to do next.

`NO_COLOR` turns the color off.
