title: Upgrade and uninstall
description: Move to a newer version of Elver, or remove it with everything it left behind.
kind: docs
lead: Replace the programs to upgrade. To uninstall, delete them, and what your pipelines left behind.
about: move to a newer version, or remove everything
---
## Upgrade

Get the new source, build it, and copy the programs over the old ones, as in [Install](install.html).

```sh title="In the directory elver"
git pull
(cd core && cargo build --release --locked)
for c in csv json parquet duckdb mysql postgres sqlite; do
  (cd connectors/$c && cargo build --release --locked)
done
```

- **Let running pipelines finish first.**
- **Upgrade the command and the connectors together.**
- **Run `elver plan`** on each pipeline before its first run. It shows what the new version would do, and moves nothing.

`elver --version` and `elver connectors` show what is installed.

## Remove the programs

```sh title="In your shell"
rm ~/.local/bin/elver ~/.local/bin/elver-connector-*
rm -rf "${CARGO_HOME:-$HOME/.cargo}/elver-duckdb"
```

The second line removes the DuckDB library that the build downloaded.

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

> **Remove the replication slot in Postgres first.** Postgres keeps its log for it, and that log grows until the disk is full.

```sql title="In the Postgres you followed"
SELECT slot_name, active FROM pg_replication_slots
WHERE starts_with(slot_name, 'elver_');

SELECT pg_drop_replication_slot('elver_...');
DROP PUBLICATION elver_...;
```

```sql title="In a database you loaded into"
DROP TABLE _etl_commits;
```

After that, a pipeline that runs again starts from the beginning.

## Start one table from the beginning

Load it once with `read: full` and `write: replace`. Nothing has to be deleted.
