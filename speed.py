"""The graph and the table of how long loads take, from content/speed.json."""

import html
import json
import pathlib

import scenarios

DATA = json.loads((pathlib.Path(__file__).parent / "content/speed.json").read_text())
WIDTH, HEIGHT, LEFT, RIGHT, TOP, BOTTOM = 720, 340, 46, 150, 14, 40


def short(n):
    return "6M" if n > 6_000_000 else f"{n // 1_000_000}M" if n >= 1_000_000 else f"{n // 1000}K"


def seconds(t):
    return f"{t:.1f} s" if t < 60 else f"{int(t // 60)} min {round(t % 60)} s"


def rate(r):
    return f"{r / 1e6:.2f}M" if r >= 1e6 else f"{round(r / 1000)}K"


def ticks(top):
    step = next(s for s in (50_000, 100_000, 200_000, 500_000, 1_000_000, 2_000_000) if top / s <= 5)
    return [i * step for i in range(int(top / step) + 2)]


def show(source, to):
    runs = DATA["routes"][f"{source}-{to}"]
    names = {"csv": "CSV", "json": "JSON"}
    title = f"{names.get(source, scenarios.NAMES[source])} to {names.get(to, scenarios.NAMES[to])}"
    lines = {tool: [(r["rows"], r["rows"] / r["wall"]) for r in found] for tool, found in runs.items()}
    marks = ticks(max(v for line in lines.values() for _, v in line))
    most, last = marks[-1], max(DATA["sizes"])
    x = lambda n: LEFT + (WIDTH - LEFT - RIGHT) * n / last
    y = lambda v: HEIGHT - BOTTOM - (HEIGHT - TOP - BOTTOM) * v / most
    out = [f'<svg viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="Rows per second by table size, {title}. '
           'The table below has the numbers.">']
    for m in marks:
        out.append(f'<path class="grid" d="M{LEFT} {y(m):.1f}H{WIDTH - RIGHT}"/>'
                   f'<text x="{LEFT - 8}" y="{y(m) + 4:.1f}" text-anchor="end">{rate(m) if 0 < m < 1e6 else f"{m / 1e6:g}M" if m else 0}</text>')
    for n in DATA["sizes"]:
        out.append(f'<text x="{x(n):.1f}" y="{HEIGHT - BOTTOM + 20}" text-anchor="middle">{short(n)}</text>')
    out.append(f'<text x="{(LEFT + WIDTH - RIGHT) / 2:.0f}" y="{HEIGHT - 2}" text-anchor="middle">rows in the table</text>')
    order = sorted(lines, key=lambda t: t == "Elver")
    for tool in order:
        points = [(x(n), y(v)) for n, v in lines[tool]]
        look = "elver" if tool == "Elver" else "other"
        out.append(f'<g class="{look}"><path d="M' + "L".join(f"{a:.1f} {b:.1f}" for a, b in points) + '"/>'
                   + "".join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="4"/>' for a, b in points) + "</g>")
    # Names at the ends of the lines, moved apart where they would touch.
    ends = sorted([y(line[-1][1]), x(line[-1][0]), tool] for tool, line in lines.items())
    places = [e[0] for e in ends]
    for _ in range(50):
        for i in range(1, len(places)):
            if places[i] - places[i - 1] < 17:
                middle = (places[i] + places[i - 1]) / 2
                places[i - 1], places[i] = middle - 8.5, middle + 8.5
        if places[-1] > HEIGHT - BOTTOM + 2:
            places[-1] = HEIGHT - BOTTOM + 2
    for (at, end, tool), place in zip(ends, places):
        look = ' class="us"' if tool == "Elver" else ""
        out.append(f'<path class="lead-line" d="M{end + 6:.1f} {at:.1f}L{WIDTH - RIGHT + 14} {place:.1f}"/>'
                   f'<text{look} x="{WIDTH - RIGHT + 18}" y="{place + 4:.1f}">{tool}</text>')
    edges = [x(0)] + [(x(a) + x(b)) / 2 for a, b in zip(DATA["sizes"], DATA["sizes"][1:])] + [WIDTH - RIGHT + 6]
    for n, a, b in zip(DATA["sizes"], edges, edges[1:]):
        rows = sorted(((r["wall"], tool) for tool, found in runs.items() for r in found if r["rows"] == n))
        tip = f"<b>{n:,} rows</b>" + "".join(
            f'<span{" class=us" if tool == "Elver" else ""}>{tool} <i>{seconds(t)}</i></span>' for t, tool in rows)
        out.append(f'<g class="at" data-at="{n}"><path d="M{x(n):.1f} {TOP}V{HEIGHT - BOTTOM}"/></g>'
                   f'<rect x="{a:.1f}" y="{TOP}" width="{b - a:.1f}" height="{HEIGHT - TOP - BOTTOM}" tabindex="0" '
                   f'data-at="{n}" data-tip="{html.escape(tip)}" aria-label="{n:,} rows"/>')
    out.append("</svg>")
    head = "".join(f'<th scope="col">{short(n)} rows</th>' for n in DATA["sizes"])
    body = ""
    full = lambda tool: {r["rows"]: r for r in runs[tool]}
    for tool in sorted(runs, key=lambda t: (last not in full(t), full(t).get(last, runs[t][-1])["wall"])):
        found = full(tool)
        times = "".join(f"<td>{seconds(found[n]['wall']) if n in found else 'over 2.5 min'}</td>" for n in DATA["sizes"])
        big = found.get(last)
        cost = f"<td>{seconds(big['cpu'])}</td><td>{round(big['peak'] / 10) * 10:,} MB</td>" if big else "<td></td><td></td>"
        look = ' class="us"' if tool == "Elver" else ""
        body += f'<tr{look}><th scope="row">{tool}</th>{times}{cost}</tr>'
    return (
        f'<figure class="graph"><figcaption><b>{title}: rows per second.</b> Higher is faster.</figcaption>'
        f'<div class="plot" tabindex="0" role="region" aria-label="Graph">{"".join(out)}</div><div class="tip" hidden></div></figure>'
        '<div class="table numbers" tabindex="0" role="region" aria-label="Table"><table><thead><tr>'
        f'<th scope="col">Time to load</th>{head}<th scope="col">CPU, 6M</th><th scope="col">Memory, 6M</th></tr></thead>'
        f"<tbody>{body}</tbody></table></div>"
    )


def overview(address):
    """The time of the largest table on every route, next to the fastest other tool."""
    last, rows = max(DATA["sizes"]), ""
    short_names = {**scenarios.NAMES, "csv": "CSV", "json": "JSON"}
    for source, to in scenarios.pairs():
        runs = {tool: r["wall"] for tool, found in DATA["routes"][f"{source}-{to}"].items() for r in found if r["rows"] == last}
        ours = runs.pop("Elver")
        time, tool = min((t, name) for name, t in runs.items())
        cells = [seconds(ours), f"{seconds(time)}, {tool}"]
        best = 0 if ours <= time else 1
        cells[best] = f"<b>{cells[best]}</b>"
        rows += (f'<tr><th scope="row"><a href="{address(source, to)}#speed">{short_names[source]} to {short_names[to]}</a></th>'
                 f"<td>{cells[0]}</td><td>{cells[1]}</td></tr>")
    return ('<div class="table numbers" tabindex="0" role="region" aria-label="Table"><table><thead><tr>'
            '<th scope="col">6 million rows</th><th scope="col">Elver</th><th scope="col">Fastest other tool</th>'
            f"</tr></thead><tbody>{rows}</tbody></table></div>")


def tools():
    return ["| Tool | Version | How it was used |", "|---|---|---|"] + [
        f"| {name} | {version} | {how} |" for name, version, how in DATA["tools"]]
