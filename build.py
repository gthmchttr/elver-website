#!/usr/bin/env python3
"""Builds the website into dist. Needs only the Python standard library.

    python3 build.py [--root /path/on/the/server/]

--root is used by the 404 page alone, which a server may show at any depth.
"""

import argparse
import html
import math
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIST = HERE / "dist"

# In reading order. The sidebar and the previous and next links follow it.
DOCS = [
    "index",
    "install",
    "first-pipeline",
    "pipeline-file",
    "loading",
    "connectors",
    "building-a-connector",
    "glossary",
]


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
            parts[i] = f"<code>{html.escape(part, quote=False)}</code>"
        else:
            parts[i] = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", part)
    text = "".join(parts)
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


def render(text):
    """Returns the HTML and the second-level headings as (id, text)."""
    kept = []

    def keep(m):
        kept.append(code(m[1], m[2]))
        return f"\0{len(kept) - 1}\0"

    text = re.sub(r"^```([^\n]*)\n(.*?)\n```$", keep, text, flags=re.M | re.S)
    out, headings = [], []
    for block in re.split(r"\n{2,}", text.strip()):
        lines = block.split("\n")
        if heading := re.fullmatch(r"(##+) (.+)", block):
            level, title = len(heading[1]), inline(heading[2])
            if level == 2:
                headings.append((slug(title), title))
            out.append(f'<h{level} id="{slug(title)}">{title}</h{level}>')
        elif stash := re.fullmatch(r"\0(\d+)\0", block):
            out.append(kept[int(stash[1])])
        elif block.startswith("|"):
            out.append(table(lines))
        elif block.startswith("> "):
            out.append(f'<p class="note">{inline(" ".join(l[2:] for l in lines))}</p>')
        elif re.match(r"- |\d+\. ", block):
            tag = "ul" if block[0] == "-" else "ol"
            items = re.split(r"^(?:- |\d+\. )", block, flags=re.M)[1:]
            items = "".join(f"<li>{inline(' '.join(i.split()))}</li>" for i in items)
            out.append(f"<{tag}>{items}</{tag}>")
        elif block.startswith("<"):
            out.append(re.sub(r"\0(\d+)\0", lambda m: kept[int(m[1])], block))
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return "\n".join(out), headings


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
    items = []
    for name in DOCS:
        here = ' aria-current="page"' if name == current else ""
        inner = ""
        if here and len(headings) > 1:
            links = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in headings)
            inner = f"<ul>{links}</ul>"
        items.append(f'<li><a href="{name}.html"{here}>{pages[name][0]["title"]}</a>{inner}</li>')
    return f"<ul>{''.join(items)}</ul>"


def fill(template, values):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], template)


def main():
    parser = argparse.ArgumentParser(description="Build the website into dist.")
    parser.add_argument("--root", default="./", help="where the site lives on its server")
    root = parser.parse_args().root

    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(HERE / "assets", DIST / "assets")
    (DIST / "docs").mkdir()
    layout = (HERE / "content/layout.html").read_text()
    css = re.sub(r"\s*\n\s*", "\n", (HERE / "assets/style.css").read_text())
    (DIST / "assets/style.css").write_text(css)
    script = re.sub(r"(?m)^\s*//.*\n", "", (HERE / "assets/site.js").read_text())
    (DIST / "assets/site.js").write_text(script)

    def write(path, base, meta, main, styles=None):
        styles = styles or f'<link rel="stylesheet" href="{base}assets/style.css">'
        values = {"base": base, "main": main, "styles": styles, **meta}
        (DIST / path).write_text(fill(layout, values))

    meta, body = read(HERE / "content/index.html")
    body = re.sub(r"^```([^\n]*)\n(.*?)\n```$", lambda m: code(m[1], m[2]), body, flags=re.M | re.S)
    write("index.html", "", meta, fill(body, eel()))

    pages = {name: read(HERE / f"content/docs/{name}.md") for name in DOCS}
    template = (HERE / "content/docs.html").read_text()
    for i, name in enumerate(DOCS):
        meta, text = pages[name]
        content, headings = render(text)
        around = ""
        for at, rel, word in [(i - 1, "prev", "Previous"), (i + 1, "next", "Next")]:
            if 0 <= at < len(DOCS):
                around += (f'<a rel="{rel}" href="{DOCS[at]}.html"><span>{word}</span> '
                           f'{pages[DOCS[at]][0]["title"]}</a>')
        main = fill(template, {
            "menu": menu(name, headings, pages),
            "title": meta["title"],
            "content": content,
            "around": around,
        })
        page = {**meta, "title": f'{meta["title"]} | Elver docs'}
        write(f"docs/{name}.html", "../", page, main)

    # Shown at any address, so its styles travel with it.
    meta, body = read(HERE / "content/404.html")
    inlined = css.replace("url(recursive", f"url({root}assets/recursive")
    write("404.html", root, meta, fill(body, {"base": root}), f"<style>{inlined}</style>")


if __name__ == "__main__":
    main()
