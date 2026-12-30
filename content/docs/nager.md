title: Nager.Date
menu: Nager.Date (holidays)
description: Load public holidays from Nager.Date into a database or files with Elver: streams, settings, limits and terms.
kind: docs
lead: Loads public holidays from version 4 of the [Nager.Date](https://nagerholidays.com) API. It needs no key, and only reads.
about: public holidays, calendar
---
> **Beta.** Tested with answers as the services document them, not yet on the services themselves. **Not in version 0.1.0;** build from source: [Elver and this connector](install.html#build-from-source).

## A pipeline

```yaml title="holidays.yaml"
from: { nager: { countries: [DE, FR], years: [2026, 2027] } }
to:   { duckdb: { path: calendar.duckdb } }
streams: [holidays, countries]
```

```sh title="In your shell"
elver check holidays.yaml
elver run holidays.yaml
```

## Streams

| Stream | Columns | Key |
|---|---|---|
| `holidays` | `country` (text), `date` (date), `name` (text, in English), `national` (bool), `subdivisions` (JSON), `types` (JSON) | None |
| `countries` | `country` (text), `name` (text): all countries that the service knows | `country` |

- **`subdivisions` and `types`** are lists in JSON.
- **`subdivisions`** has codes like `DE-BY` if a holiday is not for the whole country, and is the JSON value `null` otherwise.

## New rows

Both streams are read in full on every run and replace the target, because holidays can still change and are few. `read: resume` and `read: cursor` are not possible.

## Settings

| Setting | Accepts | If left out |
|---|---|---|
| `countries` | A list of codes of two letters, like `[DE, FR]` | Required |
| `years` | A list of years, like `[2026, 2027]` | This year and the next, in UTC |
| `url` | The address of a server of your own, with `/api/v4` | `https://nagerholidays.com/api/v4` |
| `allow_http` | `true` allows `http://` in `url` | `false` |

## Limits

- **It is a source only.** `together` is not possible.
- **One request** is sent for each country and year, and at most two at a time.
- **Long weekends** are not in the free version 4 of the API.
- **If the service asks Elver to wait,** it does. A wait of more than five minutes ends the run.

## Terms of use

**Read the [terms of Nager.Date](https://date.nager.at/Legal/TermsOfService) before commercial use.**
