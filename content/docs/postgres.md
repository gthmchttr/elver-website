title: Postgres
description: Read from and write to Postgres 15 to 19 with Elver: rights, change data capture, locks, types and every setting.
kind: docs
lead: Reads from and writes to Postgres 15 to 19, and follows changes through its log.
about: CDC, change data capture, rights, locks, slots, types
---
## Settings at a glance

Each name leads to what it does, what it accepts and an example.

@glance postgres

## What it can do

@support postgres

## Connect

Give one address, or one setting for each part. A separate setting wins over the same part of the address.

```yaml part
from:
  postgres:
    host: db.example.com
    database: shop
    user: loader
    password: ${PGPASSWORD}
    sslmode: verify-full
```

- **Only `verify-full` is safe** on a network you do not trust. The default, `prefer`, encrypts if the server offers it, but does not check who the server is.
- **Several hosts** in the address are tried in order. `target_session_attrs` chooses among them.
- **Connection poolers** such as PgBouncer must be in session mode.
- **Server settings** such as time zone, date style and `search_path` make no difference. A table without a schema is in `public`.

## Rights

Give Elver a user of its own, with only these rights.

```sql title="To read"
CREATE ROLE loader LOGIN PASSWORD '...';
GRANT SELECT ON orders, customers TO loader;
```

```sql title="To write"
-- To create tables, its own records and the staging area:
GRANT CREATE ON SCHEMA public TO loader;
-- For tables that belong to somebody else:
GRANT SELECT, INSERT, UPDATE, DELETE ON orders TO loader;
```

- **A schema other than `public`** also needs `GRANT USAGE ON SCHEMA`.
- **For CDC,** the user also needs `REPLICATION`, and a publication. See below.
- **Row security:** if it would hide rows from the user, reading fails instead of leaving them out.

## CDC

This is CDC (change data capture). Elver reads changes from the write-ahead log of Postgres, through logical replication with the plugin `pgoutput`, which is part of Postgres. With `read: resume`, the first run copies the tables, and each later one reads what was inserted, updated and deleted since. Prepare the server once:

```sql title="As an administrator"
ALTER SYSTEM SET wal_level = logical;  -- then restart
ALTER SYSTEM SET max_slot_wal_keep_size = '50GB';
ALTER ROLE loader REPLICATION;
GRANT SELECT ON orders, customers TO loader;
CREATE PUBLICATION for_elver FOR TABLE orders, customers;
```

```yaml part
from:
  postgres:
    url: ${PG_URL}
    publication: for_elver
```

- **Without these settings,** use a [cursor](connectors.html#read-cursor). It finds new and changed rows, but not deleted ones.
- **Managed services** have a setting for `wal_level`. On Amazon RDS, grant the role `rds_replication` instead of `REPLICATION`.
- **Each table needs a primary key,** or another replica identity that identifies rows.
- **Two free places** in `max_replication_slots` and in `max_wal_senders` are needed for the first run, and one after it.
- **The publication** can be left out if the user of Elver owns the tables. Elver then makes one.
- **The first run waits** until every transaction that is open when it starts has ended.
- **From Postgres 16 on, a standby works too.** Make the publication on the primary, and turn on `hot_standby_feedback`.

> **Set `max_slot_wal_keep_size`.** Postgres keeps its log until Elver has read it. If a pipeline stops running, the log grows until it fills the disk. This setting is the limit.

## Slots in the log

A replication slot is Elver's place in the log. Its name starts with `elver_`. It moves forward only after the destination has committed, so a crash loses nothing.

This shows how much log each slot holds back:

```sql title="In psql"
SELECT slot_name, active, pg_size_pretty(
  pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn))
FROM pg_replication_slots
WHERE starts_with(slot_name, 'elver_');
```

When you stop using a pipeline, remove its slot, and the publication if Elver made it:

```sql title="In psql"
SELECT pg_drop_replication_slot('elver_...');
DROP PUBLICATION elver_...;
```

- **Without `together: true`,** each table has a slot of its own, and the server reads its log once for each.

## When a table is copied again

Some changes leave no trace in the log. Elver notices them, stops and says why. The table then has to be loaded from the beginning.

- `TRUNCATE`
- A new column with a default, or a generated one. Add it without a default instead
- A renamed column, another key, or a new type that converts values
- A table that was dropped, renamed, or taken out of the publication for a while
- A partition that was attached with rows in it, or dropped
- A slot that is gone, and a server restored from a backup

**A history starts over with that,** if you load with `write: append`. Rename the old table first to keep it. Rows deleted before the new copy have no delete mark in the new table.

New columns without a default, dropped columns and new partitions are followed.

## Locks and other programs

- **Reading:** others can read and write the table. Emptying, dropping and altering it waits.
- **Writing:** rows go to a staging area first, in parallel, through binary `COPY`. The table itself is only changed in one transaction at the end.
- **One load at a time** writes a table. A second one waits, also from another machine.
- **A replace keeps** indexes, constraints, grants, triggers, comments, policies and views. Readers wait while a table with any of these is refilled.
- **`lock_timeout`** limits how long a load waits for others, 300 seconds by default.

## Partitions, views and large values

- **Partitioned tables** are read across their partitions, in parallel.
- **Views and foreign tables** are read by one lane, and cannot be followed. Neither can unlogged tables.
- **Large values** that an update left alone are not in the log. Elver takes them from the table.

## Types when reading

| In Postgres | Read as |
|---|---|
| Whole numbers, floats, `boolean`, `text`, `uuid`, `bytea`, `date`, `time`, `timestamp` | The same |
| `numeric(p,s)` up to 38 digits | Decimal |
| Other `numeric`, and `money` | Exact text |
| `timestamptz` | Timestamp in UTC |
| `json`, `jsonb` | JSON |
| Arrays and composite types | JSON |
| Enums | Text |
| Domains | Their base type |
| `interval`, `timetz`, ranges, network and geometric types, and all others | Text, as Postgres writes it |

## Speed

@speed postgres

[How it was measured](speed.html).

## Settings for the connection

They are the same for a source and a destination.

@settings postgres both

## Settings for reading

`publication` and `keep_dropped_partitions` are only for `read: resume`, and `where` is for all other ways to read.

@settings postgres read

## Settings for writing

@settings postgres write

## With other connectors

{{routes}}
