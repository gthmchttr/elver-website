title: OpenHolidays
menu: OpenHolidays (public and school holidays)
description: Load public and school holidays from OpenHolidays into a database or files with Elver: streams, settings and limits.
kind: docs
lead: Loads public and school holidays, mostly of European countries, from the [OpenHolidays](https://www.openholidaysapi.org) API. It needs no key, and only reads.
about: public holidays, school holidays, calendar
---
## A pipeline

```yaml title="holidays.yaml"
from: { openholidays: { countries: [DE, CH], from: "2026-01-01", to: "2026-12-31" } }
to:   { duckdb: { path: calendar.duckdb } }
streams: [public, school]
```

```sh title="In your shell"
elver check holidays.yaml
elver run holidays.yaml
```

## Streams

| Stream | Columns | Key |
|---|---|---|
| `public`, `school` | `id` (text), `country` (text), `start` (date), `end` (date), `name` (text), `type` (text), `nationwide` (bool), `subdivisions` (JSON) | `id` |
| `countries` | `country` (text), `name` (text): all countries that the service knows | `country` |
| `subdivisions` | `code` (text), `country` (text), `name` (text): regions of the `countries` in the settings | `code` |

In `public` and `school`, `subdivisions` is a list in JSON of the regions that have the holiday, if it is not for the whole country.

## New rows

All streams are read in full on every run and replace the target, because holidays can still change and are few. `read: resume` and `read: cursor` are not possible.

## Settings

| Setting | Accepts | If left out |
|---|---|---|
| `countries` | A list of codes of two letters, like `[DE, CH]` | Required |
| `from` | The first day, like `"2026-01-01"` | 1 January of this year |
| `to` | The last day, at most 1095 days after `from` | 31 December of next year |
| `language` | The language of the names, by two letters, like `DE` | `EN` |
| `url` | The address of a server of your own | `https://openholidaysapi.org` |
| `allow_http` | `true` allows `http://` in `url` | `false` |

## Limits

- **It is a source only.** `together` is not possible.
- **1095 days** are the most that the service gives at once. For more, use one pipeline for each period.
