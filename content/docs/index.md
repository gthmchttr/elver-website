title: Documentation
menu: Overview
description: Load data between Arrow, Avro, CSV, Delta Lake, Excel, Iceberg, JSON, Parquet, fixed-width, logfmt, Kafka, ClickHouse, MySQL, Postgres, SQL Server, SQLite and DuckDB with Elver. Pick a source and a destination.
kind: docs
lead: Pick a source and a destination. Each page has an example, a guide, the speed, types and limits.
about: every page of the docs
---
## Your first load

[Install Elver](install.html), then let it write a pipeline file:

```sh title="In your shell"
elver install csv duckdb
elver init orders.yaml --from csv --to duckdb
```

Open `orders.yaml` and fill in `path` twice: the folder of your CSV files, and a name for the database, such as `warehouse.duckdb`. Then load:

```sh title="In your shell"
elver check orders.yaml
elver run orders.yaml
```

Or pick a source and a destination, and copy the example.

## Source and destination

{{picker}}

{{matrix}}

{{shelf}}
