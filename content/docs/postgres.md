title: Postgres
description: Read from and write to Postgres 15 to 19 with Elver, including change data capture.
kind: docs
lead: Reads from and writes to Postgres 15 to 19, and follows changes through its log.
about: tables, views and every change
---
## Connect

Keep the address in an environment variable, because it holds the password.

```yaml title="orders.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { duckdb: { path: warehouse.db } }
streams: [orders, customers]
```

The parts can also be given one by one.

```yaml part
from:
  postgres:
    host: db.example.com
    database: shop
    user: loader
    password: ${PGPASSWORD}
    sslmode: verify-full
```

## What it can do

| Mode | Supported |
|---|---|
| `read: full`, `cursor` | Yes |
| `read: resume` | Yes: every insert, update and delete. [Postgres has to be prepared](follow-postgres.html) |
| `write: append`, `replace`, `merge` | Yes |
| `together` | Yes, as a source and as a destination |

## Settings

| Setting | Default | Meaning |
|---|---|---|
| `url` | | `postgres://user:password@host:5432/database` |
| `host`, `port` | `localhost`, `5432` | A name, an address, or the directory of a socket |
| `database` | the user's name | |
| `user`, `password` | `postgres`, none | |
| `sslmode` | `prefer` | `disable`, `prefer`, `require`, `verify-ca` or `verify-full` |
| `sslrootcert` | the system's | File with the authority to trust |
| `sslcert`, `sslkey` | | Files with a client certificate and its key |
| `connect_timeout` | `10` | Seconds to wait for one server |

Only for following changes:

| Setting | Default | Meaning |
|---|---|---|
| `publication` | Elver makes one | A publication you made yourself |
| `keep_dropped_partitions` | `false` | Keep the rows of a partition that was dropped |

Only for writing:

| Setting | Default | Meaning |
|---|---|---|
| `json_type` | `json` | `json` keeps every byte. `jsonb` is faster to search |
| `lock_timeout` | `300` | Seconds to wait until others release the table |

## Types

Most types arrive as what they are. These are different:

| In Postgres | Read as |
|---|---|
| `numeric` without a precision, or above 38 digits, and `money` | Exact text |
| `timestamptz` | Timestamp in UTC |
| Arrays and composite types | JSON |
| `interval`, ranges, network and geometric types, and others | Text, as Postgres writes it |

## Good to know

- **Only `verify-full` is safe** on a network you do not trust.
- **A replace keeps** indexes, constraints, grants, triggers, comments, policies and views. It is refused if a foreign key would change rows of other tables. Use `merge` there.
- **Tables created by Elver have no key or index.** An index on the key makes merging into large tables faster.
- **Connection poolers** such as PgBouncer must be in session mode.
- **While a table is read,** others can write to it, but not empty, drop or alter it.
