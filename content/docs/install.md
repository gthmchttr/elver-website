title: Install
description: Install Elver on Linux or macOS from a release, build it from source, or use the container images.
kind: docs
lead: Elver is one command, `elver`, and one small program for each connector. [Download them](#download-a-release) ready to run, [build them from source](#build-from-source), or use a [container image](#container-images).
about: from a release, from source, or as a container
---
## Download a release

The installer needs no administrator. Name the connectors you want, for example the ones for CSV and DuckDB:

```sh title="In your shell"
curl -fsSLO \
  https://github.com/gthmchttr/elver/releases/latest/download/install.sh
sh install.sh csv duckdb
```

- **Files:** `arrow`, `avro`, `csv`, `excel`, `json`, `lines` (fixed-width and logfmt) and `parquet`
- **Tables of a data lake:** `delta` and `iceberg`
- **Databases and streams:** `clickhouse`, `duckdb`, `kafka`, `mysql` (also for MariaDB), `postgres`, `sqlite` and `sqlserver`
- **[Web APIs](connectors.html#web-apis):** `frankfurter`, `nager`, `openholidays`, `open-meteo`, `nws` and `rest`
- **Beta:** `iceberg` and `rest`. They install like all others, and their pages say what is not tested yet.
- **Everything goes to `~/.local/bin`.** Another place: `sh install.sh --dir /opt/elver csv duckdb`
- **A certain version:** `sh install.sh --version 0.2.1 csv@0.1.1`
- **It compares every download** with the checksums of the release. If one differs, nothing is installed.

If your shell does not find `elver` then, add the directory to your `PATH`:

```sh title="At the end of ~/.zshrc or ~/.bashrc"
export PATH="$HOME/.local/bin:$PATH"
```

### Where it runs

- **Linux** on x86-64 and ARM64, with glibc 2.28 or newer: Debian 10, Ubuntu 20.04, RHEL, Alma and Rocky 8, Amazon Linux 2023, and later. Not Alpine, which has no glibc.
- **macOS 11** or newer, on Apple silicon and Intel.

### More connectors

Elver installs them itself, next to `elver`:

```sh title="In your shell"
elver install postgres          # one more connector
elver install postgres@0.1.1    # a certain version
elver upgrade                   # Elver and all its connectors
```

To remove one, delete its program: `rm ~/.local/bin/elver-connector-postgres`. [Upgrade and uninstall](upgrade.html).

### By hand

Each program is an archive on the [releases page](https://github.com/gthmchttr/elver/releases), with a file `SHA256SUMS` next to it. This checks the archive, and that the workflow of the project built it:

```sh title="In the folder with the downloads"
sha256sum --check --ignore-missing SHA256SUMS
gh attestation verify --repo gthmchttr/elver \
  elver-0.2.1-x86_64-unknown-linux-gnu.tar.gz
```

On a Mac, use `shasum -a 256 --check --ignore-missing SHA256SUMS`. The second line needs the [GitHub command line tool](https://cli.github.com).

- **Unpack it,** and copy the program to a directory in your `PATH`. Put connectors into the same directory.
- **On a Mac, a browser marks what it downloads,** and macOS then refuses to start the program, because it is not signed by a known developer. Remove the mark after you have checked the archive: `xattr -d com.apple.quarantine elver`. What the installer and `elver install` download has no such mark.
- **On a Mac that an employer manages,** a rule can forbid programs that Apple has not approved.

## Build from source

You need:

- Linux with glibc, or macOS 11 or newer
- [Rust](https://www.rust-lang.org/tools/install) 1.89 or newer
- Git, `curl`, `tar`, and a C and C++ compiler. On a Mac, `xcode-select --install` brings them
- For the Kafka connector also CMake and Perl
- An internet connection: the DuckDB connector downloads the official DuckDB library while it builds

This builds the command and all twenty-two connectors. Leave out the ones you do not need.

```sh title="In your shell"
git clone https://github.com/gthmchttr/elver
cd elver
(cd core && cargo build --release --locked)
for c in arrow avro clickhouse csv delta excel iceberg json kafka lines parquet duckdb mysql postgres \
  sqlite sqlserver frankfurter nager openholidays \
  open-meteo nws rest; do
  (cd connectors/$c && cargo build --release --locked)
done
```

Copy the programs to a directory in your `PATH`:

```sh title="In the directory elver"
mkdir -p ~/.local/bin
cp core/target/release/elver ~/.local/bin/
cp connectors/*/target/release/elver-connector-{arrow,avro,clickhouse,delta,excel,iceberg,kafka,lines} \
  ~/.local/bin/
cp connectors/*/target/release/elver-connector-{csv,json,parquet,duckdb} \
  ~/.local/bin/
cp connectors/*/target/release/elver-connector-{mysql,postgres} \
  ~/.local/bin/
cp connectors/*/target/release/elver-connector-{sqlite,sqlserver} \
  ~/.local/bin/
cp connectors/*/target/release/elver-connector-{frankfurter,nager,openholidays} \
  ~/.local/bin/
cp connectors/*/target/release/elver-connector-{open-meteo,nws,rest} \
  ~/.local/bin/
```

## See that it works

`elver connectors` lists what is installed, and what each connector can do.

@output connectors

Elver looks for connectors next to itself, then in the directory that `ELVER_CONNECTORS` names, then in your `PATH`.

## Container images

All images are at `ghcr.io/gthmchttr/elver`, for x86-64 and ARM64. One holds the command, and each connector has one of its own:

| Tag | What is in it |
|---|---|
| `0.2.1`, `0.2`, `latest` | Elver |
| `csv-0.1.1`, `csv-0.1`, `csv` | The connector for CSV, and the same for every other connector |

Put together an image with what your pipelines need:

```sh title="Dockerfile"
FROM ghcr.io/gthmchttr/elver:0.2
COPY --from=ghcr.io/gthmchttr/elver:csv-0.1 / /
COPY --from=ghcr.io/gthmchttr/elver:duckdb-0.1 / /
COPY --from=ghcr.io/gthmchttr/elver:postgres-0.1 / /
```

```sh title="In the folder with the Dockerfile"
docker build -t my-elver .
docker run --rm my-elver connectors
```

### Run a pipeline with files

This runs `orders.yaml` of the current folder. The pipeline, its data and the result are all in that folder, which the container sees as `/work`:

```sh title="In the folder with orders.yaml"
docker run --rm \
  --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" \
  my-elver run orders.yaml
```

- **`--user`** lets it write to your folder, and makes the files yours.
- **The history** that `elver status` shows is in `.elver` in the same folder, so it stays when the container is gone.
- **Paths in the pipeline** are relative to it, such as `path: data`. The container sees nothing outside the folder.

### Run a pipeline with a database server

Pass the address as an environment variable. `-e PG_URL` takes its value from your shell, so the password is not in the command.

```yaml title="orders.yaml"
from: { postgres: { url: ${PG_URL} } }
to:   { duckdb: { path: warehouse.duckdb } }
streams: [orders, customers]
```

```sh title="In the folder with orders.yaml"
export PG_URL=postgres://user:password@db.example.com:5432/shop
docker run --rm \
  --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" \
  -e PG_URL \
  my-elver run orders.yaml
```

- **`localhost` is the container itself.** For a server on the same machine, add `--network host` on Linux, or write `host.docker.internal` as the host in Docker Desktop.
- **For a server in another container,** add `--network` with the name of its network, and use the name of that container as the host.
- **Several variables:** repeat `-e`, or put them in a file and use `--env-file`.
- **Keys for a cloud** go the same way: `-e AWS_ACCESS_KEY_ID -e AWS_SECRET_ACCESS_KEY`

## The three ways compared

| | [Download a release](#download-a-release) | [Build from source](#build-from-source) | [Container image](#container-images) |
|---|---|---|---|
| Good for | Most people | The newest state of the program, or your own changes | Servers and job runners that run containers |
| Runs on | Linux and macOS | Linux and macOS | Anything that runs Linux containers |
| Needs | `curl` and `tar` | Rust and a C and C++ compiler | Docker or Podman |

## Next

[Pick a source and a destination](index.html), and copy the example.
