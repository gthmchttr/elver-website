title: Your first pipeline
description: Load data with Elver step by step, from an empty file to a finished load.
kind: docs
lead: From an empty file to a finished load. The steps follow what you want to load.
about: from an empty file to a finished load
---
## Write the file

A pipeline is one YAML file: where the data comes from, where it goes, and which tables to load.

@when either=postgres
- `${PG_URL}` is an environment variable, so the password stays out of the file.

@when to=duckdb,sqlite
- {{to}} creates the file if it does not exist.

@when to=files
- `out` gets a folder for each table.

@when from=postgres scenario=all,changed,new,follow,history,keep,large
- `orders` finds the table `public.orders`.

@when from=files
- Each subfolder of `data` is a table, with all files in it.

@choice yaml

@when either=postgres
```sh title="In your shell"
export PG_URL=postgres://user:password@localhost:5432/shop
```

`elver init {{file}} --from {{source}} --to {{target}}` writes a file to start from, with every setting explained in it.

## Check it

`check` reads the file and reaches both ends. No data moves.

@choice check

If something is wrong, it says what, and what to do about it.

@choice bad

## Look at the data

`preview` shows a few rows of the first table with the types Elver sees. It does not touch the destination.

@choice preview

## See the plan

`plan` says what a run would do. Anything you left open in the file was decided by Elver, and the last column says why.

@choice plan

## Load

Rows arrive in a staging area first. Each table appears in one step, when it is complete.

@choice run

## Load again

Run it whenever you like. This is the next run, after some rows changed in {{from}}.

@choice again

## Look back

`status` shows past runs, and how far each table is loaded.

@choice status

## A mistake in the file

Mistakes come with their line and column, all at once.

@output bad-file

## Where to go from here

- [More scenarios](index.html#more) for the same source and destination
- [Before you go live](before-you-go-live.html)
