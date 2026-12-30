"""What each setting of a pipeline accepts, for one source and destination or for all."""

import scenarios

FILES = scenarios.FILES
*SOME, LAST = (scenarios.SHORT[c] for c in scenarios.NAMES if c in FILES)
EVERY_FILE = f"{', '.join(SOME)} and {LAST}"


def of(name, source=None, to=None):
    """The lines of the list. Without a source and destination, everything there is."""
    every = source is None
    from_files, to_files = source in FILES, to in FILES
    merges = every or not to_files
    lines = []

    def line(text, when=True):
        if every or when:
            lines.append(text)

    if name == "read":
        line("`full`: reads everything on every run. Always complete, and simplest for small tables.")
        line("`{ cursor: column }`: reads only the rows whose value in that column is above the highest one "
             "loaded so far. The column must grow with every new or changed row, such as `updated_at` or a "
             "rising `id`. It does not see deleted rows.", source != "kafka")
        if every:
            line("`resume` from Postgres, MySQL, MariaDB and SQL Server: reads every change since the last run, updates and deletes included.")
            line("`resume` from Delta Lake: reads the rows added since the last run. With a Change Data Feed and `key`, updates and deletes too.")
            line("`resume` from Iceberg: reads the rows added since the last run.")
            line("`resume` from Kafka: reads the messages that came since the last run. With `changes: true`, updates and deletes too.")
            line(f"`resume` from {EVERY_FILE}: reads only files that were not loaded before.")
        elif source == "postgres":
            line("`resume`: reads every change since the last run from the change log, updates and deletes "
                 "included. [Prepare Postgres](postgres.html#cdc) first.")
        elif source == "mysql":
            line("`resume`: reads every change since the last run from the binary log, updates and deletes "
                 "included. [Prepare MySQL](mysql.html#cdc) first.")
        elif source == "sqlserver":
            line("`resume`: reads every change since the last run through Change Tracking, updates and deletes "
                 "included. [Prepare SQL Server](sqlserver.html#cdc) first.")
        elif source == "kafka":
            line("`resume`: reads the messages that came since the last run. With `changes: true`, the messages of "
                 "a key are changes of one row. [What it needs](kafka.html#read-full-or-resume).")
        elif source == "delta":
            line("`resume`: reads the rows added since the last run. With a Change Data Feed and `key` under `delta`, "
                 "also updates and deletes. [What it needs](delta.html#resume-from-the-last-version).")
        elif source == "iceberg":
            line("`resume`: reads the rows added since the last run. If rows were changed or deleted, it stops. "
                 "[What it needs](iceberg.html#resume-from-the-last-snapshot).")
        elif from_files:
            line("`resume`: reads only files that were not loaded before.")
    elif name == "write":
        line("`replace`: swaps the old contents for the new, all at once at the end. Needs `read: full`."
             + (" Not into Kafka." if every else ""), to != "kafka")
        line("`append`: adds rows and leaves the existing ones alone.", not to_files)
        if to_files:
            line("`append`: adds a new file and leaves the existing ones alone. `path` must be a folder.")
        if merges:
            line("`merge`: writes the last row of each key into a compacted topic. A deleted row is a message without a value.", not every and to == "kafka")
        if merges and (every or to != "kafka"):
            line("`merge`: updates the rows whose key exists, and adds the others."
                 + (" After `resume` from Postgres, MySQL, MariaDB, SQL Server or a Delta Lake Change Data Feed, it also removes rows that were deleted. Not for files." if every
                    else " With `read: resume`, it also removes rows that were deleted." if source in scenarios.FOLLOWED else ""))
    elif name == "key":
        line("One column: `key: id`")
        line("Several columns, if only together they identify a row: `key: [order_id, line]`")
    elif name == "columns":
        line("One column: `columns: id`")
        line("A list: `columns: [id, name]`. Include the columns that `key` and the cursor use.")
    elif name == "max_rejected":
        line("`0`: the first bad row stops the load of that table.")
        line("A higher number: up to that many bad rows are left out of each table and reported. One more stops its load.")
        line("A share: `2%` of the rows of each table.")
        line("`all`: any number, even if no good row is left. With a number or a share, a full read in which every row is bad still fails.")
    elif name == "errors":
        line("`true`: saves the bad rows of `orders` in `orders_errors`, next to it.")
        line("A name with `{stream}` in it: `errors: \"bad_{stream}\"` saves them in `bad_orders`.")
        line("`false`: does not save them.")
    elif name == "as":
        line("A name: `as: people`")
        line("A schema and a name, with a dot between them: `as: crm.people`"
             + (". In MySQL, a schema is a database" if every else ""), to in ("postgres", "duckdb"))
        line("A dot is part of the name of a topic: `as: crm.people`", not every and to == "kafka")
        line("A namespace and a name, with a dot between them: `as: raw.orders`", not every and to == "iceberg")
        if to in ("mysql", "clickhouse"):
            line("A database and a name, with a dot between them: `as: crm.people`")
        line("It is the whole name. Without a schema, the table goes into the default one.", to not in ("sqlite", "delta", "iceberg", "kafka", *FILES))
    elif name == "from":
        line("Any setting of the source that is not about the connection, such as an address or a database file.")
        line("`null` gives a setting its default back: `from: { where: null }`", source not in (*FILES, "delta", "iceberg", "kafka"))
        line("`null` gives a setting its default back: `from: { key: null }`", source in ("delta", "iceberg"))
        line("`null` gives a setting its default back: `from: { types: null }`", source in (*scenarios.GUESSED, "kafka"))
        line("A `path` of its own: all files found there are this table.", from_files)
    elif name == "to":
        line("Any setting of the destination that is not about the connection, such as an address or a database file.")
        line("A `path` of its own, for example in another folder.", to_files)
    elif name == "storage":
        line("An address, and the settings for everything that starts with it: `s3://acme-lake: { region: eu-central-1 }`")
        line("Several addresses. The longest one that fits a `path` counts, and it is used alone.")
    elif name == "together":
        line("`false`: each table is read and committed on its own, so one can succeed while another fails.")
        line("`true`: all tables are read as of the same moment and appear at the same moment. If one fails, none is changed.", source != "kafka")
        line("`true`: all tables appear at the same moment. Topics are looked at one after another, not as of one moment.", not every and source == "kafka")
    elif name == "profile":
        line("`auto`: a full read is one commit. Reading with a cursor makes several for tables above 10 GB."
             + (" `resume` always makes several." if every or source in (*scenarios.FOLLOWED, *FILES) else ""))
        line("`small`: one commit for each table. If the load fails, it starts again.")
        line("`large`: several commits, and a failed load continues after the last one. With `read: full`, "
             "parts of the table are read at different moments.")
    elif name == "parallelism":
        line("`1`: one lane, which keeps the order of rows and is easiest on the source.")
        line("A higher number: up to that many lanes read and write at the same time.")
        if to == "sqlite":
            line("SQLite is always written by one lane, whatever the number.")
    elif name == "name":
        line("Any text. Keep it the same when you rename the file, and the pipeline continues where it stopped.")
    return lines
