title: Open-Meteo
menu: Open-Meteo (weather)
description: Load weather history and forecasts from Open-Meteo into a database or files with Elver: streams, settings, new days only, limits and terms.
kind: docs
lead: Loads weather history and forecasts from [Open-Meteo](https://open-meteo.com). It only reads.
about: weather, forecast, temperature, history
---
> **Beta.** History is tested on the real service. Forecasts are tested with answers as Open-Meteo documents them. **Not in version 0.1.0;** build from source: [Elver and this connector](install.html#build-from-source).

> **The free service is for non-commercial use only.** For commercial use, buy access and set `key`. The data has the licence CC BY 4.0: name Open-Meteo where you show it.

## A pipeline

```yaml title="weather.yaml"
from:
  open-meteo:
    places: { berlin: [52.52, 13.41], rome: [41.89, 12.48] }
    daily: [temperature_2m_max, precipitation_sum]
    from: 2024-01-01
to: { duckdb: { path: weather.duckdb } }
streams:
  - daily: { read: resume, write: merge }
  - forecast_daily
```

```sh title="In your shell"
elver check weather.yaml
elver run weather.yaml
```

## Streams

| Stream | There if | Columns | Key |
|---|---|---|---|
| `daily` | `daily` and `from` are set | `place` (text), `date` (date), one for each value | `place`, `date` |
| `hourly` | `hourly` and `from` are set | `place` (text), `time` (timestamp), one for each value | `place`, `time` |
| `forecast_daily` | `daily` is set | `place`, `date`, `fetched_at` (timestamptz), one for each value | `place`, `date` |
| `forecast_hourly` | `hourly` is set | `place`, `time`, `fetched_at`, one for each value | `place`, `time` |

- **The names of the values** are those of the [API](https://open-meteo.com/en/docs). Values are `double`. `sunrise` and `sunset` are times in `zone`.
- **`time` is in UTC,** and so is a day unless you set `zone`.

## Load only new days

With `read: resume`, `daily` and `hourly` load the days after the last one. A day is loaded once it is over for `delay` days.

- **With `write: merge` and `again`,** the last days are read again, for corrections.
- **A place that you add later** gets its history from `from` on. Do not give an old name to another place.
- **A value that you add later** is only there for the days that follow. Drop the target to load all of it.
- **A forecast** is always read in full and replaces the last one. To keep all of them, use `read: full` and `write: append`: `fetched_at` tells them apart.

## Settings

| Setting | Accepts | If left out |
|---|---|---|
| `places` | Names of yours, each with latitude and longitude, like `{berlin: [52.52, 13.41]}` | Required |
| `daily` | A list of values of a day, like `[temperature_2m_max]` | No daily streams. Set `daily`, `hourly` or both |
| `hourly` | A list of values of an hour, like `[temperature_2m]` | No hourly streams |
| `from` | The first day of the history, like `2024-01-01` | No history, only forecasts |
| `to` | The last day of the history | Up to now |
| `delay` | 1 to 365: days until the history of a day counts as complete | `7` |
| `again` | 0 to 365: days before the last run to read again, with `write: merge` | `0` |
| `forecast_days` | 1 to 16: days of a forecast | `7` |
| `zone` | The time zone in which a day begins, like `Europe/Berlin` | `UTC` |
| `params` | More for the API, like `{temperature_unit: fahrenheit, models: era5}` | Nothing more |
| `key` | The key of a customer, like `${OPEN_METEO_KEY}`. It is sent in a header, to the servers for customers | The free service |
| `url` | The address for forecasts, with `/v1` | `https://api.open-meteo.com/v1`, with a `key` `https://customer-api.open-meteo.com/v1` |
| `archive_url` | The address for the history, with `/v1` | `https://archive-api.open-meteo.com/v1`, with a `key` `https://customer-archive-api.open-meteo.com/v1` |
| `allow_http` | `true` allows `http://` in `url` and `archive_url` | `false` |

## Limits

- **It is a source only.** `read: cursor` and `together` are not possible.
- **The free service allows** 600 requests in a minute, 5,000 in an hour and 10,000 in a day, where a long time or many values count as several.
- **Without a `key`,** Elver sends one request at a time, at most 500 in a minute. With a `key`, four at a time.
- **If the service asks Elver to wait,** it does. A wait of more than five minutes ends the run, and what was committed stays.
- **A read is fetched into a temporary file** before the first row is loaded, so it needs that much space.

## Terms of use

- **Non-commercial use only,** unless you buy access and set `key`.
- **Attribution:** the data has the licence CC BY 4.0. Name Open-Meteo where you show it.
- **The terms** are at [open-meteo.com](https://open-meteo.com).
