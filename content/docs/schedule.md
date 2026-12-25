title: Run it on a schedule
description: Run Elver from cron or any job runner, and notice when a run fails.
kind: docs
lead: Elver runs once and stops. Cron, or the job runner you already have, decides when.
about: with cron or a job runner
---
## With cron

Cron starts with almost no environment, so use full paths.

@when either=postgres
Load your variables first.

@when either=postgres
```sh title="crontab -e"
0 * * * *  . /etc/elver.env && /usr/local/bin/elver run /srv/{{file}} >> /var/log/elver.log 2>&1
```

@when from=csv,json,sqlite,duckdb to=csv,json,sqlite,duckdb
```sh title="crontab -e"
0 * * * *  /usr/local/bin/elver run /srv/{{file}} >> /var/log/elver.log 2>&1
```

@when either=postgres
```sh title="/etc/elver.env, readable only by its user"
export PG_URL='postgres://loader:password@db.example.com/shop'
```

Paths in the pipeline file start at the directory of that file, wherever Elver is run from.

## How often

@when scenario=all,whole,one,keep,columns,large,skip
Every run reads everything, so leave enough time between two runs. Once a night suits large tables.

@when scenario=changed,new
Each run loads little, so it can run every few minutes. Add a full load now and then to remove deleted rows.

@when scenario=files,update
Each run loads only new files, so it can run every few minutes.

@when scenario=follow,history
Run it often, every few minutes if you like. Postgres keeps its log until Elver has read it, so long pauses need disk space there.

## With Airflow

A `BashOperator` is enough. A failed run fails the task.

```python title="In a DAG"
BashOperator(
    task_id="load",
    bash_command="elver run /srv/{{file}} --json",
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

`elver run {{file}} --json` prints one JSON document with the rows of each table, and what failed and why.

## Two runs at once

A second run of the same pipeline is refused while the first one is still going. If this happens often, run it less often.

If a source or destination is briefly out of reach, Elver tries again by itself, with longer and longer pauses, before it gives up.

## In a container

- Send `SIGTERM` to stop. Elver ends in good order within about two seconds.
- Keep the directory `.elver` next to the pipeline file if you can. It holds the history that `elver status` shows. Without it, loads are still correct: the destination knows how far it is loaded.
- Give each pipeline a fixed `name`. That is how it finds its place.
