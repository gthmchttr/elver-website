title: Upgrade and uninstall
description: Move to a newer version of Elver, or remove it with everything it left behind.
kind: docs
lead: `elver upgrade` brings everything up to date. To uninstall, delete the programs, and what your pipelines left behind.
about: move to a newer version, or remove everything
---
## Upgrade

```sh title="In your shell"
elver upgrade              # Elver and every installed connector
elver upgrade postgres     # only this connector
```

- **Everything is downloaded and checked first.** If anything goes wrong, nothing is changed.
- **Elver only moves to a version that every installed connector works with,** and says which connector holds a newer one back.
- **Let running pipelines finish first.**
- **Run `elver plan`** on each pipeline before its first run. It shows what the new version would do, and moves nothing.

`elver --version` and `elver connectors` show what is installed. To go back to an earlier version of a connector, name it: `elver install postgres@0.1.0`.

### If you built it from source

Get the new source, build it, and copy the programs over the old ones, as in [Install](install.html#build-from-source).

```sh title="In the directory elver"
git pull
(cd core && cargo build --release --locked)
for c in arrow avro clickhouse csv delta excel iceberg json kafka lines parquet duckdb mysql postgres \
  sqlite sqlserver frankfurter nager openholidays \
  open-meteo nws rest; do
  (cd connectors/$c && cargo build --release --locked)
done
```

### If you use containers

Build your image again with the newer tags. A tag such as `0.2` always means the newest `0.2` version.

```sh title="In the folder with the Dockerfile"
docker build --pull -t my-elver .
```

## Remove the programs

One connector:

```sh title="In your shell"
rm ~/.local/bin/elver-connector-postgres
```

All of them, and Elver:

```sh title="In your shell"
rm ~/.local/bin/elver ~/.local/bin/elver-connector-*
```

If you built the DuckDB connector from source, this removes the library that the build downloaded:

```sh title="In your shell"
rm -rf "${CARGO_HOME:-$HOME/.cargo}/elver-duckdb"
```

## Remove what pipelines left

Your data stays. These are the records Elver keeps next to it:

| Where | What | What it is for |
|---|---|---|
| Next to a pipeline file | The folder `.elver` | The history that `elver status` shows |
| Databases you loaded into | The table `_etl_commits` in each schema | How far each table is loaded |
| MySQL you loaded into | The table `_etl_pending` | Which commits are not confirmed yet |
| Folders and buckets you loaded into | The folder `.elver` | How far each table is loaded |
| SQLite files you loaded into | `<file>-elver-lock` | Lets one load at a time write |
| Postgres that you followed | A replication slot and a publication | The place in the change log |

CDC in MySQL, MariaDB or SQL Server leaves nothing on the server: none of them keeps a place for Elver. In SQL Server, [change tracking](sqlserver.html#cdc) stays on until you turn it off.

> **Remove the replication slot in Postgres first.** Postgres keeps its log for it, and that log grows until the disk is full.

Find the slot, then remove it and its publication:

```sql title="In the Postgres you followed"
SELECT slot_name, active FROM pg_replication_slots
WHERE starts_with(slot_name, 'elver_');

SELECT pg_drop_replication_slot('elver_...');
DROP PUBLICATION elver_...;
```

This makes a database forget how far its tables are loaded:

```sql title="In a database you loaded into"
DROP TABLE _etl_commits;
```

After that, a pipeline that runs again starts from the beginning.

## Start one table from the beginning

Load it once with `read: full` and `write: replace`. Nothing has to be deleted.
