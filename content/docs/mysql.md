title: MySQL
description: Read from and write to MySQL and MariaDB with Elver: rights, logging in, locks, types and every setting.
kind: docs
lead: Reads from and writes to MySQL 8.0 and newer, and MariaDB 10.11 and newer.
about: also MariaDB; rights, locks, types
---
{{routes}}

## What it can do

@support mysql

It is tested with MySQL 8.4 and 9.7, and with MariaDB 10.11, 11.4, 11.8 and 12.3. MariaDB uses the same connector, `mysql`.

## New and changed rows

The binary log is not read. Elver finds them with a cursor: a column that grows with every new or changed row, such as `updated_at`. Each run reads the rows above the highest value so far.

```yaml part
settings: { read: { cursor: updated_at }, write: merge }
```

- **For rows that never change,** a rising `id` with `write: append` is enough.
- **An index on the column** makes each run faster.
- **Deleted rows** are not noticed. Load everything now and then with `read: full` and `write: replace`.
- [What a cursor cannot see](connectors.html#read-cursor)

## Connect

Give one address, or one setting for each part. A separate setting wins over the same part of the address.

```yaml part
from:
  mysql:
    host: db.example.com
    database: shop
    user: loader
    password: ${MYSQL_PASSWORD}
    sslmode: verify-full
```

- **Only `verify-full` is safe** on a network you do not trust. The default, `prefer`, encrypts if the server offers it, but does not check who the server is.
- **Several hosts** in the address are tried in order.
- **A Unix socket** is a `host` that is a path, such as `/run/mysqld/mysqld.sock`. `localhost` means TCP.
- **Settings of the server** such as its SQL mode and time zone make no difference.

## Logging in

Users can have `caching_sha2_password`, `mysql_native_password`, `ed25519` or `parsec`.

- **Without encryption,** a user with `caching_sha2_password` can be refused until the server has seen the password once. Use TLS or a socket, or set [`allow_public_key_retrieval`](#both-allow-public-key-retrieval) on a network where nobody can change what is sent.
- **`mysql_clear_password`,** which PAM and some cloud providers use, sends the password as it is. It needs `sslmode: verify-ca` or `verify-full`, or a socket.

## Rights

Give Elver a user of its own, with only these rights.

```sql title="To read"
CREATE USER loader IDENTIFIED BY '...';
GRANT SELECT, LOCK TABLES ON shop.* TO loader;
```

```sql title="To write"
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX
  ON shop.* TO loader;
```

`LOCK TABLES` lets Elver fix one moment for all tables, which takes an instant at the start. Without it, everything is read over one connection, and the run says so.

## Databases and names

What other systems call a schema is a database here.

- **The database in the address** is the default one. `orders` is a table in it, and `crm.people` is one of the database `crm`.
- **A source without a database** reads all databases of the server, except its own.
- **A table from the default schema** of another system, such as `public.orders` in Postgres, arrives in the database of the address. One from another schema, such as `billing.invoices`, arrives in the database `billing`.

## Locks and other programs

- **Reading:** others can read and write the table. Altering, emptying and dropping it waits.
- **Tables without snapshots,** such as those of MyISAM, stay locked against writers while they are read.
- **One load at a time** writes a table. A second one waits, also from another machine.
- **Proxies** that hand each transaction to another connection do not work, because the lock ends with the connection.

## How rows arrive

- **`append` and `merge`** change the table in one transaction, together with the saved position.
- **`replace`, and new tables,** are filled under another name. One `RENAME TABLE` then puts all of them in place at once.
- **A replace keeps** indexes, defaults of columns, comments of columns, grants and views.
- **A table with triggers, foreign keys, partitions, versioning, named checks or a comment of its own** is emptied and filled within one transaction instead. This is slower for large tables.
- **A value that does not fit your own column exactly** makes the load fail. It is never rounded or cut.

For the fastest way in, the server has to allow `LOAD DATA LOCAL`:

```sql title="As an administrator"
SET PERSIST local_infile = ON;  -- MariaDB: SET GLOBAL, and local_infile=ON in its file
```

Without it, rows go in with `INSERT`, and the run says so.

## Types when reading

| In MySQL and MariaDB | Read as |
|---|---|
| `tinyint(1)`, `bit(1)` | True or false. Any other number than 0 and 1 makes a bad row, unless you set [`types`](#read-types) |
| Whole numbers | A whole number of 16, 32 or 64 bits, whichever holds all of them |
| `bigint unsigned` | Decimal of 20 digits |
| `decimal` up to 38 digits | Decimal. A wider one is read as exact text |
| `float`, `double`, `date`, `json` | The same |
| `year` | 16-bit integer |
| `time` | The same. A negative one, or one of 24 hours and more, makes a bad row |
| `datetime` | Timestamp without a zone |
| `timestamp` | Timestamp in UTC |
| `char`, `varchar`, `text`, `enum`, `set` | Text |
| `uuid` in MariaDB | UUID |
| `binary`, `varbinary`, `blob`, `bit(n)` | Binary |
| Geometries | Binary, as WKB with the longitude first |
| `vector`, `inet6` and all others | Text |

Dates without a month or a day, such as `0000-00-00`, make a [bad row](bad-rows.html), unless you set [`zero_dates`](#read-zero-dates).

## Types when writing

| Type | New column |
|---|---|
| True or false | `TINYINT(1)` |
| Whole numbers | `SMALLINT`, `INT`, `BIGINT` |
| Decimal | `DECIMAL`, in MySQL with at most 30 digits after the point |
| Exact numbers of any length | `DECIMAL(65,30)`. A longer value is refused |
| Text, binary | `LONGTEXT`, `LONGBLOB`, and `VARCHAR`, `VARBINARY` in a key |
| Time, timestamp | `TIME(6)`, `DATETIME(6)` |
| Timestamp in UTC | `DATETIME(6)` with the comment `UTC`, because `TIMESTAMP` ends in 2038 |
| UUID | `UUID` in MariaDB, `CHAR(36)` with the comment `UUID` in MySQL |
| JSON | `JSON`, or `LONGTEXT` with [`json_type`](#write-json-type) |

- **Read back with Elver,** columns with these comments have their type again.
- **Texts are `utf8mb4`,** and two of them are equal only if all their bytes are. `a`, `A` and `á` are three keys.
- **Dates and times** start with the year 1000. There is no `NaN` and no infinity.

## Keys

- **A merge creates the primary key** of a new table.
- **A text in a key** can have at most 768 characters, and less if the key has several columns.
- **A new table without a key** gets the hidden column `_elver_row`, which numbers the rows. `SELECT *` does not show it.
- **In MariaDB,** new tables without a key load faster with `innodb_autoinc_lock_mode = 2`.

## Speed

Large tables are read in several parts at once, by ranges of the first column of their primary key, if that is a number or text. Views, and tables without such a key, are read by one lane.

## Settings for the connection

They are the same for a source and a destination.

@settings mysql both

## Settings for reading

@settings mysql read

## Settings for writing

@settings mysql write
