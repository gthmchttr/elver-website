title: Keep loading
description: Let Elver stay and load what is new every few seconds, with elver run --follow.
kind: docs
lead: With `--follow`, Elver stays and loads what is new every few seconds, until you stop it.
about: load what is new every few seconds
---
## An example

This adds new orders as they come in.

```yaml title="orders.yaml"
from: { sqlite: { path: shop.db } }
to: { duckdb: { path: warehouse.duckdb } }
streams:
  - orders: { read: { cursor: id }, write: append }
```

```text title="In your shell"
$ elver run orders.yaml --follow
connecting to sqlite and duckdb
following orders
1,200 rows in 0.1 s: orders 1,200
5 rows in 0.2 s: orders 5
```

`--follow` is not in version 0.1.0: [build from source](install.html#build-from-source).

## How it works

Elver loads in rounds. Each round is a run like any other, with the same commits. If Elver is killed at any moment, start it again: no row is lost or doubled.

- **Every table must be able to go on,** with [`read: resume`](loading.html) or a cursor. A full read is refused, and so are `path: "-"` and [programs](programs.html).
- **CDC works the same way:** with `read: resume` on a database, inserts, updates and deletes arrive every few seconds.
- **New columns** are taken up by the next round, and so are new tables with `streams: all`.
- **Between rounds,** no table is locked and no transaction stays open.

## How often

`--every` is the least time from the start of one round to the start of the next. It is `10s` unless you say otherwise, such as `1s`, `5m` or `1h`. If there is more to load, the next round begins at once.

| Destination | Suggested |
|---|---|
| Databases and Kafka | `10s` |
| Folders of files | `5m` or more. Each round with new rows adds files |
| Delta Lake | `5m` or more. Each round with new rows adds a version |
| Iceberg | `5m` or more. Each round with new rows adds a snapshot |

With a cursor and `write: merge`, rows that arrive late, with a value that was already loaded, can take up to 5 minutes.

## When something fails

- **Trouble that may pass,** such as a lost connection or a server that restarts, is waited for. Elver tries again after 1 second, then after longer pauses of up to a minute, for as long as it takes. Other tables go on meanwhile.
- **Anything else ends it,** such as a wrong setting or too many bad rows. The other tables finish their round first. The exit code is `1`, or `2` if the round could not be planned.

## Stop it

Ctrl-C and `SIGTERM` stop it in good order, with exit code `0`. The next start carries on from there.

## Keep it running

Let Docker start it again if it ever ends with a failure:

```sh title="In your shell"
docker run -d --restart on-failure --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" -e PG_URL my-elver run orders.yaml --follow
```

[How to put the image together](install.html#container-images).

## See how far it is

`elver status orders.yaml` shows when it last looked, what is in the way, and the rounds that loaded something.

```text title="In your shell"
$ elver status orders.yaml
orders: following, last looked just now

  stream  last loaded  holds
  orders  just now     up to id 1205

  run (UTC)            result      rows   time  rejected
  2026-12-30 08:29:55  following      0      -         0
  2026-12-30 08:29:49  succeeded      5  6.0 s         0
  2026-12-30 08:29:49  succeeded  1,200  0.2 s         0
```

`--json` prints one line for each round that loaded something.
