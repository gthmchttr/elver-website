title: The pipeline file
description: Every option of an Elver pipeline file.
kind: docs
lead: One YAML file says what to load, from where, to where. Elver decides everything you leave out.
about: every option
---
## The smallest file

Three lines are enough.

```yaml title="orders.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { duckdb: { path: warehouse.db } }
streams: [orders, customers]
```

## from and to

One connector each, with its settings. A connector without settings can be just its name. The settings are on the page of each connector: [CSV](csv.html), [DuckDB](duckdb.html), [JSON](json.html), [Postgres](postgres.html), [SQLite](sqlite.html).

## streams

A stream is a table, a view, or a set of files. Give its name alone, or with options.

```yaml part
streams:
  - orders
  - customers:
      as: crm.people
      read: { cursor: updated_at }
      write: merge
      key: [tenant, id]
      columns: [tenant, id, name, updated_at]
      max_rejected: 100
```

| Option | Meaning | If left out |
|---|---|---|
| `as` | Its whole name in the destination | The same name |
| `read` | `full`, `{ cursor: column }` or `resume` | `full`, or `resume` with `append` |
| `write` | `append`, `replace` or `merge` | `replace` with `full`, and `merge` with the others |
| `key` | The column or columns that identify a row | The source's primary key |
| `columns` | Load only these | All |
| `max_rejected` | How many bad rows to leave out before the load fails | `0` |

`plan` shows what was chosen, and why. What each pair of `read` and `write` does is in [read and write modes](connectors.html).

### Names

`orders` finds `public.orders`, if only one table has that name. The first dot separates the schema from the table. Put a part that contains a dot itself in double quotes: `'public."odd.name"'`.

### Many streams

`streams: all` takes every stream of the source. `public.*` takes those of one schema. When the destination has no schemas, list the streams instead.

## defaults

Options for every stream that does not set its own. All of them work here, except `as`.

```yaml part
defaults: { read: { cursor: updated_at }, write: merge }
```

## options

```yaml part
options:
  profile: large
  parallelism: 8
  together: true
```

| Option | Meaning | If left out |
|---|---|---|
| `profile` | `small`: one commit for each stream. `large`: several, so that a failed load continues after the last one | `auto`, by size |
| `parallelism` | How many lanes move data at a time | One for each processor core |
| `together` | Read all streams from one moment and commit them at once | `false` |

## name

A pipeline finds its saved place by its name, which is the file name without `.yaml`. If you rename the file, set the old name to continue where it stopped.

```yaml part
name: orders
```

## Variables

`${PG_URL}` is replaced by the environment variable. `${PG_HOST:-localhost}` falls back to `localhost`. Write `$$` for a dollar sign.

A variable that is not set and has no fallback is an error. Its content is always a single value: it cannot add settings.

## YAML in short

- Only `true` and `false` are true and false. `no` and `on` are text.
- Put a number in quotes where text is meant: `password: "0123"`.
- Repeated keys, anchors, aliases and tags are refused.
