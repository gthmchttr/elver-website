"""What each connector supports: one matrix for its own page, and one of all connectors."""

import html

import scenarios

NAMES = scenarios.SHORT
FILES = tuple(c for c in NAMES if c in scenarios.FILES)
TABLES = tuple(c for c in NAMES if c not in scenarios.FILES)
DATABASES = tuple(c for c in TABLES if c not in ("delta", "iceberg", "kafka"))
WORDS = {"yes": "Yes", "part": "Partly", "no": "No"}
NOTHING = '<span class="none">Not for tables</span>'
MODES, FILE = "connectors.html#", "pipeline-file.html#"


def each(names, *cell):
    return dict.fromkeys(names, cell)


# (what, setting, its page, {connector: (mark, a few words for the matrix of all, one sentence)})
READ = [
    ("Every row", "read: full", MODES + "read-full", each(NAMES, "yes", "", "Every row, on every run")),
    ("Only newer rows", "read: cursor", MODES + "read-cursor",
     each(NAMES, "yes", "", "Rows above the highest value of a column so far")
     | {"kafka": ("no", "", "A topic cannot be searched by a column. Use `read: resume`")}),
    ("Continue from the last run", "read: resume", MODES + "read-resume", {
        **each(FILES, "yes", "new files", "Loads the files that are new since the last run"),
        "postgres": ("yes", "every change", "Every insert, update and delete since the last run"),
        "mysql": ("yes", "every change", "Every insert, update and delete since the last run, from the binary log"),
        "sqlserver": ("yes", "every change", "Every insert, update and delete since the last run, through Change Tracking"),
        "clickhouse": ("no", "", "ClickHouse keeps no change log for a table. Use a cursor"),
        "delta": ("yes", "new rows", "The rows added since the last version loaded. With a Change Data Feed and `key`, every insert, update and delete"),
        "iceberg": ("yes", "new rows", "The rows added since the last snapshot loaded. If rows were changed or deleted, the load stops"),
        "duckdb": ("no", "", "DuckDB keeps no change log. Use a cursor"),
        "sqlite": ("no", "", "SQLite keeps no change log. Use a cursor"),
        "kafka": ("yes", "new messages", "The messages that came since the last run. With `changes: true`, inserts, updates and deletes of rows"),
    }),
    ("Notice deleted rows", "", "", {
        **each(NAMES, "no", "", "Use `read: full` with `write: replace` to drop them"),
        "mysql": ("yes", "with resume", "With `read: resume`"),
        "sqlserver": ("yes", "with resume", "With `read: resume`"),
        "postgres": ("yes", "with resume", "With `read: resume`"),
        "delta": ("part", "with a feed", "With `read: resume`, a Change Data Feed and `key`"),
        "iceberg": ("no", "", "Use `read: full` with `write: replace` to drop them"),
        "kafka": ("part", "with changes", "With `read: resume` and `changes: true`: a message without a value deletes a row"),
    }),
    ("Load only some rows", "where", FILE + "from-and-to", {
        **each(FILES, "no", "", "Every row of a file is loaded"),
        **each(TABLES, "yes", "", "Rows for which a condition in SQL is true"),
        "delta": ("no", "", "Not yet. A read with a cursor skips what is older"),
        "iceberg": ("no", "", "Not yet. A read with a cursor skips what is older"),
        "kafka": ("no", "", "Every message is loaded"),
    }),
    ("Several tables from the same moment", "together", FILE + "together",
     {**each(NAMES, "yes", "", "No table is newer than another"),
      "kafka": ("no", "", "Topics are looked at one after another"),
      "clickhouse": ("part", "MergeTree", "Tables of the MergeTree family, yes, except those whose engine combines rows. Views are read as they are at that moment")}),
    ("Read one table in parallel", "parallelism", FILE + "parallelism", {
        "csv": ("part", "plain files", "Plain files, yes. A compressed file is read from start to end"),
        "json": ("part", "plain lines", "Plain files with one object on each line, yes. A list or a compressed file is read from start to end"),
        "lines": ("part", "plain files", "Plain files, yes. A compressed file is read from start to end"),
        "parquet": ("yes", "", "Row groups are read at the same time"),
        "arrow": ("yes", "", "Batches are read at the same time"),
        "avro": ("part", "plain files", "Blocks are read at the same time. A file compressed as a whole is read by one lane"),
        "excel": ("part", "several files", "A workbook is one piece of work. Several workbooks are read at the same time"),
        **each(TABLES, "yes", "tables", "Tables, yes. A view is read by one lane"),
        "mysql": ("part", "with a key", "Tables whose primary key starts with a number or text, yes. Others are read by one lane"),
        "clickhouse": ("part", "MergeTree", "Tables of the MergeTree family, yes. Views, and tables whose engine combines rows, are read by one query"),
        "delta": ("yes", "", "Files and row groups are read at the same time. A Change Data Feed is read by one lane"),
        "iceberg": ("yes", "", "Files and row groups are read at the same time"),
        "kafka": ("yes", "partitions", "Partitions are read at the same time, by up to 8 lanes"),
    }),
    ("Folders named after values", "partitions", "#read-partitions",
     each(FILES, "yes", "", "A folder like `country=IN` gives a column `country`")),
    ("Files in a cloud or on the web", "storage", "cloud.html", {
        c: ("part", "some beta", "RustFS and MinIO. As beta also Amazon S3, Google Cloud Storage, Azure, Cloudflare R2 and web addresses") for c in FILES} | {"delta": ("part", "some beta", "RustFS and MinIO. As beta also Amazon S3, Google Cloud Storage, Azure and Cloudflare R2"),
                          "iceberg": ("part", "some tested", "Tested with RustFS, and with Azurite, which acts like Azure. Amazon S3 and Azure themselves are not tested")}),
]
WRITE = [
    ("Add rows", "write: append", MODES + "write-append", {
        **each(FILES, "yes", "in a folder", "Adds a new file, so `path` must be a folder"),
        **each(TABLES, "yes", "", "Leaves existing rows alone"),
        "delta": ("yes", "", "Adds files, and leaves existing rows alone"),
        "iceberg": ("yes", "", "Adds files, and leaves existing rows alone"),
        "kafka": ("yes", "", "Each row is a new message"),
    }),
    ("Swap everything", "write: replace", MODES + "write-replace",
     each(NAMES, "yes", "", "The new rows appear all at once, at the end")
     | {"kafka": ("no", "", "A topic is a log. It cannot be emptied and filled in one step")}),
    ("Update by key", "write: merge", MODES + "write-merge", {
        **each(FILES, "no", "", "Files have no keys, so a row cannot be found and changed"),
        **each(TABLES, "yes", "", "Updates rows whose key exists, and adds the others"),
        "delta": ("yes", "", "Marks old rows as deleted in deletion vectors, and adds the new ones"),
        "iceberg": ("yes", "format v2", "In tables of format version 2, marks old rows as deleted in files of positions and adds the new ones. Refused in version 3"),
        "kafka": ("yes", "compacted topics", "Writes the last row of each key into a topic with `cleanup.policy=compact`"),
    }),
    ("Remove deleted rows", "", "", {
        **each(FILES, "no", "", "Files have no keys, so a row cannot be found and removed"),
        **each(TABLES, "yes", "with resume", "With `write: merge`, from a Postgres, MySQL, MariaDB, SQL Server, Delta Lake or Kafka source that gives its deletes with `read: resume`"),
        "clickhouse": ("part", "nullable columns", "With `write: merge` and `resume`, if all columns but the key are `Nullable`"),
        "kafka": ("yes", "with resume", "With `write: merge` and a source that gives its deletes, as a message without a value"),
    }),
    ("Several tables in one commit", "together", FILE + "together", {
        **each(FILES, "no", "", "Each table has its own files, and those change one at a time"),
        **each(TABLES, "yes", "", "All tables change together, or none does"),
        "clickhouse": ("no", "", "ClickHouse has no transactions. Each table commits on its own"),
        "delta": ("no", "", "Every Delta table has a log of its own, so each commits on its own"),
        "iceberg": ("no", "", "Each table commits on its own"),
        "kafka": ("no", "", "A transaction belongs to one topic. Streams are committed one by one"),
    }),
    ("Write one table in parallel", "parallelism", FILE + "parallelism", {
        **each(NAMES, "yes", "", "Lanes fill it together"),
        "sqlite": ("no", "", "SQLite allows one writer at a time"),
        "excel": ("no", "", "Lanes write a workbook one after another"),
        "delta": ("yes", "", "Lanes write files, and one commit adds them all"),
        "iceberg": ("yes", "", "Lanes write files, and one commit adds them all"),
        "kafka": ("yes", "", "Lanes send messages in one transaction"),
    }),
    ("Take in new columns", "", "", {
        **each(FILES, "yes", "in new files", "In new files. Older ones stay as they are"),
        **each(TABLES, "yes", "", "Adds them to the table"),
        "delta": ("yes", "", "Adds them in the commit that needs them. The type of a column never changes"),
        "iceberg": ("yes", "", "Adds them in the commit that needs them. `int`, `real` and `decimal` columns can become wider"),
        "kafka": ("yes", "in new messages", "New messages have them. Older ones stay as they are"),
    }),
    ("Save bad rows", "errors", "bad-rows.html#", {
        **each(FILES, "yes", "", "Written just before the good rows"),
        **each(TABLES, "yes", "", "In the same commit as the good rows"),
        "clickhouse": ("yes", "", "In a table next to the target"),
        "delta": ("yes", "", "In a table next to the target, with its own commit"),
        "iceberg": ("yes", "", "In a table next to the target, with its own commit"),
        "kafka": ("yes", "", "In a topic next to the target, with its own transaction"),
    }),
    ("A folder for each value", "partition_by", "#write-partition-by",
     each(FILES, "yes", "", "Such as `country=IN`, or one for each day or month")
     | {"delta": ("yes", "new tables", "Columns that divide the files of a new table"),
        "iceberg": ("yes", "new tables", "Columns, or transforms of them such as `month(updated_at)`, that divide the files of a new table")}),
    ("Files of a limited size", "max_file_size", "#write-max-file-size",
     each(FILES, "yes", "", "Begins a new file after a size or a number of rows")
     | {"delta": ("yes", "", "Begins a new file after about a size, or a number of rows"),
        "iceberg": ("yes", "", "Begins a new file after about a size, or a number of rows")}),
    ("Files in a cloud", "storage", "cloud.html", {
        c: ("part", "some beta", "RustFS and MinIO. As beta also Amazon S3, Google Cloud Storage, Azure and Cloudflare R2") for c in FILES + ("delta",)} | {"iceberg": ("part", "some tested", "Tested with RustFS, and with Azurite, which acts like Azure. Amazon S3 and Azure themselves are not tested")}),
    ("Continue a large load after a failure", "profile: large", FILE + "profile",
     each(NAMES, "yes", "", "Goes on after the last part that was saved")),
]


def mark(kind, words=""):
    note = f" <small>{html.escape(words)}</small>" if words else ""
    return f'<span class="mark {kind}">{WORDS[kind]}</span>{note}'


def label(what, setting, page):
    if not setting:
        return what
    return f'{what} <a href="{page}"><code>{setting}</code></a>'


def draw(kind, name, head, groups):
    width = len(head) + 1
    columns = "".join(f'<th scope="col">{h}</th>' for h in head)
    body = "".join(
        f'<tbody><tr class="side"><th colspan="{width}" scope="rowgroup">{side}</th></tr>'
        + "".join(f'<tr><th scope="row">{what}</th>' + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"
                  for what, cells in rows) + "</tbody>"
        for side, rows in groups)
    return (f'<div class="table support {kind}" tabindex="0" role="region" aria-label="{name}">'
            f'<table><thead><tr><td></td>{columns}</tr></thead>{body}</table></div>')


def one(connector, inline):
    rows = lambda table: [(label(*r[:3]), (mark(r[3][connector][0]), inline(r[3][connector][2])))
                          for r in table if connector in r[3]]
    name = NAMES[connector]
    return draw("one", f"What {name} supports", ("Supported", "Details"),
                [("As a source", rows(READ)), ("As a destination", rows(WRITE))])


def all_of_them():
    # What only files have is explained on the page of one of them.
    page = lambda link: f"csv.html{link}" if link.startswith("#") else link

    def table(name, connectors):
        rows = lambda table: [
            (label(*r[:2], page(r[2])), [mark(*r[3][c][:2]) if c in r[3] else NOTHING for c in connectors])
            for r in table if any(c in r[3] for c in connectors)]
        head = [f'<a href="{c}.html">{NAMES[c]}</a>' for c in connectors]
        return f"<h3>{name}</h3>" + draw("all", f"What connectors for {name.lower()} support", head,
                                         [("As a source", rows(READ)), ("As a destination", rows(WRITE))])

    return (table("Files", FILES) + table("Table formats", ("delta", "iceberg")) + table("Databases", DATABASES)
            + table("Streaming", ("kafka",)))
