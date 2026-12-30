title: Any web API (rest)
description: Load from any web API that answers in JSON with Elver: describe paths, rows, columns, paging, login and new rows in the pipeline file.
kind: docs
lead: Loads from any web API that answers in JSON, as you describe it in the pipeline file. It only reads, and cannot load data into an API.
about: REST, JSON API, pagination, bearer token
---
> **Beta.** Tested with answers as the services document them, not yet on the services themselves. The format of the description may change with a later version. **Not in version 0.1.0;** build from source: [Elver and this connector](install.html#build-from-source).

## A full example

This description is for a made-up API of a shop. It loads two streams: orders that are new by their `id`, and visits of each shop by day.

```yaml title="shop.yaml"
from:
  rest:
    url: https://api.example.com/v1
    login: { bearer: "${TOKEN}" }
    limit: 60/min
    streams:
      orders:
        path: /orders
        rows: data
        pages: { link: links.next }
        params: { after: "{since}", size: 100 }
        since: { field: id }
        key: id
        columns:
          - id: bigint
          - total: numeric
          - city: { type: text, at: address.city }
      visits:
        path: /shops/{shop}/visits
        each: { shop: [berlin, rome] }
        rows: data
        pages: { number: { param: page } }
        params: { start: "{from}", end: "{to}" }
        days: { field: day, from: 2024-01-01, span: 31, delay: 2, again: 7 }
        key: [shop, day]
        columns:
          - shop: { type: text, each: shop }
          - day: date
          - count: bigint
to: { duckdb: { path: shop.duckdb } }
streams:
  - orders: { read: resume, write: merge }
  - visits: { read: resume, write: merge }
```

```sh title="In your shell"
export TOKEN=your-token
elver check shop.yaml
elver run shop.yaml
```

## Path

`url` is the address that all paths begin with. Each entry under `streams` is one table. `path` is added to `url`, `params` become the parameters after `?`, and every request is a GET. A stream with another address has its own `url`.

`{name}` in a path or a parameter stands for a value: one that `each` gives, `{from}` and `{to}` of `days`, or `{since}`.

**`each`** sends one request for each value: here, `/shops/berlin/visits` and `/shops/rome/visits`. With several names, every combination is asked for. A value can have values of its own: with the lines below, `{lat}` and `{lon}` work too.

```yaml part
each: { city: { berlin: { lat: 52.5, lon: 13.4 } } }
```

## Rows

`rows` says where the rows are in an answer. With `rows: data.items`, they are here:

```text title="An answer of the API"
{ "data": { "items": [ { "id": 1 }, { "id": 2 } ] } }
```

Without `rows`, the answer itself is the list. With `layout: columns`, there is an object with one list for each column in place of a list of objects.

## Columns

`columns` is a list. Each entry is a name with its type:

| Entry | The column holds |
|---|---|
| `id: bigint` | The field `id` of the row |
| `city: { type: text, at: address.city }` | A field deeper in the row |
| `shop: { type: text, each: shop }` | The value of `each` that the request was for |
| `read_at: { type: timestamptz, now: true }` | The time of the read |

- **The types** are those that [you can set for text files](types.html#types-you-can-set-for-text-files-and-excel).
- **Fields that are not in `columns`** are not loaded. Elver reports them, except those in `ignore`.
- **Without `columns`,** they are worked out from the rows, as for [JSON files](json.html#types). Then `read: resume` is not possible.
- **`key`** names the columns that identify a row, such as `id` or `[shop, day]`.

## Paging

`pages` says how to get the next page. Without it, there is one page. Set the size of a page in `params`.

| `pages` | The next page | The last page |
|---|---|---|
| `{ link: links.next }` | Its address is in the answer, at `links.next` | It has no address |
| `header` | Its address is in the header `Link`, with `rel="next"` | It has no such header |
| `{ token: { at: meta.next, param: cursor } }` | The token at `meta.next` goes into the parameter `cursor` | It has no token |
| `{ offset: { param: skip } }` | The number of rows so far goes into `skip` | An empty page |
| `{ number: { param: page, first: 1 } }` | The number of the page goes into `page`. `first` is `1` if left out | An empty page |

- **The next page must be on the same server.** An address on another one is an error, and so is a page that comes twice.
- **With `offset` and `number`,** rows can be missed if others are deleted meanwhile. Sort by something that only grows.

## Login

`login` is one of these. Take secrets from the environment, as with `${TOKEN}`.

| `login` | What is sent |
|---|---|
| `{ bearer: "${TOKEN}" }` | The header `Authorization: Bearer …` |
| `{ basic: { user: me, password: "${PASSWORD}" } }` | User and password |
| `{ header: { X-Api-Key: "${KEY}" } }` | A header of your choice |
| `{ query: { api_key: "${KEY}" } }` | A parameter in the address |

A login goes to the server of `url` and nowhere else. It is never shown.

## Load only new rows or days

Set `read: resume` for a stream that has `since` or `days`, and `columns`. A stream has one of the two, not both. Without `read: resume`, a stream is read in full and replaces the target.

**`since`** is for a value that only grows, such as an id. `{since}` in `params` is the highest one loaded so far. The first request goes without that parameter.

- **An id is best.** If the server gives rows an id before they can be seen, one that is seen late is missed.
- **For a time,** use `write: merge` and a `key`, because several rows can have the same one. The server must include the rows of that very time.

**`days`** is for rows that belong to a day. `params` must have `{from}` and `{to}`.

| In `days` | Accepts | If left out |
|---|---|---|
| `field` | Where the day or the time is in a row | Required |
| `from` | The first day, like `2024-01-01` | Required |
| `to` | The last day | Up to now |
| `span` | The most days in a request | `366` |
| `delay` | A day is read once it is over for this many days, in UTC | `1` |
| `again` | Days before the last run to read again, with `write: merge`, for corrections | `0` |

The place is kept for each value of `each`, so one that you add later gets all days since `from`. A `from` that you move back does not load earlier days into a target that exists.

## Settings

| Setting | Accepts | If left out |
|---|---|---|
| `url` | The address that all paths begin with, `https://…`, without a login or a `?` | Required |
| `streams` | What to read, by the name of the stream | Required |
| `login` | One of the four forms under [Login](#login) | No login |
| `limit` | The most requests in a time: `5/s`, `60/min`, `1000/h`, `1000/day` | No limit |
| `at_once` | 1 to 64: the most requests at a time | `4` |
| `allow_http` | `true` allows `http://`, where anybody on the way can read and change the data | `false` |

A stream has these:

| Setting | Accepts | If left out |
|---|---|---|
| `path` | The rest of the address | `url` alone |
| `params` | Names with text, numbers or lists. A list is joined with commas | No parameters |
| `url` | Another address than that of the API | The `url` of the API |
| `rows` | A path like `data.items` | The answer is the list |
| `layout` | `list` or `columns` | `list` |
| `pages` | See [Paging](#paging) | One page |
| `columns` | See [Columns](#columns) | Worked out from the rows |
| `ignore` | A list of fields that are not loaded | Nothing |
| `key` | A column, or a list of columns | No key |
| `each` | Names, each with a list of values | One request |
| `since` | `{ field: … }` | Not used |
| `days` | See [new days](#load-only-new-rows-or-days) | Not used |

## Limits

- **It is a source only.** `read: cursor` and `together` are not possible.
- **No OAuth, no POST,** no answers other than JSON, and no exports that are made as a job.
- **An answer has at most 1 GB.**
- **A read is fetched into a temporary file** before the first row is loaded, so it needs that much space.
- **If the server asks Elver to wait,** it does. A wait of more than five minutes ends the run, and what was committed stays.

## Terms of use

Each API has its own terms. Read them before you load from it.
