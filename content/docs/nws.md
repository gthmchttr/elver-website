title: National Weather Service
menu: National Weather Service (US weather)
description: Load US weather observations, forecasts and alerts from the National Weather Service into a database or files with Elver.
kind: docs
lead: Loads weather in the United States from the [National Weather Service](https://www.weather.gov/documentation/services-web-api): what stations measured, hourly forecasts and active alerts. It needs no key, and only reads.
about: weather, US weather, forecast, alerts
---
## A pipeline

```yaml title="weather.yaml"
from: { nws: { stations: [KNYC], grids: ["OKX/33,42"], areas: [NY] } }
to:   { duckdb: { path: weather.duckdb } }
streams:
  - observations: { read: resume, write: merge }
  - forecast
  - alerts
```

```sh title="In your shell"
elver check weather.yaml
elver run weather.yaml
```

### Find the grid of a place

Open `https://api.weather.gov/points/40.71,-74.01` with its latitude and longitude. `gridId`, `gridX` and `gridY` in the answer make `"OKX/33,42"`.

## Streams

| Stream | Needs | Columns | Key |
|---|---|---|---|
| `observations` | `stations` | `station`, `time`, `description`, `temperature_c`, `dewpoint_c`, `humidity_percent`, `wind_kmh`, `wind_degrees`, `pressure_pa` | `station`, `time` |
| `forecast` | `grids` | `grid`, `start`, `end`, `temperature_c`, `rain_percent`, `wind_speed`, `wind_direction`, `description`, for each hour | `grid`, `start` |
| `alerts` | Nothing | `id`, `event`, `severity`, `urgency`, `sent`, `expires`, `area`, `headline`, `description`, of those active now | `id` |

## New rows

`observations` with `read: resume` asks only for what is new. The service keeps about a week, so run the pipeline at least that often. `forecast` and `alerts` are read in full on every run.

## Settings

| Setting | Accepts | If left out |
|---|---|---|
| `stations` | A list of station codes, like `[KNYC, KBOS]` | No `observations` |
| `grids` | A list of squares of the forecast, like `["OKX/33,42"]` | No `forecast` |
| `areas` | A list of states by two letters, like `[NY, NJ]`, for `alerts` | All areas |
| `url` | The address of a server of your own | `https://api.weather.gov` |
| `allow_http` | `true` allows `http://` in `url` | `false` |

## Limits

- **It is a source only.** `read: cursor` and `together` are not possible.
- **Only the United States** and its territories are covered.
- **Five requests a second** are sent at most, two at a time.
