title: The pipeline file
description: Every option of an Elver pipeline file, with its default and an example.
kind: docs
lead: One YAML file says what to load, from where, to where. Elver decides everything you leave out.
about: every option, with examples
---
## Your file

`from` and `to` take one connector each, with its settings. `streams` lists what to load: tables, views, or sets of files.

@choice yaml

`elver plan {{file}}` shows what Elver chose for everything else, and why.

## read

What to read on each run: `full`, `{ cursor: column }` or `resume`.

**If left out:** `full`. With `write: append` it is `resume`.

@when scenario=all,keep,whole,columns,large,skip,one
```yaml part
defaults: { read: full }
```

@when scenario=changed,new
```yaml part
defaults: { read: { cursor: updated_at } }
```

@when scenario=follow,history,files,update
```yaml part
defaults: { read: resume, write: append }
```

What each does is in [read and write modes](connectors.html).

## write

How to write it: `append`, `replace` or `merge`.

**If left out:** `replace` with `read: full`, and `merge` with the others.

@when scenario=all,whole,columns,large,skip,one
```yaml part
defaults: { write: replace }
```

@when scenario=changed,follow,update,keep
```yaml part
defaults: { read: full, write: merge }
```

@when scenario=new,history,files
```yaml part
defaults: { read: resume, write: append }
```

## key {when: scenario=changed,follow,update,keep}

The column or columns that identify a row. `merge` finds rows by it.

**If left out:** the primary key of the source.

```yaml part
streams:
  - orders: { write: merge, read: full, key: id }
  - order_items:
      read: full
      write: merge
      key: [order_id, line]
```

## as {when: scenario=whole,columns}

The whole name of the table in the destination. The first dot separates the schema from the table.

**If left out:** the same name.

```yaml part
streams:
  - customers: { as: crm.people }
```

## columns {when: scenario=columns}

Load only these. The others are not even read.

**If left out:** all columns.

```yaml part
streams:
  - customers: { columns: [id, name] }
```

## max_rejected {when: scenario=skip}

How many bad rows to leave out of each table before the load fails. Each one is listed.

**If left out:** `0`, so one bad row stops the load.

```yaml part
defaults: { max_rejected: 100 }
```

## together {when: to=databases scenario=whole,follow}

Reads all streams from one moment and commits them at once.

**If left out:** `false`. Each table is read and committed on its own.

```yaml part
options: { together: true }
```

## profile {when: scenario=large}

`small` makes one commit for each stream. `large` makes several, so that a failed load continues after the last one.

**If left out:** `auto`, by size.

```yaml part
options: { profile: large }
```

## parallelism

How many lanes move data at a time. Set `1` to keep the order of rows, or to go easy on the source.

**If left out:** one for each processor core.

```yaml part
options: { parallelism: 2 }
```

## name

A pipeline finds its saved place by its name. If you rename the file, set the old name to continue where it stopped.

**If left out:** the file name without `.yaml`.

```yaml part
name: orders
```

## defaults

Options for every stream that does not set its own. All options of a stream work here, except `as`.

```yaml part
defaults: { read: { cursor: updated_at }, write: merge }
streams:
  - orders
  - customers: { read: full, write: replace }
```

## Names of streams

`orders` finds `public.orders`, if only one table has that name. Put a part that contains a dot itself in double quotes.

```yaml part
streams:
  - billing.invoices
  - 'public."odd.name"'
```

## Many streams

`streams: all` takes every stream of the source. A pattern takes those of one schema. If the destination has no schemas, list the streams instead.

```yaml part
streams: [public.*]
```

## Variables

`${PG_URL}` is replaced by the environment variable. `${PG_HOST:-localhost}` falls back to `localhost`. Write `$$` for a dollar sign.

```yaml part
from:
  postgres:
    host: ${PG_HOST:-localhost}
    password: ${PGPASSWORD}
```

A variable that is not set and has no fallback is an error. Its content is always a single value: it cannot add settings.

## YAML in short

- Only `true` and `false` are true and false. `no` and `on` are text.
- Put a number in quotes where text is meant: `password: "0123"`.
- Repeated keys, anchors, aliases and tags are refused.
