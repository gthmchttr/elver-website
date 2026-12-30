title: Documentation
menu: Overview
description: Load data between Arrow, Avro, CSV, Delta Lake, Excel, Iceberg, JSON, Parquet, fixed-width, logfmt, Kafka, ClickHouse, MySQL, Postgres, SQL Server, SQLite and DuckDB with Elver. Pick a source and a destination.
kind: docs
lead: Pick a source and a destination. Each page has an example, every setting, the speed, the limits and a guide.
about: every page of the docs
---
{{matrix}}

## Web APIs

Four connectors load from web APIs. They are sources only, and go into every destination. Open-Meteo and `rest` are beta. **Not in version 0.1.0:** [build from source](install.html#build-from-source).

- [Frankfurter](frankfurter.html): exchange rates of central banks.
- [Nager.Date](nager.html): public holidays.
- [Open-Meteo](open-meteo.html): weather history and forecasts.
- [Any web API](rest.html): any other API that answers in JSON.

## New here?

1. [Install Elver](install.html).
2. Pick a source and a destination above, and copy the example.
3. Run `elver check`, `elver plan` and `elver run`.

{{shelf}}
