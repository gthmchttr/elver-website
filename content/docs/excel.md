title: Excel
description: Read and write Excel and OpenDocument spreadsheets with Elver: sheets, formulas, dates, types and every setting.
kind: docs
lead: Reads `.xlsx`, `.xlsm`, `.xlsb`, `.xls` and `.ods` spreadsheets, and writes `.xlsx` and `.ods`.
about: xlsx, xls, ods, LibreOffice, sheets, formulas, error cells, dates
---
{{routes}}

There is no download of this connector yet. [Build it from source](install.html#build-from-source).

## What it can do

@support excel

## Which tables a path gives

| `path` | Tables |
|---|---|
| `data/orders.xlsx` | `orders` |
| `data` | One for each workbook, and one for each subfolder with all workbooks in it |
| `data/2026-*.xlsx` | One for each workbook that matches |

- **`stream: orders`** loads everything the path finds as one table.
- **Folders such as `country=IN`** do not make tables of their own. Their files belong to the folder above, and `country` is a column. [`partitions: false`](#read-partitions) turns this off.
- **Folders are searched** for `.xlsx`, `.xlsm`, `.xlsb`, `.xls` and `.ods`, also with `.gz` or `.zst` after it. Names that start with a dot are left out.
- **Workbooks of one table may differ in their columns.** They are matched by name, and a column that a workbook lacks is empty for its rows.

## Which sheet

Without [`sheet`](#read-sheet), the first sheet that is not hidden is read. To load two sheets of one workbook, make them two tables:

```yaml part
from: { excel: { path: book.xlsx } }
streams:
  - orders:
      from: { sheet: orders }
  - items:
      from: { sheet: items }
```

## The table in a sheet

- **The table goes** from the first row and column that hold something to the last. A table that starts at `C3` is found there.
- **The first row names the columns.** A column without a name is `column1`, `column2` and so on. Two columns with the same name are an error.
- **A blank row inside the table** is a row of empty values.
- **Merged cells** hold their value in the top left cell. The others are empty.
- **Hidden rows and columns** are read like any others.
- **A password-protected workbook** is refused. Remove the password first.

## Formulas and errors

A formula is loaded as the value that Excel last calculated and saved. A formula that was never calculated makes a bad row. Open and save the file in Excel or LibreOffice, or set [`formulas: text`](#read-formulas).

A cell with an error, such as `#DIV/0!`, makes a bad row. [`error_cells`](#read-error-cells) can load it as empty or as its text.

## Dates and times

- **A date or time cell** becomes a `date`, a `time` or a `timestamp`, by its format and value. Excel has no time zones.
- **A duration** up to 24 hours is a `time`. A column with a longer or negative one is `text`, such as `49:30:00`.
- **A number without a date format** is a number, even if it is meant as a time.
- **29 February 1900,** which Excel counts and which never was, makes a bad row.

## Types

Without a type, Elver looks at the first 10,000 rows. The cells decide:

| Cells | Type |
|---|---|
| True or false | `bool` |
| Whole numbers | `bigint` |
| Other numbers | `double` |
| Dates | `date` |
| Dates with times | `timestamp` |
| Times and durations | `time` |
| Text | As in CSV: a type only if nothing is lost. `007` and `1.10` stay text |
| Numbers and words in one column | `text` |

Set `decimal` for money, and `text` for codes that look like numbers. [All types you can set](types.html#types-you-can-set-for-text-files-and-excel).

A later value that does not fit is never rounded, cut or turned into nothing. Its row is a bad row, and the file, the row and the column are named. Saved bad rows are JSON objects of their cells.

## Only new files

`read: resume` remembers each file by its name, size and time of change.

- **A file that changes after it was loaded** is an error, because its rows would be loaded twice. Put new rows in new files.
- **Write a file under another name first,** and rename it when it is complete.
- **Loaded files can be deleted.**

## Size and speed

- **A workbook is read by one lane.** Several smaller workbooks are faster than one large one.
- **Its bytes are held in memory,** with the texts that its cells share. In `.xlsx` and `.ods` files, memory does not grow with the number of rows.
- **Files that are too large are refused:** a workbook over 1 GB, shared texts and styles that unpack to more than 2 GB, a text over 16 MB or a row with more than 64 MB of text, an `.xls` with more than 32 million cells, and a table of more than 100 million cells that is almost empty.

@speed excel

[How it was measured](speed.html).

## Where files are written

| `path` | Result |
|---|---|
| `out` | A folder for each table: `out/orders/orders-000001.xlsx`, and one more file for each load that adds rows |
| `out/{schema}/{table}` | A folder for each schema, and one for each table in it |
| `out/{stream}.xlsx` | One file for each table |
| `out/orders.ods` | One OpenDocument file, for one table |

- **A load appears in one step,** when it is complete.
- **Keep the folder `.elver`** next to the files. It says what is already there.
- **A replace refuses** if the folder holds files that Elver did not write.
- **Replacing a folder,** or adding several files to it at once, needs a file system that can swap two folders, such as ext4, XFS, Btrfs or APFS. On others, use `out/{stream}.xlsx`.
- **`.xls`, `.xlsm` and `.xlsb` are not written,** and a path cannot end in `.gz` or `.zst`.

## What a sheet can hold

- **A sheet holds 1,048,576 rows,** the header among them, 16,384 columns, and 32,767 characters in a cell.
- **In a folder,** a new workbook begins when a sheet is full.
- **A single file that would pass a limit** is refused. Nothing is ever cut.

## Types when writing

Numbers, true and false, decimals, dates and times are written as cells of those kinds. What a cell cannot hold exactly is written as text:

- **A `bigint` or `decimal` with more digits** than a number cell keeps, `NaN` and infinity.
- **A date before 1900** in `.xlsx`, and a time with microseconds that a cell cannot hold.
- **`binary` as `\x` and hex,** and `uuid` and `json` as their text.
- **A `timestamptz`** is written as its time in UTC, because a sheet has no time zones.

Without `types`, such cells are read back as text. With `types: { at: timestamptz }`, a time is the same moment again. Empty text stays empty text, and is not the same as no value.

The files are compressed lightly, which makes them about a sixth larger and saves more than half of the time.

## Folders for values, and several files

```yaml part
to:
  excel:
    path: "out/{schema}/{table}"
    partition_by: [country, month(day)]
    max_file_size: 256MB
```

This writes files such as `out/public/orders/country=IN/day_month=2026-01/public.orders-000001.xlsx`.

| `partition_by` | Folder | Columns it takes |
|---|---|---|
| `country` | `country=IN` | All but floats, JSON and binary |
| `year(day)` | `day_year=2026` | Dates and timestamps |
| `month(day)` | `day_month=2026-01` | Dates and timestamps |
| `day(at)` | `at_day=2026-01-31` | Dates and timestamps |
| `hour(at)` | `at_hour=2026-01-31 10` | Timestamps |

- **A column like `country`** is in the name of the folder and not in the files. With `month(day)`, `day` stays in the files.
- **No value** is `__HIVE_DEFAULT_PARTITION__`.
- **Choose columns with few values.** Each folder gets at least one file for each load.
- **To add rows with another `partition_by`,** use `write: replace` or another path.
- **On most Macs,** `country=IN` and `country=in` are the same folder. A load with both is refused there.
- **`max_file_rows`** is exact. Files come out close to `max_file_size`. Whichever is reached first begins a new file.

## In a cloud or on the web

`path` can also be an address such as `s3://acme-lake/orders`, to read and to write. RustFS and MinIO work, and as beta also Amazon S3, Google Cloud Storage, Azure, Cloudflare R2, and one file at an `https://` address to read. In a folder there, a workbook that replaces the only one gets a new name. [Stores, logins and limits](cloud.html).

## Settings for reading

Each with an example and what it changes.

@settings excel read

## Settings for writing

@settings excel write
