title: Types
description: What each type of a column becomes on the way from any source to any destination.
kind: docs
lead: What a column of each type becomes on its way from one system to another.
about: what each type becomes
---
## What each type becomes

@choice types

## What Elver never does

- Round, cut or guess a value. One that does not fit makes its row a bad row, which stops the load unless `max_rejected` allows it.
- Lose digits. Numbers that no type of {{to}} holds exactly arrive as text.

## Set a type yourself {when: from=files}

A file does not say what its columns are, so Elver works it out from the first 10,000 rows. Set `decimal` for money, and `text` for codes that look like numbers.

@when from=csv
```yaml part
from:
  csv:
    path: data
    types: { orders: { total: "decimal(12,2)", code: text } }
```

@when from=json
```yaml part
from:
  json:
    path: data
    types: { orders: { total: "decimal(12,2)", code: text } }
```

You can set `text`, `bool`, `smallint`, `int`, `bigint`, `real`, `double`, `decimal(12,2)`, `numeric`, `date`, `time`, `timestamp`, `timestamptz`, `uuid`, `json` and `binary`.

## Dates kept as numbers {when: from=sqlite}

They are read as numbers, unless you say what they count: `unix_seconds`, `unix_millis`, `unix_micros` or `julian_day`.

```yaml part
from:
  sqlite:
    path: app.db
    types: { "events.at": "unix_millis" }
```

## Rows that cannot be read {when: from=postgres}

A few values exist only in Postgres: infinite dates, `NaN` in a `numeric` with a precision, and the time `24:00:00`. A row with one is a bad row.

## Types that are refused {when: from=duckdb}

`GEOMETRY` and `VARIANT` have no counterpart. Leave the column out with `columns`, or convert it in a view.

## Decimals in SQLite {when: to=sqlite}

SQLite has no decimal type and would keep only about 15 digits, so decimals are stored as text. Convert them to compare them as numbers.

```sql title="In sqlite3"
SELECT * FROM orders WHERE CAST(total AS REAL) > 10;
```

## JSON as jsonb {when: to=postgres}

New JSON columns are `json`, which keeps every byte. `jsonb` is faster to search.

```yaml part
to: { postgres: { url: ${PG_URL}, json_type: jsonb } }
```

## Read it back without loss {when: to=files}

A file does not hold types. Set the same ones when you read it.

## Tables that exist already {when: to=databases}

Elver keeps the types of your own columns if they hold every value, and widens one if it has to. `elver plan {{file}}` shows it first.
