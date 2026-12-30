title: Programs
description: Load what a program prints, or hand rows to one, with run in Elver.
kind: docs
lead: Elver starts a program, and loads what it prints or gives it the rows.
about: run, env, timeout, scripts, APIs, exit codes
---
> **Not in version 0.1.0.** Until the next release, [build Elver and its connectors from source](install.html#build-from-source).

Set `run` in place of `path`. It works with every connector for files: Arrow, Avro, CSV, Excel, fixed-width and logfmt, JSON and Parquet. For fixed-width and logfmt, set `format`. It is a list of the program and its arguments, and no shell takes part unless you name one.

## Read from a program

The output is one table. It is called `output` unless you set `stream`.

```yaml title="load.yaml"
from: { json: { run: [./orders.sh], stream: orders } }
to:   { csv: { path: out } }
streams: [orders]
```

The program starts in the folder of the pipeline file. This one stands for anything that prints rows, such as a script that calls an API:

```sh title="orders.sh"
#!/bin/sh
echo '{"id": 1, "customer": "Ann", "total": 2.50}'
echo '{"id": 2, "customer": "Ben", "total": 40.00}'
echo '{"id": 3, "customer": "Cleo", "total": 7.25}'
```

```text title="elver run load.yaml"
Loaded 1 stream. 3 rows in 0.0 s, 69 rows/s

  stream  result  rows   time  rows/s  rejected
  orders  loaded     3  0.0 s     644         -
```

- **Nothing is read before the program has succeeded,** which means it ended with exit code 0.
- **The output is first kept in a temporary file,** so all settings work, and a retry reads the same again. That needs room for all of it. `TMPDIR` names another directory.
- **`read: resume` is refused.** There is no position to continue from. A cursor column works.

## Write to a program

The program gets all rows of one table as its standard input.

```yaml title="send.yaml"
from: { csv: { path: out/orders, stream: orders } }
to:   { csv: { run: [./load.sh], timeout: 10m } }
streams: [orders]
```

```sh title="load.sh"
#!/bin/sh
cat > inbox.csv
```

After `elver run send.yaml`, the file holds what the program was given:

```text title="inbox.csv"
id,customer,total
1,Ann,2.5
2,Ben,40.0
3,Cleo,7.25
```

- **The program starts when all rows are ready.** It never gets only some of them.
- **Exit code 0 is success,** whether it has read everything or not. What it prints is dropped.
- **`write` must be `replace`,** which is the default. What that does to earlier rows is up to the program.

## If it fails

A program that reads for you and fails loads nothing. Here `orders.sh` ends with exit code 1:

```text title="elver run load.yaml"
failed: source json: the program "./orders.sh" ended
    with exit code 1. It said:
the server did not answer
  destination changed: no, it was refused before any
    data moved
  next: look at the message and the connector's log,
    then run again
```

A program that gets the rows may have done part of its work. Elver cannot know, so it does not start it again by itself. This one is given a token and refuses it:

```yaml title="send.yaml"
from: { csv: { path: out/orders, stream: orders } }
to:
  csv:
    run: [./broken.sh]
    env: { TOKEN: "${TOKEN}" }
streams: [orders]
```

```sh title="broken.sh"
#!/bin/sh
echo "token $TOKEN was refused" >&2
exit 1
```

```text title="elver run send.yaml"
failed: orders: sink csv: the program "./broken.sh"
    ended with exit code 1. It said:
token *** was refused
  destination changed: unknown, the last commit got
    no answer, and this destination keeps no record
    of what was sent, so it is not tried again
  next: check what arrived before running again,
    because every run sends all rows
```

The message ends with what the program wrote to standard error. After a cancel or a timeout, the program and everything it has started are stopped.

## Settings

| Setting | Meaning |
|---|---|
| `run` | The program and its arguments. Write `$$` for a `$`, as everywhere in the pipeline file |
| `env` | Variables for the program, on top of those Elver has. Every value of three or more characters, except `true` and `false`, is secret: messages, logs and the run database show `***` in its place |
| `timeout` | How long it may take, like `90s`, `10m` or `2h`. No limit unless set |

## Limits

- **One program for a source, and one stream for a destination.**
- **No output** from a program that reads for you is an error.
- **A program that leaves something running** which keeps its output open fails the load after five seconds.
- **A secret that the program changes,** such as by encoding it, can still show in a message.
- **A program that leaves its process group,** as with `setsid`, is not stopped.
- **Refused when writing:** `errors`, `profile: large`, `partition_by`, `max_file_rows` and `max_file_size`.

## Other commands

| Command | What happens to the program |
|---|---|
| `elver check` | Never runs it. It only looks whether it is there |
| `elver plan` | Runs a program that reads, once. One that writes is not run |
| `elver preview` | Runs a program that reads, once. One that writes is not run |
| `elver run` | Runs it once. Only `run` starts a program that writes |

To use a pipe in your shell, see [Shell pipes](pipes.html).
