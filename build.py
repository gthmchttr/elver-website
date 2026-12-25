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

import scenarios
import settings
import speed

HERE = Path(__file__).resolve().parent
DIST = HERE / "dist"

# In reading order. The menu and the previous and next links follow it.
GROUPS = {
    "Start": ["index", "install", "first-pipeline"],
    "Guides": [
        "copy-a-database",
        "load-only-new",
        "follow-postgres",
        "load-files",
        "schedule",
        "before-you-go-live",
        "troubleshooting",
    ],
    "Reference": ["commands", "pipeline-file", "connectors", "types", "speed"],
    "Connectors": ["csv", "duckdb", "json", "postgres", "sqlite"],
    "Inside Elver": ["loading", "building-a-connector", "glossary"],
}
DOCS = [name for names in GROUPS.values() for name in names]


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
            ("k", r"[\w.*\"]+(?=:(?:\s|$))"),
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


# What depends on the choice of source, destination and scenario

DEFAULT = {"from": "postgres", "to": "duckdb", "scenario": "all"}
SETS = {
    "files": ["csv", "json"],
    "databases": ["duckdb", "postgres", "sqlite"],
}
FILLED = {
    "from": "Postgres", "to": "DuckDB", "source": "postgres", "target": "duckdb",
    "file": "orders.yaml", "scenario": scenarios.LABELS["all"],
}


def condition(text):
    """`from=files scenario=all,new` as a dictionary of lists."""
    out = {}
    for part in text.split():
        name, values = part.split("=")
        values = [v for value in values.split(",") for v in (SETS.get(value, [value]) if name != "scenario" else [value])]
        known = scenarios.LABELS if name == "scenario" else scenarios.NAMES
        if name not in ("from", "to", "either", "scenario") or set(values) - set(known):
            raise ValueError(f"unknown condition: {text}")
        out[name] = values
    return out


def fits(when, choice):
    return all(
        choice[name] in values if name != "either"
        else choice["from"] in values or choice["to"] in values
        for name, values in when.items()
    )


def attribute(when):
    value = html.escape(json.dumps(when, separators=(",", ":")), quote=True)
    hidden = "" if fits(when, DEFAULT) else " hidden"
    return f' data-when="{value}"', hidden


def label(when):
    """For whom a part is, as its note under More."""
    def some(values):
        for name, members in SETS.items():
            if sorted(values) == members:
                return name
        return " or ".join(scenarios.NAMES[v] for v in values)

    out = []
    if "from" in when:
        out.append(f"from {some(when['from'])}")
    if "to" in when:
        out.append(f"to {some(when['to'])}")
    if "either" in when:
        out.append(f"with {some(when['either'])}")
    if "scenario" in when and len(when["scenario"]) < 4:
        out.append(" or ".join(scenarios.LABELS[v] for v in when["scenario"]))
    return ", ".join(out)


def recorded(source, to):
    return json.loads((HERE / f"content/recorded/{source}-{to}.json").read_text())


def shown(source, to, scenario, runs):
    """Everything that a page can show of one choice, as HTML."""
    file, text = scenarios.pipeline(scenario, source, to)
    out = {name: terminal(run) for name, run in runs.items()}
    return {"file": file, "yaml": code(f'yaml title="{file}"', text), **out}


def types_table(source, to):
    """What each type of the source becomes, as recorded."""
    rows = json.loads((HERE / "content/recorded/types.json").read_text())[f"{source}-{to}"]
    from_file, to_file = source in scenarios.FILES, to in scenarios.FILES
    names = {**scenarios.NAMES, "csv": "CSV", "json": "JSON"}
    head = ["Value in " + names[source], "Type set"] if from_file else ["Type in " + names[source], "Value"]
    head.append(("Written to " if to_file else "Type in ") + names[to])
    tick = lambda t: f"`{t}`".replace("|", "\\|") if t else ""
    lines = ["| " + " | ".join(head) + " |", "|---|---|---|"]
    lines += ["| " + " | ".join(map(tick, row)) + " |" for row in rows]
    return table(lines)


def of_pair(source, to):
    """What depends on the source and the destination alone."""
    return {"types": types_table(source, to), "speed": speed.show(source, to)}


def failure(name):
    return terminal(json.loads((HERE / "content/recorded/failures.json").read_text())[name])


def chosen(name):
    """The place of a part of the choice, with what it is before anybody chose."""
    runs = recorded(DEFAULT["from"], DEFAULT["to"])["all"]
    default = shown(DEFAULT["from"], DEFAULT["to"], "all", runs)
    default |= of_pair(DEFAULT["from"], DEFAULT["to"])
    return f'<div data-show="{name}">{default[name]}</div>'


def named(text):
    """`{{to}}` and the like, which follow the choice."""
    return re.sub(
        r"\{\{(\w+)\}\}",
        lambda m: f'<span data-name="{m[1]}">{FILLED[m[1]]}</span>' if m[1] in FILLED else m[0],
        text,
    )


def example(connector, side, s):
    """One setting: its name and meaning, then an example and what it changes."""
    runs = json.loads((HERE / "content/recorded/settings.json").read_text()).get(s["key"])
    default = "Required." if "default" not in s else f"**If left out:** {s['default']}."
    out = [
        ("h3", f'<h3 id="{side}-{slug(s["name"])}"><code>{s["name"]}</code></h3>'),
        ("text", f"<p>{inline(s['meaning'])}</p><p>{inline(default)}</p>"),
    ]
    body = code("yaml part", settings.block(connector, side, s["with"]))
    if runs:
        before = "" if "file" not in s else code(
            f'text title="{s["file"]}"' if connector != "sqlite" else 'sql title="In app.db"', s["sample"])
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


def render(text):
    """Returns the content as (kind, HTML), and the second-level headings as (id, text)."""
    kept = []

    def keep(m):
        kept.append(code(m[1], m[2]))
        return f"\0{len(kept) - 1}\0"

    text = re.sub(r"^```([^\n]*)\n(.*?)\n```$", keep, text, flags=re.M | re.S)
    out, headings = [], []
    for block in re.split(r"\n{2,}", text.strip()):
        when = re.match(r"@when (.+)\n", block)
        block = block[when.end():] if when else block
        lines = block.split("\n")
        before = len(out)
        if heading := re.fullmatch(r"(##+) (.+)", block):
            level, title = len(heading[1]), heading[2]
            asked = re.search(r" \{when: (.+)\}$", title)
            title = inline(title[: asked.start()] if asked else title)
            if level == 2:
                headings.append((slug(title), title))
                out.append(("section", condition(asked[1]) if asked else {}))
                before += 1
            out.append((f"h{level}", f'<h{level} id="{slug(title)}">{title}</h{level}>'))
        elif choice := re.fullmatch(r"@choice (\w+)", block):
            kind = "wide" if choice[1] in ("types", "speed") else "code"
            out.append((kind, chosen(choice[1])))
        elif failed := re.fullmatch(r"@failure ([\w-]+)", block):
            out.append(("code", failure(failed[1])))
        elif block == "@tools":
            out.append(("wide", table(speed.tools())))
        elif wanted := re.fullmatch(r"@settings (\w+) (\w+)", block):
            out += examples(wanted[1], wanted[2])
        elif block.startswith("<"):
            out.append(("wide", re.sub(r"\{\{choice (\w+)\}\}", lambda m: chosen(m[1]), block)))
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
        if when:
            data, hidden = attribute(condition(when[1]))
            out[before:] = [(kind, f"<div{data}{hidden}>{part}</div>") for kind, part in out[before:]]
    return [(kind, part if kind == "section" else named(part)) for kind, part in out], headings


def sections(blocks):
    """The parts of a page, each with its rows, and for whom each is."""
    out = ""
    groups = [[None, []]]
    for kind, block in blocks:
        if kind == "section":
            groups.append([block, []])
        else:
            groups[-1][1].append((kind, block))
    for when, group in groups:
        if when is None:
            out += arrange(group)
            continue
        data = f'{attribute(when)[0]} data-for="{label(when)}"' if when else ""
        out += f"\n<section{data}>{arrange(group)}</section>"
    return out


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

def menu(current, headings, pages):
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


def picker(needs):
    """The sentence that says what to load, with the choice already made."""
    def options(names, value):
        return "".join(
            f'<option value="{n}"{" selected" if n == value else ""}>{t}</option>'
            for n, t in names.items()
        )

    source, to, scenario = DEFAULT.values()
    names = {n: scenarios.LABELS[n] for n in scenarios.scenarios(source, to)}
    return (
        f'<label class="f">Load from <select id="from">{options(scenarios.NAMES, source)}</select></label> '
        f'<label class="t">to <select id="to">{options(scenarios.NAMES, to)}</select></label>, '
        f'<label><select id="scenario" aria-label="What to load">{options(names, scenario)}</select></label>'
    )


# Which scenario is the closest when a source or destination does not have the one chosen.
NEAR = {
    "changed": ["update", "follow", "files", "new"],
    "new": ["files", "history", "changed"],
    "follow": ["changed", "update", "files", "new"],
    "history": ["new", "files"],
    "files": ["new", "changed"],
    "update": ["changed", "files", "new"],
    "one": ["whole", "all"],
    "whole": ["one", "all"],
}


def plain(markup):
    markup = re.sub(r"<(pre|table|figure)\b.*?</\1>|<p class=\"cmd\">.*?</p>", " ", markup, flags=re.S)
    markup = re.sub(r"</?(?:a|code|em|strong|b|span)\b[^>]*>", "", markup)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def write_search(found):
    """Every part of every page: address, page, title, and its words."""
    text = json.dumps(found, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (DIST / "assets/search-index.js").write_text(f"found({text});\n")


def write_choices():
    """One file for each source and destination, loaded when somebody chooses them."""
    (DIST / "assets/choices").mkdir()
    for source, to in scenarios.pairs():
        runs = recorded(source, to)
        data = {n: shown(source, to, n, runs[n]) for n in scenarios.scenarios(source, to)}
        data["pair"] = of_pair(source, to)
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        (DIST / f"assets/choices/{source}-{to}.js").write_text(f'elver("{source}-{to}",{text});\n')
    tables = {
        "names": scenarios.NAMES,
        "labels": scenarios.LABELS,
        "possible": {s: {t: scenarios.scenarios(s, t) for t in scenarios.NAMES} for s in scenarios.NAMES},
        "near": NEAR,
        "common": DEFAULT,
    }
    path = DIST / "assets/choice.js"
    path.write_text(path.read_text().replace("{{tables}}", json.dumps(tables, separators=(",", ":"))))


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
    write("index.html", "", meta, fill(body, eel()))

    pages = {name: read(HERE / f"content/docs/{name}.md") for name in DOCS}
    template = (HERE / "content/docs.html").read_text()
    sheets = "".join(
        f'<link rel="stylesheet" href="../assets/{name}.css">\n' for name in ("style", "docs")
    )
    write_choices()
    index = []
    for i, name in enumerate(DOCS):
        meta, text = pages[name]
        blocks, headings = render(text.replace("{{shelf}}", shelf(pages)))
        content = sections(blocks)
        if name != "index":
            index.append([f"{name}.html", meta["title"], "", plain(inline(meta["lead"]))])
            for part in re.split(r"(?=<h[23] id=)", content)[1:]:
                at, title = re.match(r'<h[23] id="([^"]*)">(.*?)</h', part).groups()
                index.append([f"{name}.html#{at}", meta["title"], plain(title), plain(re.sub(r"^<h.*?</h\d>", "", part))])
        needs = condition(meta["needs"]) if "needs" in meta else {}
        picks = any(f"data-{x}" in content for x in ("show", "when", "name"))
        lead = f'<p class="lead">{inline(meta["lead"])}</p>' if "lead" in meta else ""
        if name == "index":
            content = f'<h1 class="pick">{picker(needs)}</h1>{content}'
        else:
            bar = (f'<div class="bar"><p class="pick">{picker(needs)}</p>'
                   '<p id="adapted" hidden></p></div>') if picks else ""
            content = f'<h1>{meta["title"]}</h1>\n{lead}\n{bar}{content}'
        around = ""
        for at, rel, word in [(i - 1, "prev", "Previous"), (i + 1, "next", "Next")]:
            if 0 <= at < len(DOCS):
                around += (f'<a rel="{rel}" href="{DOCS[at]}.html"><span>{word}</span> '
                           f'{pages[DOCS[at]][0]["title"]}</a>')
        toc = ""
        if len(headings) > 1 and name != "index":
            toc = (f'<nav class="toc" aria-label="On this page"><p>On this page</p>'
                   f"<ul>{parts(headings)}</ul></nav>")
        main = fill(template, {
            "menu": menu(name, headings if name != "index" else [], pages),
            "needs": html.escape(json.dumps(needs, separators=(",", ":"))),
            "content": content,
            "toc": toc,
            "around": around,
            "script": '<script id="choice-js" src="../assets/choice.js" defer></script>' if picks else "",
        })
        page = {**meta, "title": f'{meta["title"]} | Elver docs'}
        write(f"docs/{name}.html", "../", page, main, sheets)

    write_search(index)

    # Shown at any address, so its styles travel with it.
    meta, body = read(HERE / "content/404.html")
    inlined = css.replace("url(recursive", f"url({root}assets/recursive")
    write("404.html", root, meta, fill(body, {"base": root}), f"<style>{inlined}</style>")


if __name__ == "__main__":
    main()
