title: Install
description: Build the elver command and its connectors from source on Linux and macOS.
kind: docs
lead: Elver is one command, `elver`, and one small program for each connector. You build them from source, on Linux or macOS.
about: the command and its connectors
---
## What you need

- Linux with glibc, which Alpine does not have, or macOS 11 or newer. On x86-64 or ARM64
- [Rust](https://www.rust-lang.org/tools/install) 1.89 or newer
- Git, `curl`, `tar`, and a C and C++ compiler. On a Mac, `xcode-select --install` brings them
- An internet connection: the DuckDB connector downloads the official DuckDB library while it builds

## Build it

This builds the command and all seven connectors. Leave out the ones you do not need.

```sh title="In your shell"
git clone https://github.com/gthmchttr/elver
cd elver
(cd core && cargo build --release --locked)
for c in csv json parquet duckdb mysql postgres sqlite; do
  (cd connectors/$c && cargo build --release --locked)
done
```

## Put it in one place

Copy the programs to a directory in your `PATH`, such as `~/.local/bin`:

```sh title="In your shell"
mkdir -p ~/.local/bin
cp core/target/release/elver ~/.local/bin/
cp connectors/*/target/release/elver-connector-{csv,json,parquet,duckdb,mysql,postgres,sqlite} ~/.local/bin/
```

Elver looks for connectors next to itself, then in the directory that `ELVER_CONNECTORS` names, then in your `PATH`.

If your shell does not find `elver` then, add the directory to your `PATH`:

```sh title="At the end of ~/.zshrc or ~/.bashrc"
export PATH="$HOME/.local/bin:$PATH"
```

## See that it works

`elver connectors` lists what is installed, and what each connector can do.

@output connectors

## Next

[Pick a source and a destination](index.html), and copy the example.
