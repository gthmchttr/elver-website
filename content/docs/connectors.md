title: Connectors
description: The five Elver connectors, their status, and what each one does as a source and a destination.
kind: docs
---
A connector knows one system. Each works in both directions, so the same connector reads from and writes to it.

> **Status:** all five connectors are being built. This page describes what each one will do.

| Connector | Append | Replace | Merge | Resume |
|---|---|---|---|---|
| CSV | To a directory | Yes | No | New files |
| JSON | To a directory | Yes | No | New files |
| Postgres | Yes | Yes | Yes | Every change |
| SQLite | Yes | Yes | Yes | No |
| DuckDB | Yes | Yes | Yes | No |

Append, replace and merge are ways to write. Resume means picking up what changed since the last run. [How loading works](loading.html) explains them.

A connector supports everything its system allows. When a system cannot do something, Elver gives the reason:

```text
cannot merge: files have no keys
```

## CSV

Reads many files at once, by name or by pattern, plain or compressed with gzip or zstd. Large files are read in parallel. An empty field and an empty text (`""`) stay different.

As a destination, it writes to a directory or to a single file. A directory can be appended to and replaced. A single file can only be replaced.

## JSON

Reads and writes JSON files, with the same patterns, compression and destination rules as CSV. Nested values are kept as JSON text.

## Postgres

For Postgres 15 to 19, over a direct connection. It reads and writes with `COPY`, the fast path Postgres has for bulk data.

It can also capture changes, including deletes. The server needs `wal_level=logical`. Tables with very large values also need `REPLICA IDENTITY FULL`, so that each change holds the complete row.

Replacing a table keeps the views, grants and foreign keys that depend on it.

## SQLite

Reads from and writes to one database file. SQLite allows one writer at a time, so everything is committed in a single transaction. It keeps no log of changes: use a cursor to load only what is new.

## DuckDB

For DuckDB 2. Rows are staged in parallel and committed in one transaction. Only one process can hold a DuckDB file, so the same file cannot be both source and destination. DuckDB keeps no log of changes: use a cursor to load only what is new.

## Another system

The connector SDK is the same one these five are built on. See [Building a connector](building-a-connector.html).
