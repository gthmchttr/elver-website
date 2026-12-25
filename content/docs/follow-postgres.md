title: Follow changes in Postgres
description: Change data capture from Postgres with inserts, updates and deletes.
kind: docs
lead: Postgres keeps a log of every insert, update and delete. Elver can read it, so the copy follows the original, deleted rows included.
about: with updates and deletes
---
## Prepare Postgres

- `wal_level = logical`. This takes a restart. Managed services have a setting for it.
- A user with the `REPLICATION` attribute, or the role `rds_replication` on Amazon RDS, and `SELECT` on the tables.
- A primary key on each table.
- Two free places in `max_replication_slots` and in `max_wal_senders`.

```sql title="As an administrator"
ALTER SYSTEM SET wal_level = logical;  -- then restart
ALTER SYSTEM SET max_slot_wal_keep_size = '50GB';
ALTER ROLE loader REPLICATION;
GRANT SELECT ON orders, customers TO loader;
```

> **Set `max_slot_wal_keep_size`.** Postgres keeps its log until Elver has read it. If a pipeline stops running, the log grows until it fills the disk. This setting is the limit.

## Write the file

`resume` reads what changed since the last run. `together: true` lets all tables share one place in the log and commits their changes at once.

```yaml title="follow.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { duckdb: { path: warehouse.db } }
streams: [customers, orders]
defaults: { read: resume, write: merge }
options:  { together: true }
```

## Run it

The first run copies the tables.

@output follow-1

Then one order was added, one changed and ten deleted. The next run loads those 12 changes.

@output follow-2

Changes arrive when you run Elver, so [run it on a schedule](schedule.html).

## Keep the history

With `write: append`, every change becomes a row of its own. Two extra columns describe it.

| Column | What it holds |
|---|---|
| `_elver_deleted` | True if the row was deleted. Its other columns are then empty, except for the key |
| `_elver_seq` | A number that puts the changes in order |

## When a table is copied again

Some changes leave no trace in the log. Elver notices them, stops and says why. The table then has to be loaded from the beginning.

- `TRUNCATE`
- A new column with a default. Add it without one instead
- A renamed column, another key, or a new type that converts values
- A table that was dropped or renamed

New columns without a default and dropped columns are followed.

## Retire a pipeline

When you stop using a pipeline, remove its place in the log, or Postgres keeps the log for it.

```sql title="In psql"
SELECT slot_name, active FROM pg_replication_slots
WHERE starts_with(slot_name, 'elver_');

SELECT pg_drop_replication_slot('elver_...');
DROP PUBLICATION elver_...;
```
