title: Run it on a schedule
description: Run Elver from cron or any job runner, and notice when a run fails.
kind: docs
lead: Elver runs once and stops. Cron, or the job runner you already have, decides when. To load every few seconds, [keep it running](follow.html).
about: with cron or a job runner
---
## With cron

Cron starts with almost no environment, so load your variables first and use full paths.

```sh title="crontab -e"
0 * * * *  . /etc/elver.env && /usr/local/bin/elver run /srv/orders.yaml >> /var/log/elver.log 2>&1
```

```sh title="/etc/elver.env, readable only by its user"
export PG_URL='postgres://loader:password@db.example.com/shop'
```

Paths in the pipeline file start at the directory of that file, wherever Elver is run from.

## How often

| What it reads | How often |
|---|---|
| `full` | Leave enough time for the whole load. Once a night suits large tables |
| `cursor` | Every few minutes is fine. Add a full load now and then to remove deleted rows |
| `resume` with files | Every few minutes is fine |
| `resume` in Postgres | Often. Postgres keeps its log until Elver has read it, so long pauses need disk space there |
| `resume` in SQL Server | Often, and well within `CHANGE_RETENTION`. After a longer pause, the tables are copied again |
| `resume` in MySQL or MariaDB | Often, and well within the time the server keeps its binary log. After a longer pause, the tables are copied again |

## With Airflow

A `BashOperator` is enough. A failed run fails the task.

```python title="In a DAG"
BashOperator(
    task_id="load",
    bash_command="elver run /srv/orders.yaml --json",
    append_env=True,
)
```

## Notice a failure

The exit code says how a run ended. Let your job runner send an alert for anything but `0`.

| Code | Meaning |
|---|---|
| `0` | Success |
| `1` | Something failed |
| `2` | The file, a setting or the command line is wrong. Nothing was loaded |
| `130` | Cancelled |

`elver run orders.yaml --json` prints one JSON document with the rows of each table, and what failed and why.

If a source or destination is briefly out of reach, Elver tries again by itself, with longer and longer pauses, before it gives up.

## Two runs at once

A second run of the same pipeline is refused while the first one is still going. If this happens often, run it less often.

## In a container

[How to put an image together and run it](install.html#container-images).

- Send `SIGTERM` to stop. Elver ends in good order within about two seconds.
- Keep the directory `.elver` next to the pipeline file if you can. It holds the history that `elver status` shows. Without it, loads are still correct: the destination knows how far it is loaded.
- For files in a cloud, the container needs a login, or a role of its own. [Logins](cloud.html#logins).
- Give each pipeline a fixed `name`. That is how it finds its place.
