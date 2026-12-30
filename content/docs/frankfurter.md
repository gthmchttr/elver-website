title: Frankfurter
description: Load exchange rates of central banks from Frankfurter into a database or files with Elver: streams, settings, new days only, limits and terms.
kind: docs
lead: Loads exchange rates of central banks from [Frankfurter](https://frankfurter.dev). It needs no key, and only reads.
about: exchange rates, currencies, central banks
---
> **Beta.** Tested with answers as the services document them, not yet on the services themselves. **Not in version 0.1.0;** build from source: [Elver and this connector](install.html#build-from-source).

## A pipeline

```yaml title="rates.yaml"
from: { frankfurter: { base: EUR, currencies: [USD, GBP], from: 2020-01-01 } }
to:   { duckdb: { path: rates.duckdb } }
streams:
  - rates: { read: resume, write: merge }
  - currencies
```

```sh title="In your shell"
elver check rates.yaml
elver run rates.yaml
```

## Streams

| Stream | Columns | Key |
|---|---|---|
| `rates` | `date` (date), `base` (text), `currency` (text), `rate` (numeric) | `date`, `base`, `currency` |
| `currencies` | `currency` (text), `iso_numeric` (text), `name` (text), `symbol` (text), `subunit_to_unit` (int), `type` (text), `start_date` (date), `end_date` (date) | `currency` |

- **`rate`** has exactly the digits that the service sends. One `base` is `rate` of `currency`.
- **On days without rates,** such as most weekends and holidays, there are no rows.
- **Without `currencies`** you get all of them, also `base` itself with the rate 1.

## Load only new days

With `read: resume`, each run loads the days after the last one. A day is loaded once it is over for `delay` days, in UTC.

- **With `write: merge`,** the last `again` days are read again, so that late and corrected rates arrive.
- **With `write: append`,** for example into files, a rate that comes later than `delay` is missed.
- **A currency that you add later** gets its history from `from` on. Changing from a list to all currencies works only with `write: merge`.
- **A `from` that you move back** does not load earlier days into a target that exists.
- **`currencies`** is small and always read in full.

## Settings

| Setting | Accepts | If left out |
|---|---|---|
| `from` | The first day, like `2020-01-01` | Required |
| `to` | The last day | Up to now |
| `base` | The code of the currency that the others are compared with | `EUR` |
| `currencies` | A list of codes, like `[USD, GBP]`: only these | All |
| `providers` | A list of banks, like `[ecb]`: only their rates | All |
| `delay` | 1 to 365: days until the rates of a day count as complete | `2` |
| `again` | 0 to 365: days before the last run to read again, with `write: merge` | `7` |
| `url` | The address of a server of your own, with `/v2` | `https://api.frankfurter.dev/v2` |
| `allow_http` | `true` allows `http://` in `url` | `false` |

## Limits

- **It is a source only.** `read: cursor` and `together` are not possible.
- **A read is fetched into a temporary file** before the first row is loaded, so it needs that much space.
- **At most two requests** run at a time. A request covers at most 1,000 days.
- **If the service asks Elver to wait,** it does. A wait of more than five minutes ends the run, and what was committed stays.

## Terms of use

Read the terms of [Frankfurter](https://frankfurter.dev). With `providers`, the terms of those banks apply too.
