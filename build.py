#!/usr/bin/env python3
"""Builds the website into dist. Needs only the Python standard library.

    python3 build.py [--root /path/on/the/server/]

--root is used by the 404 page alone, which a server may show at any depth.
"""

import argparse
import html
import json
import math
import re
import shutil
from pathlib import Path

import accepts
import scenarios
import settings
import speed
import support

HERE = Path(__file__).resolve().parent
DIST = HERE / "dist"

# In reading order. The menu and the previous and next links follow it.
GROUPS = {
    "Start": ["index", "install", "upgrade"],
    "Connectors": [*sorted(scenarios.NAMES), "cloud"],
    "Web APIs": ["frankfurter", "nager", "open-meteo", "rest"],
    "Reference": ["commands", "pipeline-file", "connectors", "bad-rows", "types", "speed"],
    "Running it": ["schedule", "follow", "pipes", "programs", "before-you-go-live", "troubleshooting"],
    "Inside Elver": ["loading", "building-a-connector", "glossary"],
}
DOCS = [name for names in GROUPS.values() for name in names]


def route(source, to):
    return f"{source}-to-{to}.html"


def route_title(source, to):
    return f"{SHORT[source]} to {SHORT[to]}"


SHORT = scenarios.SHORT


# Code highlighting

RUST_WORDS = "fn|impl|for|let|use|struct|trait|pub|self|Self|mut|dyn|vec!"
SHELL_WORDS = "elver|export"


def spans(text, rules):
    """Wraps whatever a rule matches; the first rule that fits wins."""
    pattern = re.compile("|".join(f"(?P<{name}>{rule})" for name, rule in rules), re.M)
    out, at = [], 0
    for m in pattern.finditer(text):
        out.append(html.escape(text[at : m.start()], quote=False))
        out.append(f'<span class="{m.lastgroup}">{html.escape(m.group(), quote=False)}</span>')
        at = m.end()
    return "".join(out) + html.escape(text[at:], quote=False)


def highlight(text, lang):
    comment = r"(?:^|(?<=\s))#.*$"
    if lang == "yaml":
        return spans(text, [
            ("c", comment),
            ("v", r"\$\{[^}\n]*\}|\$\$"),
            ("a", r"^from(?=:)"),
            ("b", r"^to(?=:)"),
            ("s", r"\"[^\"\n]*\"(?!:)|'[^'\n]*'(?!:)"),
            ("k", r"(?:\w+://)?[\w.*\"/-]+(?=:(?:\s|$))"),
        ])
    if lang == "rust":
        return spans(text, [
            ("c", r"//.*$"),
            ("s", r"\"[^\"\n]*\""),
            ("k", rf"(?<!\w)(?:{RUST_WORDS})(?!\w)"),
        ])
    if lang == "sh":
        return spans(text, [("c", comment), ("k", rf"^(?:{SHELL_WORDS})\b")])
    return html.escape(text, quote=False)


# Content files: a small subset of Markdown, with HTML allowed as whole blocks

def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", re.sub("<[^>]+>", "", text).lower()).strip("-")


def inline(text):
    parts = re.split(r"`([^`]+)`", text)
    for i, part in enumerate(parts):
        if i % 2:
            part = html.escape(part, quote=False).replace("*", "&#42;")
            parts[i] = f"<code>{part}</code>"
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", "".join(parts))
    return re.sub(r"\[((?:(?!\]\().)+?)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)


def code(info, body):
    lang = info.split()[0]
    title = re.search(r'title="([^"]*)"', info)
    caption = f"<figcaption>{html.escape(title[1])}</figcaption>" if title else ""
    return (
        f'<figure class="code">{caption}<pre tabindex="0"><code>'
        f"{highlight(body, lang)}</code></pre></figure>"
    )


def table(rows):
    cells = [[inline(c.strip()) for c in re.split(r"(?<!\\)\|", r.strip("|"))] for r in rows]
    head = "".join(f'<th scope="col">{c}</th>' for c in cells[0])
    body = "".join(
        f'<tr><th scope="row">{r[0]}</th>' + "".join(f"<td>{c}</td>" for c in r[1:]) + "</tr>"
        for r in cells[2:]
    )
    return (
        '<div class="table" tabindex="0" role="region" aria-label="Table">'
        f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"
    )


# What the command printed, recorded from a terminal, in content/output

def paint(column, text):
    """The colors that the command itself uses."""
    shown = html.escape(text, quote=False)
    look = {
        "ok": "ok", "loaded": "ok", "succeeded": "ok", "yes": "ok",
        "no": "warn", "failed": "bad", "up to date": "dim",
    }.get(text)
    if column == "rejected":
        look = "dim" if text in "0-" else "warn"
    elif column in ("part", "from", "to", "stream", "connector"):
        look = "name"
    elif column == "why" or text == "-":
        look = "dim"
    elif column == "choice":
        return f"<b>{shown}</b>"
    return f'<span class="{look}">{shown}</span>' if look else shown


def grid(lines):
    """A table drawn with lines, as one that fits any screen."""
    split = next(i for i, line in enumerate(lines) if line[0] == "├")
    cells = [line.strip("│").split("│") for line in lines if line[0] == "│"]
    head, rows = cells[:split], []
    for row in cells[split:]:
        row = [c.strip() for c in row]
        if row[0]:
            rows.append(row)
        else:  # The line above goes on.
            rows[-1] = [
                f"{a}\n{b}" if b.startswith("next:") else f"{a} {b}".strip()
                for a, b in zip(rows[-1], row)
            ]
    names = [c.strip() for c in head[0]]
    classes = []
    drawn = [line.strip("│").split("│") for line in lines if line[0] == "│"]
    for i, (name, *cells) in enumerate(zip(names, head[0], *rows)):
        right = any(row[i].strip() and row[i].startswith("  ") for row in drawn)
        long = max(map(len, cells[1:])) > 40
        classes.append(' class="r"' if right else ' class="long"' if long else "")
    out = "<table><thead>"
    for i, row in enumerate(head):
        look = ' class="dim"' if i else ""
        out += f"<tr{look}>" + "".join(
            f"<th{c}>{html.escape(t.strip())}</th>" for c, t in zip(classes, row)
        ) + "</tr>"
    out += "</thead><tbody>"
    for row in rows:
        out += "<tr>" + "".join(
            f"<td{c}>{paint(n, t)}</td>" for c, n, t in zip(classes, names, row)
        ) + "</tr>"
    return out + "</tbody></table>"


def terminal(text):
    command, *lines = text.strip("\n").split("\n")
    out, at = [], 0
    while at < len(lines):
        if lines[at].startswith("╭"):
            end = next(i for i in range(at, len(lines)) if lines[i].startswith("╰"))
            out.append(grid(lines[at + 1 : end]))
            at = end
        elif lines[at]:
            end = at
            while end + 1 < len(lines) and lines[end + 1] and lines[end + 1][0] != "╭":
                end += 1
            part = lines[at]
            for before, line in zip(lines[at:end], lines[at + 1 : end + 1]):
                # A long line that the terminal broke is one line again.
                joined = len(before) > 85 and not re.match(r"\d+ problem", line) and (line[0] != " " or before[0] == " ")
                part += " " + line.strip() if joined else "\n" + line
            part = html.escape(part, quote=False)
            part = re.sub(r"^(Loaded)", r'<span class="ok">\1</span>', part)
            part = re.sub(r"^([Ff]ailed:)", r'<span class="bad">\1</span>', part)
            part = re.sub(r"^(\w+)(?=: (?:\d+ streams|succeeded))", r"<b>\1</b>", part)
            part = re.sub(r"(?<=: )succeeded", '<span class="ok">succeeded</span>', part)
            out.append(f"<p>{part}</p>")
            at = end
        at += 1
    command = html.escape(command.removeprefix("$ "), quote=False)
    return (
        '<div class="term" tabindex="0" role="region" aria-label="In a terminal">'
        f'<p class="cmd">{command}</p>{"".join(out)}</div>'
    )


# What depends on the source and the destination

SETS = {
    "files": sorted(scenarios.FILES),
    "text": sorted(scenarios.TEXT),
    "guessed": sorted(scenarios.GUESSED),
    "typed": sorted(scenarios.TYPED),
    "databases": sorted(set(scenarios.NAMES) - scenarios.FILES),
    "stored": sorted(scenarios.STORED),
    "sql": sorted(set(scenarios.NAMES) - scenarios.STORED),
    "tables": sorted(set(scenarios.NAMES) - {"kafka"}),  # All but topics.
}


def fits(text, source, to):
    """Whether `from=files to=postgres` is about this source and destination."""
    for part in text.split():
        name, values = part.split("=")
        values = [v for value in values.split(",") for v in SETS.get(value, [value])]
        if name not in ("from", "to") or set(values) - set(scenarios.NAMES):
            raise ValueError(f"unknown condition: {text}")
        if (source if name == "from" else to) not in values:
            return False
    return True


def holds(condition, source, to):
    known = {"other": source != to}
    return known[condition] if condition in known else fits(condition, source, to)


def for_route(text, source, to):
    """The text with only the parts, and the names, of one source and destination."""
    blocks = []
    for block in re.split(r"\n{2,}", text.strip()):
        when = re.match(r"@when (.+)\n", block)
        if when and not holds(when[1], source, to):
            continue
        blocks.append(block[when.end():] if when else block)
    # Lists that stood apart only because of their conditions are one list again.
    text = blocks[0]
    for before, block in zip(blocks, blocks[1:]):
        same = all(re.match(r"- |\d+\. ", b) for b in (before, block)) and before[0] == block[0] or (
            before[0].isdigit() and block[0].isdigit())
        text += ("\n" if same else "\n\n") + block
    words = {"from": SHORT[source], "to": SHORT[to], "source": source, "target": to, "file": "orders.yaml"}
    text = text.replace("](from.html)", f"]({source}.html)").replace("](to.html)", f"]({to}.html)")
    return re.sub(r"\{\{(from|to|source|target|file)\}\}", lambda m: words[m[1]], text)


def recorded(source, to):
    return json.loads((HERE / f"content/recorded/{source}-{to}.json").read_text())


def types_table(source, to):
    """What each type of the source becomes, as recorded."""
    rows = json.loads((HERE / "content/recorded/types.json").read_text())[f"{source}-{to}"]
    text = scenarios.TEXT | {"kafka"}  # What is written does not say its types.
    from_file, to_file = source in text, to in text
    names = SHORT
    head = ["Value in " + names[source], "Type set"] if from_file else ["Type in " + names[source], "Value"]
    if source == "excel":
        head = ["Cell in Excel", "Value"]
    head.append(("Written to " if to_file else "Cell written to " if to == "excel" else "Type in ") + names[to])
    tick = lambda t: f"`{t}`".replace("|", "\\|") if t else ""
    lines = ["| " + " | ".join(head) + " |", "|---|---|---|"]
    lines += ["| " + " | ".join(map(tick, row)) + " |" for row in rows]
    return table(lines).replace('class="table', 'class="table types', 1)


def pipeline_code(name, source, to):
    file, text = scenarios.pipeline(name, source, to)
    return code(f'yaml title="{file}"', text)


def of_route(name, source, to):
    """The part of a page that `@pair name` stands for."""
    if name == "yaml":
        return pipeline_code("all", source, to)
    if name == "types":
        return types_table(source, to)
    if name == "speed":
        return speed.show(source, to)
    return terminal(recorded(source, to)["all"][name])


def environment(source, to):
    """How to set the addresses that a pipeline takes from the environment, if it does."""
    known = scenarios.addresses(source, to)
    if not known:
        return []
    words = ("The address, with its password, comes" if len(known) == 1
             else "The addresses, with their passwords, come")
    lines = "\n".join(f"export {name}={address}" for name, address in known.items())
    return [("text", f"<p>{words} from the environment:</p>"), ("code", code('sh title="In your shell"', lines))]


def bullets(lines):
    ended = [line if line[-1] in ".:`" else line + "." for line in lines]
    # A line that ends in a colon introduces the ones after it.
    lead = next((i for i, line in enumerate(ended) if line.endswith(":")), len(ended))
    items = [f"<li>{inline(line)}</li>" for line in ended[:lead]]
    if lead < len(ended):
        under = "".join(f"<li>{inline(line)}</li>" for line in ended[lead + 1:])
        items.append(f"<li>{inline(ended[lead])}<ul>{under}</ul></li>")
    return '<ul class="accepts">' + "".join(items) + "</ul>"


def options(which, source, to):
    """Every setting that this source and destination take, with what each accepts."""
    merges, both = to not in scenarios.FILES, to not in scenarios.FILES and source not in scenarios.FILES
    rows = []

    def add(name, meaning, default, example, link, lines=None):
        left = f"If left out: {default}" if default else "Required"
        shown = " ".join(f"<code>{html.escape(line)}</code>" for line in example.split("\n"))
        lines = lines or accepts.of(name, source, to)
        given = "" if any(f"`{example}`" in line for line in lines) else f'<p class="left">Example: {shown}</p>'
        rows.append(f'<tr><th scope="row"><a href="{link}"><code>{name}</code></a></th>'
                    f"<td><p>{inline(meaning)}</p>{bullets(lines)}"
                    f'<p class="left">{inline(left)}</p>{given}</td></tr>')

    page = "pipeline-file.html#"
    if which == "stream":
        add("read", "What to read on each run.", "`full`",
            "read: resume" if source == "kafka" else "read: { cursor: updated_at }", page + "read")
        add("write", "How to write it.", "`merge` if there is a key, as a topic cannot be replaced" if to == "kafka"
            else "`replace` after a full read" + (", or else `merge`" if merges else ""),
            "write: merge" if merges else "write: append", page + "write")
        if merges:
            add("key", "The columns that identify a row, for `merge`.",
                "the key of the messages with `changes: true`, else none" if source == "kafka"
                else "the primary key of the source" if source not in (*scenarios.STORED, "iceberg") else f"`key` under `{source}`",
                "key: [order_id, line]", page + "key")
        add("columns", "Load only these columns.", "all of them", "columns: [id, name]", page + "columns")
        add("max_rejected", "How many bad rows to leave out of each table before the load fails.", "`0`, or `1000` with `errors`",
            "max_rejected: 100", page + "max-rejected")
        add("errors", "Whether to save the bad rows, and where.", "`false`", "errors: true", page + "errors")
        add("as", "Another name in the destination. Only under a table.", "the same name", "as: old_orders", page + "as")
        add("from", f"Settings of {SHORT[source]} for this table alone. Only under a table.", "those at the top of the file",
            scenarios.OWN[source], page + "from-and-to")
        if to in scenarios.OWN_TO:
            add("to", f"Settings of {SHORT[to]} for this table alone. Only under a table.",
                "those at the top of the file", scenarios.OWN_TO[to], page + "from-and-to")
    elif which == "load":
        if merges and to not in ("delta", "iceberg", "kafka"):
            add("together", "Whether the tables are loaded as one.", "`false`", "together: true", page + "together")
        if both:
            add("profile", "How often to commit.", "`auto`", "profile: large", page + "profile")
        add("parallelism", "How many lanes move data at a time.", "one for each processor core", "parallelism: 2",
            page + "parallelism")
        add("name", "The name under which the pipeline finds its saved place.", "the name of the file", "name: orders",
            page + "name")
        if "iceberg" in (source, to) or source in scenarios.STORED or to in scenarios.STORED:
            add("storage", "Logins and servers for files in a cloud or on the web. It stands at the top of the file.",
                "found where the tools of each cloud keep them", "storage: { s3://acme-lake: { region: eu-central-1 } }",
                "cloud.html#settings")
    else:
        connector, side = (source, "read") if which == "from" else (to, "write")
        for c, its, s in settings.load():
            if c == connector and its in (side, "both"):
                add(s["name"], s["meaning"], s.get("default"), s["example"], f"{c}.html#{its}-{slug(s['name'])}", s["accepts"])
    return ('<div class="table options"><table><thead><tr><th scope="col">Setting</th>'
            f'<th scope="col">What it does and accepts</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def guide(source, to):
    """Every scenario of a source and destination: its words, its file, and what running it prints."""
    texts = {}
    for part in re.split(r"(?m)^# ", (HERE / "content/scenarios.md").read_text())[1:]:
        name, rest = part.split("\n", 1)
        title, body = rest.split("\n", 1)
        texts[name] = title.removeprefix("title: "), body
    names, runs, out = scenarios.scenarios(source, to), recorded(source, to), []
    links = "".join(f'<li><a href="#{n}">{texts[n][0]}</a></li>' for n in names)
    out.append(("wide", f'<ul class="others">{links}</ul>'))
    for n in names:
        title, body = texts[n]
        if n == "history" and source == "sqlserver":
            title = "The history of changes"
        out.append(("h3", f'<h3 id="{n}">{title}</h3>'))
        out += render(for_route(body, source, to))[0]
        shown = pipeline_code(n, source, to)
        if n == "move":
            shown += code(f'sql title="In {SHORT[to]}"', scenarios.finish(to))
            shown += code('sql title="On both sides"', scenarios.COMPARE)
        run = runs[n]
        parts = f"<p>The first run</p>{terminal(run['run'])}"
        if "files" in run:
            parts += f"<p>What is in the folder of <code>orders</code></p>{terminal(run['files'])}"
        if "again" in run:
            next_ = "The next run adds the bad row to the topic again" if n == "save" and to == "kafka" else NEXT[n]
            parts += f"<p>{next_}</p>{terminal(run['again'])}"
        if "errors" in run:
            parts += f"<p>The rows that were saved, as they were</p>{terminal(run['errors'])}"
        both = "See both runs" if "again" in run else "See the run"
        out.append(("code", f'{shown}<details class="try"><summary>{both}</summary>{parts}</details>'))
    return out


CHANGED = "The next run, after one order was added, one changed and ten were deleted"
NEXT = {
    "all": "The next run loads everything again", "whole": "The next run loads everything again",
    "large": "The next run loads everything again", "columns": "The next run loads everything again",
    "rows": "The next run loads everything again", "folders": "The next run loads everything again",
    "split": "The next run loads everything again", "cloud": "The next run loads everything again",
    "values": "The next run, after a folder for another country was added",
    "keep": CHANGED, "changed": CHANGED, "new": CHANGED, "follow": CHANGED, "history": CHANGED,
    "added": "The next run, after one order was added",
    "files": "The next run, after one file with two rows was added",
    "update": "The next run, after one file with two rows was added",
    "one": "The next run, after one file was added",
    "skip": "The next run lists the bad row again",
    "save": "The next run saves the bad row again, once",
}


def matrix():
    """Links to all routes, a line for each source."""
    links = lambda s: "".join(
        f'<li><a href="{route(s, t)}" aria-label="{route_title(s, t)}">{SHORT[t]}</a></li>' for t in scenarios.NAMES)
    return ('<div class="matrix">'
            + "".join(f"<p>From {SHORT[s]} to</p><ul>{links(s)}</ul>" for s in scenarios.NAMES) + "</div>")


def routes(name):
    """The routes from and to one connector, for its page."""
    links = lambda pairs: " ".join(f'<li><a href="{route(s, t)}">{SHORT[t if s == name else s]}</a></li>' for s, t in pairs)
    return (f'<div class="routes"><p>From {SHORT[name]} to</p><ul class="others">{links((name, t) for t in scenarios.NAMES)}</ul>'
            f'<p>To {SHORT[name]} from</p><ul class="others">'
            + " ".join(f'<li><a href="{route(s, name)}">{SHORT[s]}</a></li>' for s in scenarios.NAMES) + "</ul></div>")


def failure(name):
    return terminal(json.loads((HERE / "content/recorded/failures.json").read_text())[name])


def example(connector, side, s):
    """One setting: its name and meaning, then an example and what it changes."""
    runs = json.loads((HERE / "content/recorded/settings.json").read_text()).get(s["key"])
    default = "Required." if "default" not in s else f"**If left out:** {s['default']}."
    out = [
        ("h3", f'<h3 id="{side}-{slug(s["name"])}"><code>{s["name"]}</code></h3>'),
        ("text", f"<p>{inline(s['meaning'])}</p>{bullets(s['accepts'])}<p>{inline(default)}</p>"),
    ]
    body = code("yaml part", settings.block(connector, side, s["with"]))
    if runs:
        before = "" if "file" not in s else code(
            {"sqlite": 'sql title="In app.db"', "excel": f'text title="The cells of {s["file"]}"',
             **dict.fromkeys(scenarios.TYPED, f'sql title="The rows of {s["file"]}"')}.get(
                connector, f'text title="{s["file"]}"'), s["sample"])
        body += (
            f'<details class="try"><summary>See what it changes</summary>{before}'
            f'<p>{s.get("label", "Without it")}</p>{terminal(runs["without"])}'
            f"<p>With it</p>{terminal(runs['with'])}</details>"
        )
    return out + [("code", body)]


def examples(connector, side):
    out, names = [], []
    for c, its, s in settings.load():
        if (c, its) == (connector, side):
            names.append(f'<a href="#{side}-{slug(s["name"])}">{s["name"]}</a>')
            out += example(connector, side, s)
    return [("wide", f'<p class="names">{" ".join(names)}</p>')] + out


def render(text, pair=None):
    """Returns the content as (kind, HTML), and the second-level headings as (id, text)."""
    kept = []

    def keep(m):
        kept.append(code(m[1], m[2]))
        return f"\0{len(kept) - 1}\0"

    text = re.sub(r"^```([^\n]*)\n(.*?)\n```$", keep, text, flags=re.M | re.S)
    if pair:
        text = for_route(text, *pair)
    out, headings = [], []
    for block in re.split(r"\n{2,}", text.strip()):
        lines = block.split("\n")
        if heading := re.fullmatch(r"(##+) (.+)", block):
            level, title = len(heading[1]), heading[2]
            title = inline(title)
            if level == 2:
                headings.append((slug(title), title))
            out.append((f"h{level}", f'<h{level} id="{slug(title)}">{title}</h{level}>'))
        elif block == "@environment":
            out += environment(*pair)
        elif part := re.fullmatch(r"@pair (\w+)", block):
            kind = "wide" if part[1] in ("types", "speed") else "code"
            out.append((kind, of_route(part[1], *pair)))
        elif part := re.fullmatch(r"@accepts (\w+)", block):
            out.append(("text", bullets(accepts.of(part[1]))))
        elif part := re.fullmatch(r"@options (\w+)", block):
            out.append(("wide", options(part[1], *pair)))
        elif block == "@guide":
            out += guide(*pair)
        elif part := re.fullmatch(r"@example (\w+)", block):
            out.append(("code", of_route(part[1], "postgres", "duckdb")))
        elif part := re.fullmatch(r"@speeds (read|write)", block):
            out.append(("wide", speed.overview(part[1])))
        elif part := re.fullmatch(r"@speed (\w+)", block):
            out.append(("wide", speed.connector(part[1])))
        elif failed := re.fullmatch(r"@failure ([\w-]+)", block):
            out.append(("code", failure(failed[1])))
        elif part := re.fullmatch(r"@support (\w+)", block):
            out.append(("wide", support.all_of_them() if part[1] == "all" else support.one(part[1], inline)))
        elif block == "@tools":
            out.append(("wide", table(speed.tools())))
        elif wanted := re.fullmatch(r"@settings (\w+) (\w+)", block):
            out += examples(wanted[1], wanted[2])
        elif block.startswith("<"):
            out.append(("code" if "steps" in lines[0] else "wide", block))
        elif stash := re.fullmatch(r"\0(\d+)\0", block):
            out.append(("code", kept[int(stash[1])]))
        elif output := re.fullmatch(r"@output ([\w-]+)", block):
            path = HERE / f"content/output/{output[1]}.txt"
            out.append(("code", terminal(path.read_text())))
        elif block.startswith("|"):
            out.append(("wide", table(lines)))
        elif block.startswith("> "):
            note = inline(" ".join(line[2:] for line in lines))
            out.append(("wide", f'<p class="note">{note}</p>'))
        elif re.match(r"- |\d+\. ", block):
            tag = "ul" if block[0] == "-" else "ol"
            items = re.split(r"^(?:- |\d+\. )", block, flags=re.M)[1:]
            items = "".join(f"<li>{inline(' '.join(i.split()))}</li>" for i in items)
            out.append(("text", f"<{tag}>{items}</{tag}>"))
        else:
            out.append(("text", f"<p>{inline(' '.join(lines))}</p>"))
    return out, headings


def arrange(blocks):
    """Puts code next to the words before it. A narrow screen shows one below the other."""
    rows, words, side = [], [], []

    def close():
        if words and side:
            rows.append(f'<div class="row pair"><div>{"".join(words)}</div>'
                        f'<div class="side">{"".join(side)}</div></div>')
        elif words or side:
            rows.append(f'<div class="row">{"".join(words + side)}</div>')
        words.clear()
        side.clear()

    for kind, block in blocks:
        if kind == "code":
            side.append(block)
            continue
        if side or kind in ("h2", "h3", "wide"):
            # A heading stays with what it is about.
            if not (kind == "wide" and len(words) == 1 and words[0].startswith("<h")):
                close()
        words.append(block)
        if kind == "wide":
            close()
    close()
    return "\n".join(rows)


def read(path):
    """A content file: `name: value` lines, a line of dashes, then the content."""
    head, body = path.read_text().split("\n---\n", 1)
    return dict(line.split(": ", 1) for line in head.splitlines()), body


# The eel

def eel():
    """A body that tapers along a curve, with its fins, spine, eye and heart."""
    points = [(-260, 300), (-60, 372), (190, 392), (440, 322), (690, 322), (910, 376),
              (1080, 300), (1215, 190), (1372, 166), (1520, 215)]
    curve = []
    for p in zip(points, points[1:], points[2:], points[3:]):
        for step in range(6):
            t = step / 6
            curve.append(tuple(
                0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                       + (3 * b - a - 3 * c + d) * t ** 3)
                for a, b, c, d in zip(*p)
            ))
    curve.append(points[-2])
    last = len(curve) - 1

    def beside(i, distance):
        """A point next to the curve: above it if the distance is positive."""
        (x0, y0), (x1, y1) = curve[max(i - 1, 0)], curve[min(i + 1, last)]
        length = math.hypot(x1 - x0, y1 - y0)
        return (curve[i][0] + (y1 - y0) / length * distance,
                curve[i][1] - (x1 - x0) / length * distance)

    def half(i):
        """Half the thickness: thin at the tail, full behind the head, narrow at the snout."""
        along = i / last
        snout = max((along - 0.87) / 0.13, 0)
        return (6 + 25 * min(along / 0.8, 1) ** 0.9) * (1 - 0.72 * snout ** 1.7)

    def fin(i, start, height):
        """Fins rise gently and run on to the tail."""
        return height * min(max(start - i / last, 0) / 0.1, 1) ** 0.7

    def path(line):
        """Curves through the middle of each segment."""
        d = f"M{line[0][0]:.1f} {line[0][1]:.1f}"
        for a, b in zip(line[1:], line[2:]):
            d += f"Q{a[0]:.1f} {a[1]:.1f} {(a[0] + b[0]) / 2:.1f} {(a[1] + b[1]) / 2:.1f}"
        return d + f"L{line[-1][0]:.1f} {line[-1][1]:.1f}"

    def around(above, below):
        every = range(last + 1)
        nose = (curve[-1][0] + 14, curve[-1][1] + 4)
        upper = [beside(i, above(i)) for i in every]
        lower = [beside(i, -below(i)) for i in every]
        return path(upper + [nose] + lower[::-1]) + "z"

    def spot(i, distance):
        x, y = beside(i, distance)
        return f'cx="{x:.0f}" cy="{y:.0f}"'

    x, y = beside(last - 7, -16)
    return {
        "body": around(half, half),
        "fins": around(lambda i: half(i) + fin(i, 0.7, 15), lambda i: half(i) + fin(i, 0.52, 12)),
        "inner": around(lambda i: half(i) * 0.42, lambda i: half(i) * 0.42),
        "spine": path(curve[:-3]),
        "side": f"M{x:.0f} {y:.0f}q-34 2-52 26 34 6 52-26z",
        "eye": spot(last - 2, 5),
        "heart": spot(last - 5, -11),
    }


# Pages

def menu(current, headings, pages, source=None):
    out = ""
    for group, names in GROUPS.items():
        items = ""
        for name in names:
            here = ' aria-current="page"' if name == current else ""
            inner = ""
            if here and len(headings) > 1:
                inner = f'<ul class="parts">{parts(headings)}</ul>'
            title = pages[name][0].get("menu", pages[name][0]["title"])
            items += f'<li><a href="{name}.html"{here}>{title}</a>{inner}</li>'
        out += f"<p>{group}</p><ul>{items}</ul>"
        if group == "Start":
            out += "<p>Load data</p>"
            for s in scenarios.NAMES:
                items = ""
                for t in scenarios.NAMES:
                    here = ' aria-current="page"' if f"{s}-to-{t}" == current else ""
                    inner = f'<ul class="parts">{parts(headings)}</ul>' if here else ""
                    items += f'<li><a href="{route(s, t)}"{here}>to {SHORT[t]}</a>{inner}</li>'
                out += f'<details{" open" if s == source else ""}><summary>From {SHORT[s]}</summary><ul>{items}</ul></details>'
    return out


def parts(headings):
    return "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in headings)


def shelf(pages):
    """Every page with what it is about, for the first page."""
    out = ""
    for group, names in GROUPS.items():
        links = "".join(
            f'<li><a href="{n}.html">{pages[n][0].get("menu", pages[n][0]["title"])}</a> '
            f'<span>{pages[n][0]["about"]}</span></li>'
            for n in names if n != "index"
        )
        out += f"<section><h2>{group}</h2><ul>{links}</ul></section>"
    return f'<div class="shelf">{out}</div>'


def fill(template, values):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], template)


def picker(source, to):
    """The title of a route: choosing another source or destination opens its page."""
    def choices(value):
        return "".join(f'<option value="{n}"{" selected" if n == value else ""}>{t}</option>' for n, t in SHORT.items())

    return (
        f'<h1 class="pick" aria-label="{route_title(source, to)}">'
        f'<label class="f"><small>Source</small><select id="from" autocomplete="off">{choices(source)}</select></label> '
        f'<span>to</span> '
        f'<label class="t"><small>Destination</small><select id="to" autocomplete="off">{choices(to)}</select></label></h1>'
    )


def plain(markup):
    markup = re.sub(r"<(pre|table|figure)\b.*?</\1>|<p class=\"cmd\">.*?</p>", " ", markup, flags=re.S)
    markup = re.sub(r"</?(?:a|code|em|strong|b|span)\b[^>]*>", "", markup)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def write_search(found):
    """Every part of every page: address, page, title, and its words."""
    text = json.dumps(found, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (DIST / "assets/search-index.js").write_text(f"found({text});\n")


def hero(source, to):
    """The first words of the landing page, with the example that follows them."""
    def word(side, name, value):
        items = "".join(f'<option value="{n}"{" selected" if n == value else ""}>{t}</option>' for n, t in SHORT.items())
        return (f'<label class="roll {side}"><span class="slot"><span>{SHORT[value]}</span></span>'
                f'<select id="{side}" aria-label="{name}" autocomplete="off">{items}</select></label>')

    files = {s: {t: highlight(scenarios.pipeline("all", s, t)[1], "yaml") for t in scenarios.NAMES} for s in scenarios.NAMES}
    text = json.dumps({"names": SHORT, "files": files}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return {
        "source": word("from", "Source", source), "destination": word("to", "Destination", to),
        "example": pipeline_code("all", source, to), "route": f"docs/{route(source, to)}",
        "routename": route_title(source, to),
        "routes": f'<script type="application/json" id="routes">{text}</script>',
    }


def main():
    parser = argparse.ArgumentParser(description="Build the website into dist.")
    parser.add_argument("--root", default="./", help="where the site lives on its server")
    root = parser.parse_args().root

    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(HERE / "assets", DIST / "assets")
    (DIST / "docs").mkdir()
    layout = (HERE / "content/layout.html").read_text()
    for path in DIST.glob("assets/*.css"):
        path.write_text(re.sub(r"\s*\n\s*", "\n", path.read_text()))
    for path in DIST.glob("assets/*.js"):
        path.write_text(re.sub(r"(?m)^\s*//.*\n", "", path.read_text()))
    css = (DIST / "assets/style.css").read_text()

    def write(path, base, meta, main, styles=None):
        styles = styles or f'<link rel="stylesheet" href="{base}assets/style.css">'
        values = {"base": base, "main": main, "styles": styles, **meta}
        (DIST / path).write_text(fill(layout, values))

    meta, body = read(HERE / "content/index.html")
    body = re.sub(r"^```([^\n]*)\n(.*?)\n```$", lambda m: code(m[1], m[2]), body, flags=re.M | re.S)
    write("index.html", "", meta, fill(body, {**eel(), **hero("postgres", "duckdb")}))

    pages = {name: read(HERE / f"content/docs/{name}.md") for name in DOCS}
    template = (HERE / "content/docs.html").read_text()
    sheets = "".join(
        f'<link rel="stylesheet" href="../assets/{name}.css">\n' for name in ("style", "docs")
    )

    def write_page(name, meta, content, headings, around, source=None):
        toc = ""
        if len(headings) > 1 and name != "index":
            toc = (f'<nav class="toc" aria-label="On this page"><p>On this page</p>'
                   f"<ul>{parts(headings)}</ul></nav>")
        main = fill(template, {
            "menu": menu(name, headings if name != "index" else [], pages, source),
            "content": content,
            "toc": toc,
            "around": around,
            "script": '<script src="../assets/route.js" defer></script>' if source else "",
        })
        write(f"docs/{name}.html", "../", {**meta, "title": f'{meta["title"]} | Elver docs'}, main, sheets)

    index = []
    for i, name in enumerate(DOCS):
        meta, text = pages[name]
        text = text.replace("{{shelf}}", shelf(pages)).replace("{{matrix}}", matrix())
        blocks, headings = render(text.replace("{{routes}}", routes(name) if name in SHORT else ""))
        content = arrange(blocks)
        if name != "index":
            index.append([f"{name}.html", meta["title"], "", plain(inline(meta["lead"]))])
            for part in re.split(r"(?=<h[23] id=)", content)[1:]:
                at, title = re.match(r'<h[23] id="([^"]*)">(.*?)</h', part).groups()
                title = plain(title) + (" (change data capture)" if at == "cdc" else "")
                index.append([f"{name}.html#{at}", meta["title"], title, plain(re.sub(r"^<h.*?</h\d>", "", part))])
        content = f'<h1>{meta["title"]}</h1>\n<p class="lead">{inline(meta["lead"])}</p>\n{content}'
        around = ""
        for at, rel, word in [(i - 1, "prev", "Previous"), (i + 1, "next", "Next")]:
            if 0 <= at < len(DOCS):
                around += (f'<a rel="{rel}" href="{DOCS[at]}.html"><span>{word}</span> '
                           f'{pages[DOCS[at]][0]["title"]}</a>')
        write_page(name, meta, content, headings, around)

    text = (HERE / "content/pair.md").read_text()
    for source, to in scenarios.pairs():
        title = route_title(source, to)
        meta = {
            "title": title, "kind": "docs",
            "description": f"Load data from {SHORT[source]} to {SHORT[to]} with Elver: an example, every setting, speed, limits and a guide.",
        }
        blocks, headings = render(text, (source, to))
        write_page(f"{source}-to-{to}", meta, picker(source, to) + arrange(blocks), headings, "", source)
        ways = ", ".join(scenarios.label(n, source) for n in scenarios.scenarios(source, to))
        if source in scenarios.FOLLOWED:
            ways += ". CDC (change data capture)"
        index.append([route(source, to), title, "", f"Example, settings, speed, limits and guide: {ways}."])

    write_search(index)

    # Shown at any address, so its styles travel with it.
    meta, body = read(HERE / "content/404.html")
    inlined = css.replace("url(recursive", f"url({root}assets/recursive")
    write("404.html", root, meta, fill(body, {"base": root}), f"<style>{inlined}</style>")


if __name__ == "__main__":
    main()
