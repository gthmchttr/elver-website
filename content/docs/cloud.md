title: Files in a cloud or on the web
menu: Cloud and web files
description: Read and write Arrow, Avro, CSV, Excel, JSON, Parquet, fixed-width and logfmt files, and Delta Lake tables, in S3, Google Cloud Storage, Azure, Cloudflare R2, RustFS and MinIO with Elver, and read files from web addresses.
kind: docs
lead: The connectors for Arrow, Avro, CSV, Excel, JSON, Parquet, fixed-width and logfmt read and write files in S3, Google Cloud Storage and Azure, and read files from the web. [Delta Lake](delta.html) reads and writes its tables in the same stores, but not on the web. [Iceberg](iceberg.html#what-is-tested) tables are where their catalog says, and `storage` gives the login for them if the catalog does not.
about: S3, Google, Azure, R2, RustFS, MinIO, web addresses
---
**RustFS and MinIO** are tested directly: all tests of the file connectors run on them.

**Amazon S3, Google Cloud Storage, Azure, Cloudflare R2 and web addresses are beta.** They are tested with servers that act like them on a test machine: RustFS and MinIO for S3, Google's test server, Azurite for Azure, and Cloudflare's local R2. They are not tested in the clouds themselves, so check what a load brings.

## At a glance

Put an address where a path would stand. Nothing else in the pipeline changes.

```yaml title="orders.yaml"
from:
  csv:
    path: "s3://acme-lake/raw/orders/*.csv.gz"
    stream: orders
to:   { parquet: { path: s3://acme-lake/clean } }
streams: [orders]
storage:
  s3://acme-lake: { region: eu-central-1 }
```

| Store | State | Address | Read | Write |
| --- | --- | --- | --- | --- |
| RustFS, MinIO | Tested | `s3://bucket/folder`, with an `endpoint` | Yes | Yes |
| Amazon S3 | Beta | `s3://bucket/folder` | Yes | Yes |
| Cloudflare R2 | Beta | `s3://bucket/folder`, with an `endpoint` | Yes | Yes |
| Google Cloud Storage | Beta | `gs://bucket/folder` | Yes | Yes |
| Azure | Beta | `az://container/folder` | Yes | Yes |
| The web | Beta | `https://example.com/data.csv` | One file | No |

Files, folders, patterns, compression and all other settings work as they do on this machine. So do `append`, `replace`, and `read: resume` for only new files.

## RustFS

```yaml part
from: { parquet: { path: s3://lake/orders } }
storage:
  s3://lake:
    endpoint: http://rustfs.internal:9000
    access_key_id: ${RUSTFS_ACCESS_KEY}
    secret_access_key: ${RUSTFS_SECRET_KEY}
```

## MinIO

```yaml part
to: { parquet: { path: s3://archive } }
storage:
  s3://archive:
    endpoint: https://minio.internal:9000
    access_key_id: ${MINIO_USER}
    secret_access_key: ${MINIO_PASSWORD}
```

For RustFS and MinIO:

- **The connection is encrypted** if the address of the server starts with `https://`, and not if it starts with `http://`.
- **Buckets need no name of their own** on the network. They are addressed as `http://rustfs.internal:9000/lake`.
- **Set `region`** if the server was given one.

## Amazon S3 (beta)

```yaml part
from: { csv: { path: s3://acme-lake/raw } }
storage:
  s3://acme-lake:
    region: eu-central-1
```

- **Logins** are found where the AWS tools keep them: variables such as `AWS_ACCESS_KEY_ID`, and the role of a machine or container.
- **`region`** can be left out. Elver then asks for it.
- **A profile** needs the command line tool of AWS: `profile: reporting`.
- **Another role:** `role: arn:aws:iam::123456789012:role/elver`

## Google Cloud Storage (beta)

```yaml part
to: { parquet: { path: gs://acme-warehouse } }
storage:
  gs://acme-warehouse:
    credentials: /etc/keys/elver.json
```

- **`credentials`** is the path of a file, not its content.
- **Without it,** the file that `GOOGLE_APPLICATION_CREDENTIALS` names is used, or the identity of the machine.

## Azure (beta)

```yaml part
from: { json: { path: az://sales/2026 } }
storage:
  az://sales:
    account: acmesales
    account_key: ${AZURE_KEY}
```

- **The container** comes first in the address: `az://container/folder`.
- **Addresses of a data lake** work too: `abfss://container@account.dfs.core.windows.net/folder`.
- **Other logins:** a `sas_token`, an application with `tenant_id`, `client_id` and `client_secret`, or the identity of the machine.

## Cloudflare R2 (beta)

```yaml part
to: { csv: { path: s3://exports } }
storage:
  s3://exports:
    endpoint: https://<account>.r2.cloudflarestorage.com
    region: auto
    access_key_id: ${R2_KEY_ID}
    secret_access_key: ${R2_SECRET}
```

## A file on the web (beta)

One file at an `https://` address can be read. Patterns and folders cannot.

```yaml part
from: { csv: { path: "https://example.com/exports/orders.csv" } }
storage:
  https://example.com/exports:
    headers: { Authorization: "Bearer ${TOKEN}" }
```

- **The table has the name of the file,** here `orders`. If the address does not end in a file name, set `stream`.
- **A login** is only sent to that server, also if it passes the request on to another one.
- **The answer of an API** can be read with the connector `json`, if it is a single page.
- **`http://` addresses** need `allow_http: true`, because anybody on the way can read and change the data.
- **If the server cannot send parts of a file,** one lane reads it from start to end, and a Parquet or Arrow file can have at most 32 MB.

## A Google Sheet

It can be read if it is published. In the sheet, choose File, Share, Publish to web, then one sheet and CSV. Anybody who has the address can read the sheet.

```yaml part
from:
  csv:
    path: "https://docs.google.com/spreadsheets/d/e/<id>/pub?output=csv"
    stream: budget
```

## Settings

They stand under `storage`, at the top of the file, by address. The longest address that fits a `path` counts, and it is used alone, not together with shorter ones.

```yaml part
storage:
  s3://acme-lake: { region: eu-central-1 }
  s3://partner/exports:
    access_key_id: ${PARTNER_ID}
    secret_access_key: ${PARTNER_KEY}
```

For S3, R2, RustFS and MinIO:

| Setting | What it is | If left out |
|---|---|---|
| `region` | The region of the bucket, such as `eu-central-1` | Elver asks for it |
| `endpoint` | The address of the server, such as `http://localhost:9000` | Amazon S3 |
| `access_key_id`, `secret_access_key` | An access key. Both or none | Found as described below |
| `session_token` | Goes with a temporary access key | None |
| `profile` | A profile of the AWS command line tool | None |
| `role` | A role to take on | None |

For Google Cloud Storage:

| Setting | What it is | If left out |
|---|---|---|
| `credentials` | The path of a file with credentials | Found as described below |
| `endpoint` | The address of another server | Google |

For Azure:

| Setting | What it is | If left out |
|---|---|---|
| `account` | The name of the storage account | The one in the address, or in the environment |
| `account_key` | The key of the account | Found as described below |
| `sas_token` | A shared access signature | None |
| `tenant_id`, `client_id`, `client_secret` | An application | None |
| `endpoint` | The address of another server | Azure |

For web addresses:

| Setting | What it is | If left out |
|---|---|---|
| `headers` | Headers to send, for example for a login: `{ Authorization: "Bearer ${TOKEN}" }` | None |
| `query` | What follows `?` in the address, if it is secret | Nothing |
| `allow_http` | `true` allows addresses with `http://` | `false` |

## Logins

They come from the first of these that has any:

1. `storage` in the pipeline file
2. The environment variables that the tools of the cloud use, such as `AWS_ACCESS_KEY_ID`, `GOOGLE_APPLICATION_CREDENTIALS` and `AZURE_STORAGE_ACCOUNT_KEY`
3. The identity of the machine or container

- **Keep keys in environment variables,** and write `${NAME}` in the file.
- **Never put a key into an address.** Elver refuses it.

## When new files appear

For Elver, a load is complete or not there, whatever happens. Other programs that list a bucket can see more:

- **Several files appear one after another,** usually within seconds.
- **With `write: replace`,** old and new files are there together for that time, so rows are there twice. After a crash it lasts until the next run, which finishes this first.
- **One file for one other,** such as `s3://acme-lake/{stream}.csv`, is a single step.

## Limits

- **Names of files** end in eight more characters, such as `orders-000001-5f3a9c21.csv`.
- **Keep `.elver`** next to the files. It says what is already there.
- **One load at a time** writes a target. If a run is killed on another machine, the target is free again after about a minute.
- **A file that changes** while it is read fails the load.
- **A web server that tells neither version nor time of a file:** a change while it is read can go unnoticed. Elver compares the size, if the server tells it, and the first megabyte.
- **A row of a CSV file of more than 8 MB** can fail the load of a plain file that is read in several parts. The message says to set `parallelism: 1`.
- **A single file loaded in several commits** is put together at the end, and its data moves through this machine twice.
- **What a killed run had uploaded** is not visible, but the store charges for it. The next run removes it. Also set a rule in the bucket that deletes unfinished uploads after 7 days.
