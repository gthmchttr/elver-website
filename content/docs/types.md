title: Types
description: How Elver carries the types of columns from one system to another.
kind: docs
lead: What Elver does with the type of a column on its way from one system to another.
about: how values travel
---
## What each type becomes

It depends on both sides, so the table is on the page of each [source and destination](index.html#source-and-destination), under Types.

## What Elver never does

- **Round, cut or guess a value.** One that does not fit makes its row a bad row, which stops the load unless you [allow or save it](bad-rows.html).
- **Lose digits.** A number that no type of the destination holds exactly arrives as text.

## Types you can set for text files and Excel

Databases, Delta and Iceberg tables, and Arrow, Avro and Parquet files say what their columns are. CSV, JSON, fixed-width and logfmt files and JSON messages of Kafka do not, and an Excel sheet does so only in part, so Elver works it out from the first 10,000 rows. Set `decimal` for money, and `text` for codes that look like numbers.

```yaml part
from:
  csv:
    path: data
    types: { orders: { total: "decimal(12,2)", code: text } }
```

| Type | Holds |
|---|---|
| `text` | Any text |
| `bool` | True or false |
| `smallint`, `int`, `bigint` | Whole numbers of 16, 32 and 64 bits |
| `real`, `double` | Floats of 32 and 64 bits |
| `decimal(12,2)` | Exact numbers, here with 12 digits, 2 of them after the point |
| `numeric` | Exact numbers of any length |
| `date`, `time` | A day, and a time of day |
| `timestamp`, `timestamptz` | A moment, without and with a time zone |
| `uuid`, `json` | A UUID, and any JSON value |
| `binary` | Bytes, written as `\x00ff` |

## Tables that exist already

Elver keeps the types of your own columns if they hold every value, and widens one if it has to. `elver plan` shows it first.
