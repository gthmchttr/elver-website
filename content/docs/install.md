title: Install
description: Build the elver command and its connectors from source on Linux.
kind: docs
lead: Elver is one command, `elver`, and one small program for each connector. You build them from source, on Linux.
about: the command and its connectors
---
## What you need

- [Rust](https://www.rust-lang.org/tools/install) 1.89 or newer
- Git, `curl`, `tar`, and a C and C++ compiler
- An internet connection: the DuckDB connector downloads the official DuckDB library while it builds

## Build it

Get the source and build the command:

```sh title="In your shell"
git clone https://github.com/gthmchttr/elver
cd elver
(cd core && cargo build --release --locked)
```

Then build the connectors you want. For {{from}} to {{to}}:

```sh title="In your shell"
for c in {{source}} {{target}}; do
  (cd connectors/$c && cargo build --release --locked)
done
```



## Put it in one place

Copy the programs to a directory in your `PATH`, such as `~/.local/bin`:

```sh title="In your shell"
mkdir -p ~/.local/bin
cp core/target/release/elver ~/.local/bin/
cp connectors/{{source}}/target/release/elver-connector-{{source}} ~/.local/bin/
cp connectors/{{target}}/target/release/elver-connector-{{target}} ~/.local/bin/
elver --version
```

Elver looks for connectors next to itself, then in the directory that `ELVER_CONNECTORS` names, then in your `PATH`.

## All five connectors

This builds every connector and puts them in the same place.

```sh title="In your shell"
for c in csv json duckdb postgres sqlite; do
  (cd connectors/$c && cargo build --release --locked)
  cp connectors/$c/target/release/elver-connector-$c ~/.local/bin/
done
```

## Next

[Write your first pipeline](first-pipeline.html).
