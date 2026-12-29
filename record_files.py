"""Writes and reads the Arrow, Avro and Excel files of record.py, without Elver, so that what Elver
does with them is checked by something else.

Arrow needs pyarrow. Avro and Excel need only Python's own modules, and DuckDB for rows from SQL.
"""

import csv
import datetime
import io
import json
import re
import struct
import zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import duckdb

# Arrow


def arrow_write(path, table):
    import pyarrow as pa

    with pa.OSFile(str(path), "wb") as out, pa.ipc.new_file(out, table.schema) as writer:
        writer.write_table(table)


def arrow_read(path):
    """A file of either form, as a table."""
    import pyarrow as pa

    with open(path, "rb") as f:
        data = f.read()
    opened = pa.ipc.open_file if data.startswith(b"ARROW1") else pa.ipc.open_stream
    return opened(pa.BufferReader(data)).read_all()


def arrow_query(path, sql):
    db = duckdb.connect()
    db.execute("set timezone = 'UTC'")
    arrow_write(path, db.sql(sql).to_arrow_table())


# Avro


def long(n):
    n = (n << 1) ^ (n >> 63)
    out = bytearray()
    while n > 0x7F:
        out.append(n & 0x7F | 0x80)
        n >>= 7
    out.append(n)
    return bytes(out)


def sized(data):
    return long(len(data)) + data


def encode(schema, value):
    """A value in the binary form of its schema. Logical types take the number that is stored."""
    if isinstance(schema, list):  # A union: null, or the other type.
        at = next(i for i, s in enumerate(schema) if (s == "null") == (value is None))
        return long(at) + encode(schema[at], value)
    kind = schema["type"] if isinstance(schema, dict) else schema
    if kind == "null":
        return b""
    if kind == "boolean":
        return bytes([value])
    if kind in ("int", "long"):
        return long(value)
    if kind == "float":
        return struct.pack("<f", value)
    if kind == "double":
        return struct.pack("<d", value)
    if kind == "string":
        return sized(value.encode())
    if kind == "bytes":
        if isinstance(schema, dict) and schema.get("logicalType") == "decimal":
            value = value.to_bytes(value.bit_length() // 8 + 1, "big", signed=True)
        return sized(value)
    if kind == "fixed":
        return value
    if kind == "enum":
        return long(schema["symbols"].index(value))
    if kind == "record":
        return b"".join(encode(f["type"], value[f["name"]]) for f in schema["fields"])
    if kind == "array":
        return (long(len(value)) + b"".join(encode(schema["items"], v) for v in value) if value else b"") + long(0)
    if kind == "map":
        items = b"".join(sized(k.encode()) + encode(schema["values"], v) for k, v in value.items())
        return (long(len(value)) + items if value else b"") + long(0)
    raise ValueError(kind)


def avro_write(path, fields, rows):
    """`fields` is a list of (name, schema), and a row a list of values in that order."""
    schema = {"type": "record", "name": "row", "fields": [{"name": n, "type": s} for n, s in fields]}
    head = {"avro.schema": json.dumps(schema).encode(), "avro.codec": b"null"}
    sync = b"elver-website-00"
    body = b"".join(encode(s, v) for row in rows for (_, s), v in zip(fields, row))
    with open(path, "wb") as f:
        f.write(b"Obj\x01" + long(len(head)) + b"".join(sized(k.encode()) + sized(v) for k, v in head.items())
                + long(0) + sync + long(len(rows)) + sized(body) + sync)


def avro_read(path):
    """The schema of a file, and how many rows it holds."""
    f = io.BytesIO(pathlib_bytes(path))

    def number():
        shift = n = 0
        while True:
            byte = f.read(1)[0]
            n |= (byte & 0x7F) << shift
            shift += 7
            if not byte & 0x80:
                return (n >> 1) ^ -(n & 1)

    assert f.read(4) == b"Obj\x01", path
    head = {}
    while count := number():
        if count < 0:
            count, _ = -count, number()
        for _ in range(count):
            key = f.read(number()).decode()
            head[key] = f.read(number())
    f.read(16)
    rows, end = 0, len(f.getbuffer())
    while f.tell() < end:
        rows += number()
        size = number()
        f.seek(size + 16, 1)
    return json.loads(head["avro.schema"]), rows


def pathlib_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def avro_query(path, sql):
    """The rows of a query, with every column as one that may be null."""
    db = duckdb.connect()
    db.execute("set timezone = 'UTC'")
    fields, made = [], []
    for name, kind, *_ in db.execute(f"describe {sql}").fetchall():
        value = f'"{name}"'
        if kind in ("INTEGER", "BIGINT"):
            schema = {"INTEGER": "int", "BIGINT": "long"}[kind]
        elif kind == "DOUBLE":
            schema = "double"
        elif kind == "VARCHAR":
            schema = "string"
        elif size := re.fullmatch(r"DECIMAL\((\d+),(\d+)\)", kind):
            schema = {"type": "bytes", "logicalType": "decimal", "precision": int(size[1]), "scale": int(size[2])}
            value = f"cast({value} * {10 ** int(size[2])} as bigint)"
        elif kind == "DATE":
            schema = {"type": "int", "logicalType": "date"}
            value = f"datediff('day', date '1970-01-01', {value})"
        elif kind == "TIMESTAMP WITH TIME ZONE":
            schema = {"type": "long", "logicalType": "timestamp-micros"}
            value = f"epoch_us({value})"
        elif kind == "TIMESTAMP_NS":
            schema = {"type": "long", "logicalType": "local-timestamp-nanos"}
            value = f"epoch_ns({value})"
        else:
            raise ValueError(f"no Avro type for {kind}")
        fields.append((name, ["null", schema]))
        made.append(f"{value}")
    avro_write(path, fields, db.execute(f"select {', '.join(made)} from ({sql})").fetchall())


# Excel

SHEET = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
RELS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE = "http://schemas.openxmlformats.org/package/2006"
EPOCH = datetime.datetime(1899, 12, 30)
# The number formats of the cells: general, date, date and time, time, duration.
FORMATS = [0, 14, 22, 21, 46]


class Error(str):
    """An error in a cell, such as #DIV/0!."""


class Formula(str):
    """A formula, with the value that was last calculated."""

    def __new__(cls, text, value):
        out = super().__new__(cls, text)
        out.value = value
        return out


def cell(at, value):
    if value is None:
        return ""
    if isinstance(value, Formula):
        return f'<c r="{at}"><f>{escape(value)}</f><v>{value.value}</v></c>'
    if isinstance(value, Error):
        return f'<c r="{at}" t="e"><v>{escape(value)}</v></c>'
    if isinstance(value, str):
        return f'<c r="{at}" t="inlineStr"><is><t xml:space="preserve">{escape(value)}</t></is></c>'
    if isinstance(value, bool):
        return f'<c r="{at}" t="b"><v>{int(value)}</v></c>'
    style = 0
    if isinstance(value, datetime.datetime):
        value, style = (value - EPOCH) / datetime.timedelta(days=1), 2
    elif isinstance(value, datetime.date):
        value, style = (value - EPOCH.date()).days, 1
    elif isinstance(value, datetime.time):
        value, style = (value.hour * 3600 + value.minute * 60 + value.second) / 86400, 3
    elif isinstance(value, datetime.timedelta):
        value, style = value / datetime.timedelta(days=1), 4
    return f'<c r="{at}" s="{style}"><v>{value}</v></c>'


def column(i):
    return (column(i // 26 - 1) if i >= 26 else "") + chr(65 + i % 26)


def excel_write(path, sheets):
    """`sheets` is a list of (name, rows of values)."""
    head = '<?xml version="1.0" encoding="UTF-8"?>\n'
    main = "application/vnd.openxmlformats-officedocument.spreadsheetml"
    numbered = list(enumerate(sheets, 1))
    parts = {
        "[Content_Types].xml": f'<Types xmlns="{PACKAGE}/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        f'<Override PartName="/xl/workbook.xml" ContentType="{main}.sheet.main+xml"/>'
        f'<Override PartName="/xl/styles.xml" ContentType="{main}.styles+xml"/>'
        + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="{main}.worksheet+xml"/>'
                  for i, _ in numbered) + "</Types>",
        "_rels/.rels": f'<Relationships xmlns="{PACKAGE}/relationships"><Relationship Id="rId1" '
        f'Type="{RELS}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": f'<workbook xmlns="{SHEET}" xmlns:r="{RELS}"><sheets>'
        + "".join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _) in numbered)
        + "</sheets></workbook>",
        "xl/_rels/workbook.xml.rels": f'<Relationships xmlns="{PACKAGE}/relationships">'
        + "".join(f'<Relationship Id="rId{i}" Type="{RELS}/worksheet" Target="worksheets/sheet{i}.xml"/>'
                  for i, _ in numbered)
        + f'<Relationship Id="rId0" Type="{RELS}/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": f'<styleSheet xmlns="{SHEET}">'
        '<fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>'
        '<fills count="1"><fill><patternFill patternType="none"/></fill></fills>'
        '<borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs>'
        f'<cellXfs count="{len(FORMATS)}">'
        + "".join(f'<xf numFmtId="{n}" xfId="0" applyNumberFormat="1"/>' for n in FORMATS)
        + "</cellXfs></styleSheet>",
    }
    for i, (_, rows) in numbered:
        parts[f"xl/worksheets/sheet{i}.xml"] = f'<worksheet xmlns="{SHEET}"><sheetData>' + "".join(
            f'<row r="{r}">' + "".join(cell(f"{column(c)}{r}", v) for c, v in enumerate(row)) + "</row>"
            for r, row in enumerate(rows, 1)) + "</sheetData></worksheet>"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in parts.items():
            z.writestr(name, head + text)


def typed(text):
    """What a cell holds that was typed like this into a sheet."""
    if text == "":
        return None
    if text.startswith("'"):
        return text[1:]
    if text.startswith("="):
        formula, value = text[1:].rsplit("|", 1)
        return Formula(formula, value)
    if text.startswith("#"):
        return Error(text)
    if re.fullmatch(r"-?(0|[1-9]\d*)", text):
        return int(text)
    if re.fullmatch(r"-?\d+\.\d+", text):
        return float(text)
    if text in ("true", "false"):
        return text == "true"
    if re.fullmatch(r"\d{4}-\d\d-\d\d", text):
        return datetime.date.fromisoformat(text)
    if re.fullmatch(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(\+00:00)?", text):
        return datetime.datetime.fromisoformat(text.removesuffix("+00:00"))
    return text


def excel_text(path, sample):
    """A workbook from its cells as lines of CSV. A line `## name` begins another sheet."""
    sheets = [("Sheet1", [])]
    for line in sample.strip("\n").split("\n"):
        if line.startswith("## "):
            if not sheets[-1][1]:
                sheets.pop()
            sheets.append((line[3:], []))
        else:
            sheets[-1][1].append([typed(v) for v in next(csv.reader([line]), [])])
    excel_write(path, sheets)


def excel_read(path):
    """The cells of the first sheet of an .xlsx file: rows of (kind, text)."""
    ns = f"{{{SHEET}}}"
    with zipfile.ZipFile(path) as z:
        xml = lambda name: ET.fromstring(z.read(name)) if name in z.namelist() else None
        shared = xml("xl/sharedStrings.xml")
        shared = [] if shared is None else ["".join(t.text or "" for t in si.iter(ns + "t")) for si in shared]
        styles, kinds = xml("xl/styles.xml"), ["number"]
        if styles is not None and (cells := styles.find(ns + "cellXfs")) is not None:
            codes = {int(f.get("numFmtId")): f.get("formatCode") for f in styles.iter(ns + "numFmt")}
            codes |= {14: "yyyy-mm-dd", 22: "yyyy-mm-dd h:mm", 21: "h:mm:ss", 46: "[h]:mm:ss"}
            kinds = []
            for xf in cells:
                code = re.sub(r'"[^"]*"|\\.', "", codes.get(int(xf.get("numFmtId", 0)), "")).lower()
                day, clock = "y" in code or "d" in code, "h" in code or "s" in code
                kinds.append("date and time" if day and clock else "date" if day else
                             "time" if clock else "number")
        out = []
        for row in xml("xl/worksheets/sheet1.xml").iter(ns + "row"):
            found = []
            for c in row.iter(ns + "c"):
                kind, value = c.get("t", "n"), c.findtext(ns + "v")
                if kind == "inlineStr":
                    found.append(("text", "".join(t.text or "" for t in c.iter(ns + "t"))))
                elif kind == "s":
                    found.append(("text", shared[int(value)]))
                elif kind == "b":
                    found.append(("true/false", value))
                elif value is not None:
                    found.append((kinds[int(c.get("s", 0))], value))
            out.append(found)
        return out


def logfmt_line(names, row):
    """One row in logfmt. A null leaves its key out."""
    def text(value):
        value = str(value)
        return json.dumps(value, ensure_ascii=False) if not value or re.search(r'[\s"=]', value) else value
    return " ".join(f"{n}={text(v)}" for n, v in zip(names, row) if v is not None)


def logfmt_read(line):
    """The values of a line that Elver wrote."""
    found = re.findall(r'([^\s=]+)=("(?:[^"\\]|\\.)*"|\S*)', line)
    return {key: json.loads(value) if value.startswith('"') else value for key, value in found}
