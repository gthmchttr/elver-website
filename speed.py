"""The graph and the table of how long loads take, from content/speed.json."""

import html
import json
import math
import pathlib

import scenarios

DATA = json.loads((pathlib.Path(__file__).parent / "content/speed.json").read_text())
WIDTH, HEIGHT, LEFT, RIGHT, TOP, BOTTOM = 720, 360, 52, 176, 34, 44


def short(n):
    return "6M" if n > 6_000_000 else f"{n // 1_000_000}M" if n >= 1_000_000 else f"{n // 1000}K"


def seconds(t):
    return f"{t:.1f} s" if t < 60 else f"{int(t // 60)} min {round(t % 60)} s"


def ticks(top):
    """Round seconds from 0 to at least `top`."""
    step = next(s for s in (0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 30, 60) if top / s <= 6)
    return [round(i * step, 1) for i in range(math.ceil(top / step - 1e-9) + 1)]


def sizes_of(source, to):
    """The numbers of rows of a route. A sheet of Excel holds 1,048,576 rows."""
    excel = "excel" in (source, to)
    return [n for n in DATA["sizes"] if not excel or n <= 1_048_576]


def known(source, to):
    return f"{source}-{to}" in DATA["routes"]


def show(source, to):
    runs = DATA["routes"][f"{source}-{to}"]
    stopped = DATA.get("stopped", {}).get(f"{source}-{to}", {})
    missing = lambda tool: stopped.get(tool, "over 2.5 min")
    title = f"{scenarios.SHORT[source]} to {scenarios.SHORT[to]}"
    sizes = sizes_of(source, to)
    lines = {tool: [(r["rows"], r["wall"]) for r in found] for tool, found in runs.items()}
    last = max(sizes)
    # Lines of much slower tools leave the graph at the top, or the others could not be told apart.
    slowest = {tool: max(v for _, v in line) for tool, line in lines.items()}
    near = [v for tool, v in slowest.items() if lines[tool][-1][0] == last and v <= 5 * min(slowest.values())]
    marks = ticks(max(near + [slowest["Elver"]]))
    most = marks[-1]
    took = lambda tool: seconds(slowest[tool]) if lines[tool][-1][0] == last else missing(tool)
    # Where a line leaves at the top, its name is above that place. Names that would touch are in rows.
    leaves, rows = {}, []
    for tool, line in lines.items():
        for (n0, v0), (n, v) in zip([line[0]] + line, line):
            if v > most:
                leaves[tool] = LEFT + (WIDTH - LEFT - RIGHT) * (n0 + (n - n0) * (most - v0) / (v - v0) if v > v0 else n) / last
                break
    names = {}
    for tool in sorted(leaves, key=leaves.get, reverse=True):
        begin, wide = leaves[tool] - 4, 6.8 * len(f"{tool} {took(tool)}")
        # The line from a name down to its place must not cross a name below it either.
        row = next(r for r in range(9) if all(begin + wide + 8 < b for b in rows[r:r + 1]) and r >= len(rows) - 1 or r == len(rows))
        rows[row:row + 1] = [begin]
        names[tool] = (begin, row)
    above = 17 * len(rows)
    TOP, HEIGHT = globals()["TOP"] + above, globals()["HEIGHT"] + above
    x = lambda n: LEFT + (WIDTH - LEFT - RIGHT) * n / last
    y = lambda v: HEIGHT - BOTTOM - (HEIGHT - TOP - BOTTOM) * v / most
    out = [f'<svg viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="Time to load by number of rows, {title}. '
           'The table below has the numbers.">']
    for m in marks:
        out.append(f'<path class="grid" d="M{LEFT} {y(m):.1f}H{WIDTH - RIGHT}"/>'
                   f'<text x="{LEFT - 8}" y="{y(m) + 4:.1f}" text-anchor="end">{f"{m:g} s" if m else 0}</text>')
    for n in sizes:
        out.append(f'<text x="{x(n):.1f}" y="{HEIGHT - BOTTOM + 20}" text-anchor="middle">{short(n)}</text>')
    out.append(f'<text x="{(LEFT + WIDTH - RIGHT) / 2:.0f}" y="{HEIGHT - 5}" text-anchor="middle">rows loaded</text>')
    out.append('<text x="0" y="14">time to load</text>')
    order = sorted(lines, key=lambda t: t == "Elver")
    ends = []
    for tool in order:
        points, line = [], lines[tool]
        for (n0, v0), (n, v) in zip([line[0]] + line, line):
            if v > most:
                points.append((x(n0 + (n - n0) * (most - v0) / (v - v0)) if v > v0 else x(n), y(most)))
                break
            points.append((x(n), y(v)))
        if tool not in leaves:
            ends.append([points[-1][1], points[-1][0], tool, -slowest[tool]])
        look = "elver" if tool == "Elver" else "other"
        out.append(f'<g class="{look}"><path d="M' + "L".join(f"{a:.1f} {b:.1f}" for a, b in points) + '"/>'
                   + "".join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="4"/>' for (a, b), (_, v) in zip(points, line) if v <= most) + "</g>")
    # Names at the ends of the lines, moved apart where they would touch.
    ends.sort(key=lambda e: (e[0], e[3]))
    places = [e[0] for e in ends]
    for _ in range(50):
        for i in range(1, len(places)):
            if places[i] - places[i - 1] < 17:
                middle = (places[i] + places[i - 1]) / 2
                places[i - 1], places[i] = middle - 8.5, middle + 8.5
        if places[-1] > HEIGHT - BOTTOM + 2:
            places[-1] = HEIGHT - BOTTOM + 2
    for (at, end, tool, _), place in zip(ends, places):
        look = ' class="us"' if tool == "Elver" else ""
        out.append(f'<path class="lead-line" d="M{end + 6:.1f} {at:.1f}L{WIDTH - RIGHT + 14} {place:.1f}"/>'
                   f'<text{look} x="{WIDTH - RIGHT + 18}" y="{place + 4:.1f}">{tool} <tspan>{took(tool)}</tspan></text>')
    for tool, (begin, row) in names.items():
        up = TOP - 9 - 17 * row
        out.append(f'<path class="lead-line" d="M{leaves[tool]:.1f} {TOP - 2}V{up + 4:.1f}"/>'
                   f'<text x="{begin:.1f}" y="{up:.1f}">{tool} <tspan>{took(tool)}</tspan></text>')
    edges = [x(0)] + [(x(a) + x(b)) / 2 for a, b in zip(sizes, sizes[1:])] + [WIDTH - RIGHT + 6]
    for n, a, b in zip(sizes, edges, edges[1:]):
        rows = sorted(((r["wall"], tool) for tool, found in runs.items() for r in found if r["rows"] == n))
        tip = f"<b>{n:,} rows</b>" + "".join(
            f'<span{" class=us" if tool == "Elver" else ""}>{tool} <i>{seconds(t)}</i></span>' for t, tool in rows)
        out.append(f'<g class="at" data-at="{n}"><path d="M{x(n):.1f} {TOP}V{HEIGHT - BOTTOM}"/></g>'
                   f'<rect x="{a:.1f}" y="{TOP}" width="{b - a:.1f}" height="{HEIGHT - TOP - BOTTOM}" tabindex="0" '
                   f'data-at="{n}" data-tip="{html.escape(tip)}" aria-label="{n:,} rows"/>')
    out.append("</svg>")
    head = "".join(f'<th scope="col">{short(n)} rows</th>' for n in sizes)
    body = ""
    full = lambda tool: {r["rows"]: r for r in runs[tool]}
    for tool in sorted(runs, key=lambda t: (last not in full(t), full(t).get(last, runs[t][-1])["wall"])):
        found = full(tool)
        absent = lambda n: "not measured" if n < min(found) else missing(tool)
        # A load of up to 30 seconds is measured three times. A number from fewer runs says so.
        runs_of = lambda r: f" <small>{r['runs']} run{'s' if r['runs'] > 1 else ''}</small>" if r.get("runs", 3) < 3 and r["wall"] <= 30 else ""
        times = "".join(f"<td>{seconds(found[n]['wall']) + runs_of(found[n]) if n in found else f'<small>{absent(n)}</small>'}</td>" for n in sizes)
        big = found.get(last)
        cost = f"<td>{seconds(big['cpu'])}</td><td>{round(big['peak'] / 10) * 10:,} MB</td>" if big else "<td></td><td></td>"
        look = ' class="us"' if tool == "Elver" else ""
        body += f'<tr{look}><th scope="row">{tool}</th>{times}{cost}</tr>'
    cut = " Lines that run off the top took longer; the time next to the name is for the most rows." if max(slowest.values()) > most else ""
    return (
        f'<figure class="graph"><figcaption><b>{title}: time to load.</b> Lower is faster.{cut}</figcaption>'
        f'<div class="plot" tabindex="0" role="region" aria-label="Graph">{"".join(out)}</div><div class="tip" hidden></div></figure>'
        '<div class="table numbers" tabindex="0" role="region" aria-label="Table"><table><thead><tr>'
        f'<th scope="col">Time to load</th>{head}<th scope="col">CPU, {short(last)}</th><th scope="col">Memory, {short(last)}</th></tr></thead>'
        f"<tbody>{body}</tbody></table></div>"
    )


def overview(address):
    """The time of the largest table on every route, next to the fastest other tool."""
    most = max(DATA["sizes"])
    heads = {most: "6 million rows", 1_000_000: "1 million rows"}
    short_names, rows = scenarios.SHORT, {n: "" for n in heads}
    for source, to in filter(lambda pair: known(*pair), scenarios.pairs()):
        last = max(sizes_of(source, to))
        runs = {tool: r["wall"] for tool, found in DATA["routes"][f"{source}-{to}"].items() for r in found if r["rows"] == last}
        ours = runs.pop("Elver")
        time, tool = min((t, name) for name, t in runs.items())
        cells = [seconds(ours), f"{seconds(time)}, {tool}"]
        best = 0 if ours <= time else 1
        cells[best] = f"<b>{cells[best]}</b>"
        rows[last] += (f'<tr><th scope="row"><a href="{address(source, to)}#speed">{short_names[source]} to {short_names[to]}</a></th>'
                       f"<td>{cells[0]}</td><td>{cells[1]}</td></tr>")
    return "".join('<div class="table numbers" tabindex="0" role="region" aria-label="Table"><table><thead><tr>'
                   f'<th scope="col">{heads[n]}</th><th scope="col">Elver</th><th scope="col">Fastest other tool</th>'
                   f"</tr></thead><tbody>{body}</tbody></table></div>" for n, body in rows.items() if body)


def tools():
    return ["| Tool | Version | How it was used |", "|---|---|---|"] + [
        f"| {name} | {version} | {how} |" for name, version, how in DATA["tools"]]
