title: MySQL
description: Read from and write to MySQL and MariaDB with Elver: change data capture, rights, logging in, locks, types and every setting.
kind: docs
lead: Reads from and writes to MySQL 8.0 and newer, and MariaDB 10.11 and newer, and follows changes through their binary log.
about: also MariaDB; CDC, change data capture, binary log, binlog, rights, locks, types
---
## Settings at a glance

Each name leads to what it does, what it accepts and an example.

@glance mysql

## What it can do

@support mysql

It is tested with MySQL 8.4 and 9.7, and with MariaDB 10.11, 11.4, 11.8 and 12.3. MariaDB uses the same connector, `mysql`.

## CDC

Elver reads changes from the binary log of the server, as CDC (change data capture). With `read: resume`, the first run copies the tables, and each later one reads what was inserted, updated and deleted since. Transactions stay whole and in order.

```yaml part
settings: { read: resume, write: merge, together: true }
```

`elver check` and `elver plan` say what is missing before anything is loaded, and how long the server keeps its log.

### What the server needs

- **The binary log, with whole rows:** `log_bin`, `binlog_format = ROW` and `binlog_row_image = FULL`.
- **MySQL** has all of that unless somebody changed it.
- **MariaDB** writes no log by default. Set `log_bin` and `binlog_format = ROW` in its settings, and restart it.
- **Managed services** have settings for it, and some need backups to be on.

```ini title="In the settings file of MariaDB"
[mariadb]
log_bin
binlog_format = ROW
```

### Rights to grant

```sql title="As an administrator"
GRANT REPLICATION SLAVE, REPLICATION CLIENT ON *.* TO loader;
GRANT SELECT, LOCK TABLES ON shop.* TO loader;
```

The first run cannot do without `LOCK TABLES`: it locks the tables against writers for a moment, and waits for the transactions that are open when it starts.

### A key on each table

Each table needs a primary key, or a unique index on columns that are `NOT NULL`. A change of the key arrives as a delete and an insert.

### How long the log is kept

The server does not know who still needs its log, and deletes it after `binlog_expire_logs_seconds`. If more time than that passes between two runs, everything must be read again. Set it to several days, here seven:

```sql title="As an administrator"
-- In MariaDB: SET GLOBAL, and also in its settings file
SET PERSIST binlog_expire_logs_seconds = 604800;
```

**Use `together: true` for several tables.** Otherwise the server reads its log once for each.

## When a table is copied again

Some changes leave no trace in the log. Elver notices them, stops and says why. The table then has to be loaded from the beginning.

- `TRUNCATE`, also of a partition
- A table that was dropped, renamed or made again
- A new column with a default, or a generated one. Add it without a default instead
- A renamed column, another key, or a new type that may convert values. Wider types are followed, such as `INT` to `BIGINT` or a longer `VARCHAR`
- A session that wrote something else to the log than whole rows (`binlog_format`, `binlog_row_image`), or changed columns without writing it there (`sql_log_bin = 0`)
- A log that is gone, was reset or lost its end, and a server restored from a backup

**A history starts over with that,** if you load with `write: append`. Rename the old table first to keep it. Rows deleted before the new copy have no delete mark in the new table.

New columns that allow `NULL`, dropped and moved columns, indexes and partitions are followed.

> **Rows that an administrator changes with `sql_log_bin = 0` are missed,** because the log does not know of them.

## Another server takes over

A place in the log is good for one server only. Elver goes on with another one, such as a replica that was promoted, if the servers have global transaction ids.

- **In MySQL,** set `gtid_mode = ON`. MariaDB always has them.
- **The other server writes what it gets into its own log:** `log_replica_updates`, which MariaDB calls `log_slave_updates` and has off by default.
- **If it lacks transactions** that were read already, the run fails and can be tried again.

## More about CDC

- **`where` is refused,** because a row that an update moves out of it would stay in the destination.
- **Views are not followed.**
- **Tables whose rows a foreign key deletes or updates,** with `ON DELETE CASCADE` or `SET NULL`, are followed from MySQL 9.6 on, which writes these changes to the log. Before that, and in MariaDB, they are not.
- **A MariaDB server that keeps its log in InnoDB** (`binlog_storage_engine`) is not followed.
- **Tables of MariaDB versioned by transaction numbers** are refused. A change of such a table in the log means that the places of all tables are lost.
- **Changes are kept in the temporary folder,** `TMPDIR`, while a run reads them. With `profile: large` they come in parts. One transaction is never split.
- **Transactions prepared with `XA PREPARE`** count from the moment they are committed. MySQL 8.0 may forget one when it dies, and then every run reads the log from there again. `GRANT XA_RECOVER_ADMIN` lets Elver see that such transactions are gone.
- **Values that only the server can print,** such as floats read as `text`, `vector`, and text in character sets other than `utf8mb4`, `latin1` and `ascii`, are sent back to it in queries.

## New and changed rows with a cursor

Without the binary log, Elver finds new and changed rows with a cursor: a column that grows with every new or changed row, such as `updated_at`. Each run reads the rows above the highest value so far.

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

For CDC, the user needs two more rights: [rights to grant](#rights-to-grant).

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
-- In MariaDB: SET GLOBAL, and local_infile=ON in its file
SET PERSIST local_infile = ON;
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

@speed mysql

[How it was measured](speed.html).

## Settings for the connection

They are the same for a source and a destination.

@settings mysql both

## Settings for reading

@settings mysql read

## Settings for writing

@settings mysql write

## With other connectors

{{routes}}
