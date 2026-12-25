title: Postgres
description: Read from and write to Postgres 15 to 19 with Elver, including change data capture.
kind: docs
lead: Reads from and writes to Postgres 15 to 19, and follows changes through its log.
about: tables, views and every change
needs: either=postgres
---
## This load

Keep the address in an environment variable, because it holds the password.

@choice yaml

## One setting for each part of the address

They can replace the address, or change a part of it.

@when from=postgres
```yaml part
from:
  postgres:
    host: db.example.com
    database: shop
    user: loader
    password: ${PGPASSWORD}
    sslmode: verify-full
```

@when to=postgres
```yaml part
to:
  postgres:
    host: db.example.com
    database: shop
    user: loader
    password: ${PGPASSWORD}
    sslmode: verify-full
```

## Settings for the connection

They are the same for a source and a destination.

@settings postgres both

## Settings for following changes {when: from=postgres scenario=follow,history}

Only for `read: resume`.

@settings postgres read

## Settings for writing {when: to=postgres}

@settings postgres write

## Types when reading {when: from=postgres}

Most types arrive as what they are. These are different:

| In Postgres | Read as |
|---|---|
| `numeric` without a precision, or above 38 digits, and `money` | Exact text |
| `timestamptz` | Timestamp in UTC |
| Arrays and composite types | JSON |
| `interval`, ranges, network and geometric types, and others | Text, as Postgres writes it |

## Good to know when reading {when: from=postgres}

- **Only `verify-full` is safe** on a network you do not trust.
- **Connection poolers** such as PgBouncer must be in session mode.
- **While a table is read,** others can write to it, but not empty, drop or alter it.

## Good to know when writing {when: to=postgres}

- **A replace keeps** indexes, constraints, grants, triggers, comments, policies and views. It is refused if a foreign key would change rows of other tables. Use `merge` there.
- **Tables created by Elver have no key or index.** An index on the key makes merging into large tables faster.

## What it can do

| Mode | Supported |
|---|---|
| `read: full`, `cursor` | Yes |
| `read: resume` | Yes: every insert, update and delete. [Postgres has to be prepared](follow-postgres.html) |
| `write: append`, `replace`, `merge` | Yes |
| `together` | Yes, as a source and as a destination |
