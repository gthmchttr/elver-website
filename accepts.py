"""What each setting of a pipeline accepts, for one source and destination or for all."""

import scenarios

FILES = scenarios.FILES
NAMES = {"csv": "CSV", "json": "JSON", "postgres": "Postgres", "sqlite": "SQLite", "duckdb": "DuckDB"}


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
             "rising `id`. It does not see deleted rows.")
        if every:
            line("`resume` from Postgres: reads every change since the last run from its change log, updates and deletes included.")
            line("`resume` from CSV and JSON: reads only files that were not loaded before.")
        elif source == "postgres":
            line("`resume`: reads every change since the last run from the change log, updates and deletes "
                 "included. [Prepare Postgres](postgres.html#follow-changes) first.")
        elif from_files:
            line("`resume`: reads only files that were not loaded before.")
    elif name == "write":
        line("`replace`: swaps the old contents for the new, all at once at the end. Needs `read: full`.")
        line("`append`: adds rows and leaves the existing ones alone.", not to_files)
        if to_files:
            line("`append`: adds a new file and leaves the existing ones alone. `path` must be a folder.")
        if merges:
            line("`merge`: updates the rows whose key exists, and adds the others."
                 + (" After `resume` from Postgres, it also removes rows that were deleted. Not for CSV and JSON." if every
                    else " With `read: resume`, it also removes rows that were deleted." if source == "postgres" else ""))
    elif name == "key":
        line("One column: `key: id`")
        line("Several columns, if only together they identify a row: `key: [order_id, line]`")
    elif name == "columns":
        line("One column: `columns: id`")
        line("A list: `columns: [id, name]`. Include the columns that `key` and the cursor use.")
    elif name == "max_rejected":
        line("`0`: the first bad row stops the load of that table.")
        line("A higher number: up to that many bad rows are left out of each table and listed. One more stops its load.")
    elif name == "as":
        line("A name: `as: people`")
        line("A schema and a name, with a dot between them: `as: crm.people`", to in ("postgres", "duckdb"))
    elif name == "together":
        line("`false`: each table is read and committed on its own, so one can succeed while another fails.")
        line("`true`: all tables are read as of the same moment and appear at the same moment. If one fails, none is changed.")
    elif name == "profile":
        line("`auto`: a full read is one commit. Reading with a cursor makes several for tables above 10 GB."
             + (" `resume` always makes several." if every or source in ("postgres", *FILES) else ""))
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
