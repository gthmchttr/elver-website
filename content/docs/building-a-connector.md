title: Build a connector
description: How an Elver connector is put together, and the rules that keep its loads correct.
kind: docs
lead: A connector is a small program written in Rust. The SDK handles the conversation with Elver, the data channels, cancelling and row counts. Your code reads, stages and commits.
about: with the SDK
---
Two files in the [repository](https://github.com/gthmchttr/elver) are the best companions to this page. `core/sdk/src/traits.rs` is the contract. `core/testkit/src/bin/elver-connector-ledger.rs` is a small working connector that uses nearly all of it.

## The pieces

| Trait | What it does |
|---|---|
| `Connector` | Names the connector, describes its settings and limits, and creates the source and the sink |
| `Source` | Checks the connection, lists streams, opens a view of them |
| `Snapshot` | One consistent view: splits a stream into partitions and reads them |
| `Sink` | Checks the connection and locks the targets |
| `Target` | The locked targets: prepares them, stages rows and commits |
| `StageWriter` | Stages the rows of one partition |

The program passes the connector to `serve`, which does the rest:

```rust
fn main() -> std::process::ExitCode {
    elver_sdk::serve(MyConnector)
}
```

## Ground rules

1. **One project per system,** in `connectors/<name>/`, with its own `Cargo.lock`. It builds one program, `elver-connector-<name>`, that is both source and sink.
2. **Support every feature.** If the system makes one impossible, declare a limit, with a reason a user understands. Being hard, slow or unfinished is not a reason.
3. **Describe every setting** with a type, one line of help, and a default where a sensible one exists. Mark passwords, tokens and addresses that contain them as secret. Give numbers their limits. Mark what belongs to the connection as `shared()`: all other settings can be set for one stream.
4. **Say what the system calls its tables.** `default_namespace` is the schema meant where none is given, such as `public`. A sink without schemas sets `flat`.
5. **Never write to standard output.** It carries the protocol. Log to standard error, without secrets or row contents.

Settings and limits are part of the connector's capabilities:

```rust
fn capabilities(&self) -> Capabilities {
    Capabilities {
        source_settings: vec![
            Setting::required("host", SettingKind::Text, "Server to connect to"),
            Setting::required("password", SettingKind::Text, "Login password")
                .secret(),
            Setting::optional("port", SettingKind::Int, "Server port")
                .default(5432),
        ],
        ..Capabilities::default()
    }
    .limit(Feature::Merge, "files have no keys")
}
```

The SDK checks what the user wrote against this description, fills in the defaults and keeps secrets out of error messages.

## What is already there

| For | Use |
|---|---|
| A database server | `server::System` for the address, the login and encryption |
| Reading a SQL database | `sql::Where` for the setting `where`, `sql::Cursor`, and `sql::cuts` to split a table |
| Writing to a SQL database | `sql::SqlTarget` for staging, merging and receipts. You write a `sql::Dialect` |
| Files | The crate `elver-files`: finding, folders for values, splitting, commits, and files in a cloud |
| Tests | `elver-testkit`: the suite that decides whether a connector is correct |

`tools/new-connector.sh` starts a new one.

## The source

- `open` fixes one consistent view of all requested streams. Every partition reads from it.
- Partitions do not overlap, cover everything requested, and are safe to read at the same time.
- `read` returns `Ok` only if every row was sent or rejected. It never skips a row silently.
- For changes, send complete rows, with one sequence per stream where higher means later. A changed key is a delete plus an upsert.
- If a position is no longer available, fail with `PositionLost`. Never continue from the nearest one.
- `acknowledge` may be repeated or late, and may carry an older position.

## The sink

- `lock` is exclusive and is freed when the process dies. It clears staging left by dead runs.
- Nothing staged is visible to readers before `commit`.
- `commit` applies the data, state and receipts of all targets in one atomic step, and counts the staged rows inside it.
- If the connection drops during `commit`, return `CommitUnknown`. Any other error promises that nothing changed.

## Errors

The class of an error decides what happens next.

| Class | Use it when | What follows |
|---|---|---|
| `Transient` | The network failed, or a lock timed out | It is tried again |
| `BadData` | The data broke a rule | The run stops |
| `Config` | A setting is wrong | The run stops |
| `Schema` | The columns do not fit | The run stops |
| `PositionLost` | The source cannot continue from the saved position | Only a full reload helps |
| `CommitUnknown` | A commit may or may not have happened | The receipt is looked up |

Say what failed and what the user can do about it.

## Speed

- Use the bulk path of the system, such as `COPY` or an appender, and not one statement per row.
- Build Arrow batches of about 8,000 to 64,000 rows straight from the source format.
- Register `Cancel::on_cancel` for every native call that blocks.
- Measure time, processor use and peak memory against the system's own loader.

## When it is done

Every feature without a declared limit passes the testkit, including crashes at every step.
