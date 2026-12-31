@when from=csv,excel,lines
- **[`types: { total: "decimal(12,2)" }`](from.html#read-types)** under `{{source}}`, for each column that holds money. Without it, amounts are read as floats. Set `text` for codes such as `007`.

@when from=json
- **[`types: { total: "decimal(12,2)" }`](from.html#read-types)** under `json`, for each column that holds money. Without it, amounts are read as floats.

@when from=json,lines
- **[`sample_rows: 0`](from.html#read-sample-rows)** under `{{source}}`, if some keys are rare. Elver then looks at all rows for the columns, not only at the first 10,000.

@when from=files,delta,iceberg to=databases
- **[`key: id`](from.html#read-key)** under `{{source}}`, if you want to merge. {{from}} does not say which column identifies a row.

@when from=clickhouse,duckdb to=databases
- **[`key: id`](pipeline-file.html#key)** under `settings`, if you want to merge and the tables have no primary key.

@when from=arrow,avro,parquet
- **[`nanoseconds: cut`](from.html#read-nanoseconds)** under `{{source}}`, if times are finer than a microsecond. Without it, such a row is a bad row. `text` keeps all digits.

@when from=mysql
- **[`zero_dates: as_null`](from.html#read-zero-dates)** under `mysql`, if tables hold dates such as `0000-00-00`. Without it, such a row is a bad row.

@when from=sqlite
- **[`types: { at: unix_seconds }`](from.html#read-types)** under `sqlite`, if a column keeps times as numbers. Without it, they arrive as numbers.

@when from=kafka to=databases
- **[`changes: true`](from.html#read-changes)** under `kafka`, if the topic is compacted, with `read: resume`. New messages then update the row of their key, and empty ones delete it.

@when from=json,kafka,mysql,postgres,duckdb to=postgres
- **[`json_type: jsonb`](to.html#write-json-type)** under `postgres`, if you want to search or index JSON columns. The default, `json`, keeps the text exactly.

@when from=files,duckdb,delta,iceberg to=clickhouse
- **[`order_by: [day, id]`](to.html#write-order-by)** under `clickhouse`, with the columns that your queries filter by. Without it or a key, a new table has no order.

@when from=sql to=parquet
- **[`max_file_size: 256MB`](to.html#write-max-file-size)** under `parquet`, for large tables. Without it, files have no limit.
