title: SQL Server
description: Read from and write to Microsoft SQL Server with Elver: change data capture, rights, logging in, locks, types and every setting.
kind: docs
lead: Reads from and writes to SQL Server 2017 and newer, with CDC through Change Tracking.
about: MSSQL; CDC, change data capture, Change Tracking, snapshot isolation, rights, locks, types
---
## Settings at a glance

Each name leads to what it does, what it accepts and an example.

@glance sqlserver

## What it can do

@support sqlserver

It is tested with SQL Server 2019, 2022 and 2025 on Linux. Servers older than 2017 are refused. Azure SQL is not tested.

## Before the first load

Elver reads all rows as they were at one moment, while others go on writing. The database has to allow that, once:

```sql title="As an administrator"
ALTER DATABASE shop SET ALLOW_SNAPSHOT_ISOLATION ON;
```

Without it, a load stops and says so. [`consistency`](#read-consistency) offers two other ways. A database that you load into needs it only for `elver errors`, which reads the saved [bad rows](bad-rows.html) from it.

## Connect

Give one address, or one setting for each part. A separate setting wins over the same part of the address.

```yaml part
from:
  sqlserver:
    host: db.example.com
    database: shop
    user: loader
    password: ${MSSQL_PASSWORD}
    sslmode: verify-full
```

- **Only `verify-full` is safe** on a network you do not trust. The default, `prefer`, encrypts if the server offers it, but does not check who the server is.
- **A certificate that the server made itself** passes only with `prefer` or `require`.
- **The login is always encrypted,** also with `sslmode: disable`.
- **Several hosts** in the address are tried in order.
- **A named instance** is found with [`instance`](#both-instance).

## Logging in

Give a user and a password of a login of SQL Server, or an [`access_token`](#both-access-token) of Microsoft Entra ID.

- **Windows logins** (Kerberos, NTLM) are not supported.
- **Connections that have to use TDS 8.0** (`Encrypt=Strict`) are not supported.

## Rights

Give Elver a login of its own, with only these rights.

```sql title="To read"
CREATE LOGIN loader WITH PASSWORD = '...';
-- In the database
CREATE USER loader FOR LOGIN loader;
GRANT SELECT ON SCHEMA::dbo TO loader;
```

```sql title="To write"
GRANT CREATE TABLE TO loader;
GRANT SELECT, INSERT, UPDATE, DELETE, ALTER
  ON SCHEMA::dbo TO loader;
```

These are enough for every way of writing. For the fastest `replace` of a table that exists, the user also needs `CONTROL` on the table and `SELECT` on `sys.sql_expression_dependencies`.

For CDC, the user also needs `VIEW CHANGE TRACKING` on each table: [what the server needs](#what-the-server-needs).

A column that is masked for the user is refused, because the values read would not be the real ones. `GRANT UNMASK` to the user, or leave the column out. Columns with Always Encrypted are refused too.

## CDC

Elver reads changes through Change Tracking of SQL Server, as CDC (change data capture). It is part of all editions. With `read: resume`, the first run copies the tables, and each later one reads what was inserted, updated and deleted since.

```yaml part
settings: { read: resume, write: merge, together: true }
```

`elver check` and `elver plan` say what is missing before anything is loaded.

### What the server needs

- **Snapshot isolation,** as [before the first load](#before-the-first-load).
- **Change tracking on the database,** which also says for how long changes are kept.
- **Change tracking on each table.**
- **A primary key on each table.** Views and tables in memory are not followed.

```sql title="As an administrator"
ALTER DATABASE shop SET CHANGE_TRACKING = ON
  (CHANGE_RETENTION = 7 DAYS, AUTO_CLEANUP = ON);
ALTER TABLE dbo.orders ENABLE CHANGE_TRACKING;
GRANT VIEW CHANGE TRACKING ON dbo.orders TO loader;
```

### What a change holds

SQL Server remembers which rows changed, not every value they had. Several changes of one row between two runs arrive as one, with the row as it is then. The destination is the same as the source either way. A history with `write: append` lacks the values in between.

### How long changes are kept

The server forgets changes after `CHANGE_RETENTION`, whether Elver has read them or not. If more time than that passes between two runs, everything must be read again. Give it several days, here seven.

**With `together: true`,** each commit holds whole transactions. Use it for tables that belong together.

## When a table is copied again

Some changes cannot be followed. Elver notices them, stops and says why. The table then has to be loaded from the beginning.

- `TRUNCATE TABLE`
- A table that was dropped, renamed or made again, or whose change tracking was off for a while
- A new column with values in rows that did not change, a renamed column, or a new type that may convert values. Wider types are followed, such as `int` to `bigint` or a longer `varchar`
- A database that was restored or replaced
- Changes that the server has forgotten

**A history starts over with that,** if you load with `write: append`. Rename the old table first to keep it. Rows deleted before the new copy have no delete mark in the new table.

New columns that are empty, dropped columns and indexes are followed.

## More about CDC

- **With chosen [`columns`](pipeline-file.html#columns),** the columns of the primary key have to be among them.
- **`where` is refused,** because a row that an update moves out of it would stay in the destination.
- **`consistency: none`** is refused. `lock` works.
- **Change Data Capture of SQL Server** is not used. It needs a job on the server and more rights.

## New and changed rows with a cursor

Without change tracking, Elver finds new and changed rows with a cursor: a column that grows with every new or changed row, such as `updated_at`. Each run reads the rows above the highest value so far.

```yaml part
settings: { read: { cursor: updated_at }, write: merge }
```

- **A cursor can be** a whole number, a decimal, a date, a time with a date, or text, compared by code points.
- **An index on the column** makes each run faster.
- **Deleted rows** are not noticed. Load everything now and then with `read: full` and `write: replace`.
- [What a cursor cannot see](connectors.html#read-cursor)

## Databases and names

- **A table without a schema** is in `dbo`. `crm.people` is the table `people` of the schema `crm`.
- **A load works in one database,** the one in the address.

## Locks and other programs

- **Reading:** others can read and write the table. Altering or emptying it during a load makes the load fail.
- **For a few milliseconds at the start,** writers wait, so that all connections of a large read begin at one moment. A long transaction of another program leaves one connection to read with.
- **One load at a time** writes a table. A second one waits, also from another machine.
- **With `READ_COMMITTED_SNAPSHOT`,** others read the old rows until the load commits. Without it, they wait.
- **Proxies** that hand each transaction to another connection do not work.

## How rows arrive

- **Rows go to a staging table** next to the target first. One transaction then changes the tables, saves the position and writes the receipt.
- **`replace` gives the table all its new rows in one step,** and readers see the old ones or the new ones. This works if it has no indexes, keys, triggers, defaults, checks, grants, descriptions, compression or change tracking, and the same columns. Otherwise it is emptied and filled again in the same transaction, which is slower.
- **A replace is refused** if a foreign key would delete or change rows of other tables. Use `merge`.
- **A value that does not fit your own column** makes the load fail. It is never rounded or cut.
- **A commit waits for the disk,** also in a database set to `DELAYED_DURABILITY = FORCED`.
- **`IDENTITY` columns and columns with defaults** can be left out or filled.

## Types when reading

| In SQL Server | Read as |
|---|---|
| `bit` | True or false |
| `tinyint`, `smallint`, `int`, `bigint` | A whole number of 16, 16, 32 and 64 bits |
| `decimal`, `numeric` | Decimal |
| `money`, `smallmoney` | Decimal of 19 and 10 digits, 4 after the point |
| `real`, `float`, `date` | The same |
| `time` | Time, to the microsecond |
| `datetime2`, `datetime`, `smalldatetime` | Timestamp without a zone |
| `datetimeoffset` | Timestamp in UTC |
| `char`, `varchar`, `nchar`, `nvarchar`, `text`, `ntext`, `xml` | Text, or JSON where a check with `ISJSON` says so |
| `json` | JSON |
| `binary`, `varbinary`, `image`, `rowversion` | Binary |
| `uniqueidentifier` | UUID |
| `geometry`, `geography` | Binary, as WKB without the reference system |
| `hierarchyid`, `sql_variant`, `vector` and all others | Text |

The server keeps a seventh digit after the point of a time. It is cut, and `elver plan` names such columns. Read them with [`types`](#read-types) as `text` to keep it. Text that is not valid UTF-16 makes a [bad row](bad-rows.html).

## Types when writing

| Type | New column |
|---|---|
| True or false | `bit` |
| Whole numbers | `smallint`, `int`, `bigint` |
| Decimal | `decimal` |
| Exact numbers of any length | `varchar(max)` |
| Floating point | `real`, `float` |
| Text, JSON | `nvarchar(max)`, and `nvarchar` of a length in a key |
| Binary | `varbinary(max)`, and `varbinary` of a length in a key |
| Date, time | `date`, `time(7)` |
| Timestamp, timestamp in UTC | `datetime2(6)`, `datetimeoffset(7)` |
| UUID | `uniqueidentifier` |

- **Read back with Elver,** JSON and exact decimals have their type again. Elver notes it in the property `elver_type` of the column.
- **Dates and times** go from year 1 to 9999. There is no `NaN` and no infinity.

## Keys

- **A merge creates the primary key** of a new table.
- **A text in a key** can have at most 850 characters, and tells upper case from lower case in a new table.
- **The server ignores trailing spaces** in a key, and case or accents where the column says so. A merge of two such keys fails.

## Speed

Large tables are read in several parts at once, by ranges of the first column of an index. Views and tables without an index are read by one lane.

@speed sqlserver

[How it was measured](speed.html).

## Settings for the connection

They are the same for a source and a destination.

@settings sqlserver both

## Settings for reading

@settings sqlserver read

## Settings for writing

@settings sqlserver write

## With other connectors

{{routes}}
