title: The pipeline file
description: Every option of an Elver pipeline file, with examples.
kind: docs
---
A pipeline is one YAML file. It needs three things: `from`, `to` and `streams`.

```yaml title="orders.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { duckdb: { path: warehouse.db } }
streams: [public.orders, public.customers]
```

| Option | What it is | If you leave it out |
|---|---|---|
| `from` | The connector to read from | Required |
| `to` | The connector to write to | Required |
| `streams` | The tables or files to load | Required |
| `defaults` | Options shared by all streams | Nothing is shared |
| `options` | Choices for the whole run | See [options](#options) |
| `name` | Which saved state to use | The file name without `.yaml` |

An option with nothing after it counts as left out. Mistakes are reported all at once, with line and column, and without repeating any value from the file.

## from and to

One connector each, with its settings. The connector checks its own settings.

```yaml part
from: { postgres: { url: ${PG_URL} } }
to:   { duckdb: { path: warehouse.db } }
```

A connector without settings can be just its name:

```yaml part
to: duckdb
```

## streams

A stream is one table, or one set of rows from files. List names, or names with options:

```yaml part
streams:
  - public.orders
  - public.customers:
      as: crm.people
      read: { cursor: updated_at }
      write: merge
      key: [tenant, id]
      columns: [tenant, id, name, updated_at]
      max_rejected: 100
```

Indent the options further than the stream name.

| Option | Values | If you leave it out |
|---|---|---|
| `as` | The whole name in the destination | The name in the source |
| `read` | `full`, `resume` or `{ cursor: column }` | Elver decides |
| `write` | `append`, `replace` or `merge` | Elver decides |
| `key` | One column, or a list | The key the source reports |
| `columns` | One column, or a list | Every column |
| `max_rejected` | A whole number | 0, so the first bad row stops the run |

### read

- `full` reads everything, every time.
- `{ cursor: column }` reads the rows whose value in that column moved since the last run.
- `resume` reads what changed since the last run, if the source keeps track of that.

### write

- `append` adds rows to what is there.
- `replace` swaps the old contents for the new.
- `merge` updates rows with the same key and adds the rest.

[How loading works](loading.html) describes each one.

### Many streams

Write `streams: all` to take every stream, or `public.*` for one schema. Options work on patterns too, except `as`.

```yaml part
streams:
  - public.*: { write: merge }
  - logs.*: { write: append }
```

The star on its own needs its quotes. `all`, `"*"` and `schema.*` are the only patterns.

### Names with dots

The first dot splits the schema from the table. Put double quotes around a part that contains a dot itself. If the whole line starts with a double quote, wrap it in single quotes.

```yaml part
streams:
  - public."odd.name"
  - '"odd.schema".orders'
```

Two streams cannot load into the same destination name. Use `as` to rename one of them.

## defaults

Any stream option except `as`, for every stream that does not set its own.

```yaml part
defaults:
  read: { cursor: updated_at }
  write: merge
streams:
  - public.orders
  - public.countries: { read: full, write: replace }
```

## options

```yaml part
options:
  profile: large
  parallelism: 8
  together: true
```

| Option | Values | If you leave it out |
|---|---|---|
| `profile` | `small`: one commit per stream. A failure starts the stream again. `large`: several commits. A failure continues after the last one. `auto`: Elver picks. | `auto` |
| `parallelism` | How many parts to move at a time, 1 or more | The number of processors, within what both connectors allow |
| `together` | `true` reads all streams from one moment and commits them at once | `false` |

## name

Elver remembers where each pipeline ended. `name` says which memory to use. A file called `nightly.yaml` is named `nightly` unless you say otherwise.

```yaml part
name: nightly
```

If you rename the file, set `name` to the old name to continue where it stopped.

## Variables

| You write | You get |
|---|---|
| `${PG_URL}` | The environment variable `PG_URL`. An error if it is not set. |
| `${PG_HOST:-localhost}` | `PG_HOST`, or `localhost` if it is unset or empty |
| `$$` | A plain `$` |

A variable's content is always one value. It cannot add settings or lines to the file, whatever it contains.

Variables work for any setting. `port: ${PG_PORT}` becomes a number because the connector expects one, and a password made only of digits stays text.

A number typed straight into the file needs quotes where text is expected:

```yaml part setting
password: "0123"
```

## YAML to know about

The file is YAML 1.2.

- Only `true` and `false` are booleans. `no` and `on` are text.
- `010` is the number ten.
- Quote a value to keep it as text.
- Anchors (`&`), aliases (`*`), tags (`!`) and repeated keys are refused.
