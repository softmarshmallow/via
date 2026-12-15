"""Replaceable plans, projected sections and paired eye views. No inputs to a build."""

import argparse
import json
import os
import sys
import tomllib
from html import escape
from itertools import pairwise
from math import dist
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "steps")]
from descent import blueprint

from spatial import bounds, read_faces

STYLE = """<meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Clock Market · Space review</title>
<style>
*{box-sizing:border-box}body{background:#f3f1eb;color:#183443;font:16px/1.5 system-ui;margin:0}
main{max-width:1230px;margin:auto;padding:2.2rem 4vw}a{color:#006c70;text-underline-offset:4px}
header{background:#143645;color:white;padding:2.5rem 6vw}h1{font:normal clamp(34px,5vw,65px)/1 Georgia;margin:12px 0}
h2{font:normal 32px/1.2 Georgia;margin:12px 0}header small{color:#b8e1de;letter-spacing:.17em}
nav{position:sticky;top:0;background:#fffcf6f7;border-bottom:1px solid #ccced0;padding:12px 5vw;z-index:3}
label{white-space:nowrap;margin-right:15px;cursor:pointer}section{background:#fffefa;border:1px solid #dddfda;border-radius:8px;padding:22px;margin:28px 0;scroll-margin-top:100px}
figure{margin:0}figcaption,small,summary{font-size:14px}summary{cursor:pointer;margin:10px 0}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:12px 0}
img,svg{width:100%;display:block;background:#f4f7f6;border-radius:5px}img{aspect-ratio:16/9;object-fit:cover}
svg text{font:13px ui-monospace,monospace;fill:#173949}
.hits{fill:#d45335;fill-opacity:.81;stroke:#9f412e}.floor{fill:#c8ccc9;stroke:#878f91}
.reserve{fill:#87d8cf;fill-opacity:.48;stroke:#198c8a;stroke-dasharray:5 3}
.route{stroke:#104568;stroke-width:2.5;fill:none}.gap{fill:#e9ad30;stroke:#744609}
table{border-collapse:collapse;width:100%;text-align:left}td,th{padding:8px;border-bottom:1px solid #dcdeda}
code{font-size:14px;overflow-wrap:anywhere}em{font-style:normal;color:#9a391e}b{color:#006567}
@media(max-width:720px){.pair{grid-template-columns:1fr}nav{position:static}section{padding:10px}table{font-size:13px}}
</style>"""
TOP = """<nav><a href="#index">Index</a> &nbsp;·&nbsp; """
for cls, name in (
    ("floor", "Stock"),
    ("reserve", "Reserved"),
    ("route", "Travel"),
    ("hits", "Obstruction"),
    ("gap", "Missing floor"),
):
    TOP += f"""<label><input type=checkbox checked onchange="document.querySelectorAll('.{cls}').forEach(x=>x.style.display=this.checked?'':'none')">{name}</label>"""
TOP += "</nav>"
CASES = {
    "hang": (
        "The dyer’s sign",
        "turn",
        "dyer/",
        "down_in down_at down_out up_in up_at up_out sign",
    ),
    "hole": (
        "The missing corner",
        "turn",
        "court/mid",
        "floor down_in down_at down_out up_in up_at up_out",
    ),
    "lift": ("A raised landing", "turn", "court/mid", "down_in down_at up_in"),
    "widen": ("A deeper return", "turn", "court/mid", "down_at floor"),
    "bare": ("Remove the plaque", "turn", "dyer/", "sign"),
    "post": (
        "A closed shop still needs an apron",
        "ribbons",
        "streetworks/",
        "door front",
    ),
    "boarded": ("Ribbons under repair", "street", "streetworks/", "door front"),
    "crowd": (
        "The moving stall",
        "stalls",
        "market/stall1_3",
        "east north south stall",
    ),
    "retreat": ("Clear the neck", "stalls", "market/stall1_3", "stall east"),
    "low": (
        "Light over the iron gallery",
        "gallery",
        "lamplighter/",
        "link_in link_at link_out back_in back_at back_out",
    ),
    "spill": (
        "Rubble on the bypass",
        "bypass",
        "garden/ruin",
        "bypass return_lane ruin",
    ),
    "reopen": ("Promise the lost lane again", "arch", "garden/ruin", "ruin bypass"),
}


def sheet(key, u, section, stock, hits, holes):
    lo, hi = bounds(u)
    hi[2] += u["height"]
    a, b = u["a"], u["b"]
    along = 0 if a[0] != b[0] else 1
    i, j = (along, 2) if section else (0, 1)
    unit = min(425 / (hi[i] - lo[i] + 1000), 188 / (hi[j] - lo[j] + 1000))

    def xy(x, y):
        return (
            262 + (x - (lo[i] + hi[i]) / 2) * unit,
            143 - (y - (lo[j] + hi[j]) / 2) * unit,
        )

    def point(p):
        return "{:.1f},{:.1f}".format(*xy(p[i], p[j]))

    def rect(cls, start, end, title):
        x, y = xy(start[i], end[j])
        return (
            f'<rect class="{cls}" x="{x:.2f}" y="{y:.2f}" width="{max(0.6, (end[i] - start[i]) * unit):.2f}" '
            f'height="{max(0.6, (end[j] - start[j]) * unit):.2f}"><title>{escape(title)}</title></rect>'
        )

    axis = "ENU"
    label = "Section · " + axis[i] + " →  U ↑" if section else "Plan · E →  N ↑"
    s = f'<svg viewBox="0 0 524 290"><text x="15" y="22">{label}</text><text x="296" y="22">floor {lo[2]} mm</text>'
    s += '<svg x="0" y="32" width="524" height="220" viewBox="0 32 524 220">'
    for k, (l, h) in stock.items():
        s += rect("floor", l, h, k)
    if section and a[2] != b[2]:
        a1, b1 = ([*p[:2], p[2] + u["height"]] for p in (a, b))
        s += f'<polygon class="reserve" points="{point(a)} {point(b)} {point(b1)} {point(a1)}"/>'
    else:
        s += rect("reserve", lo, hi, key)
    for k, (l, h) in hits.items():
        s += rect("hits", l, h, k)
    for x, y, r, t in holes:
        s += rect(
            "gap",
            [x, y, lo[2] - 140],
            [r, t, lo[2]],
            "Missing at design level",
        )
    path = [a, b]
    if "axes" in u:
        first, last = u["axes"]
        gate = lo[1] if key == "turn" else hi[1]
        path = [
            [first, gate, lo[2]],
            [first, a[1], lo[2]],
            [last, a[1], lo[2]],
            [last, gate, lo[2]],
        ]
        if section:
            path = path[1:3]
    pts = " ".join(map(point, path))
    x, y = xy(path[-1][i], path[-1][j])
    dx, dy = xy(path[-2][i], path[-2][j])
    sign = 1 if (x - dx) + (y - dy) > 0 else -1
    wing = (
        ((x - 9 * sign, y - 5), (x - 9 * sign, y + 5))
        if x != dx
        else ((x - 5, y - 9 * sign), (x + 5, y - 9 * sign))
    )
    s += f'<polyline class="route" points="{pts}"/><path class="route" d="M{wing[0][0]} {wing[0][1]}L{x} {y}L{wing[1][0]} {wing[1][1]}"/></svg>'
    return (
        s
        + f'<path d="M18 263v7h{unit * 1000:.1f}v-7" fill="none" stroke="#233"/><text x="{28 + unit * 1000:.1f}" y="274">1 m</text><text x="232" y="274">{axis[i]} {lo[i]} – {hi[i]} mm</text></svg>'
    )


def charts(key, u, stock=None, hits=None, holes=()):
    lo, hi = bounds(u)
    pieces = "".join(
        sheet(key, u, section, stock or {}, hits or {}, holes)
        for section in (False, True)
    )
    return (
        f"<code>{escape(u['floor'])} · {u['profile']} · {u['width']} × {u['height']} mm clear · "
        f'ENU {lo} to {hi} at foot level</code><div class="pair">{pieces}</div>'
    )


def read(path):
    return json.loads(path.read_bytes())


def pair(paths, label):
    s = '<div class="pair">'
    for path, caption in zip(paths, ("Base", "Edit")):
        s += f'<figure><a href="{path}"><img loading="lazy" src="{path}" alt="{label}"></a><figcaption>{caption} · {label}</figcaption></figure>'
    return s + "</div>"


def lofts(folder, relative):
    source = folder / relative
    data = read(source / "summary.json")
    log = (source / "walk.log").read_text() if (source / "walk.log").exists() else ""
    relative = escape(relative)
    s = f'<section id="bridge"><h2>Across two independent lofts</h2><a href="{relative}/summary.json">End facts and changed boxes</a>'
    if log:
        s += f' · <a href="{relative}/walk.log">Capsule log</a>'
    else:
        s += " · Unverified walk"
    s += "<p>The district owns the bridge between west.porch and east.sill. Both answer at 1,600 mm. These schematic views use the same boxes as the checks. The section follows the bridge axis. Each approach extends another 3 m inside its loft.</p>"
    for key, text in (
        (
            "lift",
            "West sill +450 mm. Return the dyer’s raised sill in dyer.toml to deck level or redesign the joint.",
        ),
        (
            "block",
            "Market sign at 1380 mm above deck. Move feature.sign in world.toml clear of the bridge.",
        ),
        (
            "turn",
            "Printer turned 90°. Refit import.east in world.toml before opening the link.",
        ),
    ):
        d = data[key]
        a, b = d["walk"][1:3]
        u = {
            "a": a,
            "b": b,
            "height": 2100,
            "width": d["width_mm"],
            "floor": "district / bridge",
            "profile": "public",
        }
        geom = {k: v["bounds"] for k, v in d["boxes"].items()}
        hits = {c["part"]: geom[c["part"]] for c in d["checks"]["visual"] if c}
        s += f"<h3>{key} · {', '.join(hits)}</h3><p>{text}</p>"
        for layer, checks in d["checks"].items():
            s += f"{layer} · {'fail' if any(checks) else 'pass'} &nbsp; "
        s += charts(key, u, geom, hits)
        if not (source / "base-1-9.png").is_file():
            s += "<p>Eye views unverified. Run the loft check with --display.</p>"
            continue
        for side in (1, -1):
            for station in (9, 16, 23):
                tail = f"-{side}-{station}.png"
                if all((source / (name + tail)).is_file() for name in ("base", key)):
                    s += pair(
                        [relative + "/" + name + tail for name in ("base", key)],
                        ("eastbound" if side == 1 else "westbound")
                        + " · "
                        + str(station),
                    )
                elif key + tail + " inside turned jamb" in log:
                    s += "<p>Unverified pose inside rotated jamb.</p>"
                else:
                    s += f"<p>Unverified pose · {key + tail}</p>"
    if all((source / (name + "-1-16.png")).is_file() for name in ("base", "away")):
        s += "<h3>Sign clear again</h3>" + pair(
            [relative + "/" + name + "-1-16.png" for name in ("base", "away")],
            "eastbound · midspan",
        )
    return s + "</section>"


def render(folder, bridge):
    records = read(folder / "summary.json")
    nav = "<table><tr><th>Review</th><th>Use</th><th>Geometry</th><th>Walk</th><th>Δ members</th></tr>"
    pages = ""
    for name, (title, key, prefix, views) in CASES.items():
        record = records[name]
        path = folder / name
        report = read(path / "audit.json")
        u = report["plan"]["uses"][key]
        result = report["checks"][key]
        hits = {k: v for c in result.values() for k, v in c["overlaps"].items()}
        holes = result["visual"]["holes"]
        stock = {
            k: row[:2]
            for k, row in read_faces(path / "scene.bin")["visual"].items()
            if k.startswith(prefix)
        }
        failed = record["failed"]
        status = "<em>Fail</em>" if failed else "<b>Pass</b>"
        movement = "Reached" if record["walk"] else "Blocked"
        nav += f'<tr><td><a href="#{name}">{title}</a></td><td>{key}</td><td>{status}</td><td>{movement}</td><td>{record["changed"]}</td></tr>'
        pages += f'<section id="{name}"><small>{name.upper()} &nbsp; / &nbsp; {key}</small><h2>{title}</h2>'
        pages += charts(key, u, stock, hits, holes)
        pages += f"<p>{status} · " + " · ".join(
            f"{layer} {'pass' if c['passed'] else 'fail'}"
            for layer, c in result.items()
        )
        pages += f' · <a href="{name}/{record["routes"].split(",")[0]}.log">{movement} on {record["routes"]}</a></p>'
        if "descent" in record:
            result_down = escape(record["descent"].capitalize())
            pages += f'<a href="lift/descent.log">{result_down} on descent</a>'
        if key in ("street", "bypass"):
            pages += (
                "<p>"
                + escape(
                    report["plan"]["ends"]["ribbons" if key == "street" else "arch"]
                )
                + "</p>"
            )
        if key == "turn":
            l, h = bounds(u)
            area = (h[1] - l[1]) * (h[0] - l[0])
            pages += f"<p>Landing coverage at design level · {(area - result['visual']['missing_mm2']) / 1e6:g} of {area / 1e6:g} m²</p>"
        if name == "spill":
            pages += '<a href="spill/other.log">Alternate walk</a>'
        if name == "crowd":
            pages += '<p>Collapsed fruit faces are unverified. The counter and stays independently block passage. <a href="crowd/north_entry.log">North and south controls</a></p>'
        if report["notes"]:
            notes = sorted(
                report["notes"],
                key=lambda note: (
                    not any(
                        n in note
                        for n in (
                            "dyer/plaque",
                            "lamplighter/light",
                            "stall1_3/linen",
                            "court/mid_corner",
                        )
                    )
                ),
            )
            pages += "<p>" + escape(notes[0]) + "</p>"
            if len(notes) > 1:
                pages += (
                    "<details><summary>All affected members</summary>"
                    + "".join("<p>" + escape(t) + "</p>" for t in notes)
                    + "</details>"
                )
        pages += f'<p><a href="{name}/audit.json">All uses</a> · <a href="{name}/members.json">Old and new stock</a>'
        if "png" in record:
            pages += f' · <a href="{name}/display.json">Display readback</a> · <a href="{name}/poses.json">Camera poses</a>'
        pages += "</p>"
        if "png" in record:
            for pose in views.split():
                pages += pair(
                    (f"base/{pose}.png", f"{name}/{pose}.png"), pose.replace("_", " ")
                )
        pages += "</section>"
    base = read(folder / "base/audit.json")
    nav += '</table><p><a href="#layout">Plan and section</a> · <a href="summary.json">IDs, timings and image comparisons</a> · <a href="base/audit.json">Clean measurements</a> · <a href="base/ascent.log">Base walks</a> · <a href="impossible.json">Preflight rejection</a>'
    nav += f"</p><p>Base coverage · {len(base['checks'])} named uses. Bound kit and box bodies rounded to mm. Flat landings use top faces. Visible stairs use tread stations, collision uses ramps. Text, spans, dynamic camera clearance and interiors beyond the shopfront are unverified. Review the openings at eye height.</p><p>"
    if "png" in records["base"]:
        nav += '<a href="#linen">Linen Court</a>'
        pages += (
            '<section id="linen"><h2>Linen Court</h2><p>'
            + str(base["linen_mm"]["axes"])
            + " mm between pier axes. "
            + str(base["linen_mm"]["shoe_gap"])
            + ' mm between the rounded inner shoe faces. The tested strip reserves 2,460 mm. <a href="base/shoes.json">Check the limit</a></p>'
        )
        pages += charts(
            "linen",
            base["plan"]["uses"]["linen"],
            {
                k: d[:2]
                for k, d in read_faces(folder / "base/scene.bin")["visual"].items()
                if k in ("bourse/pier/crossing/shoe", "bourse/pier/silk/shoe")
            },
        )
        pages += (
            '<img src="base/exchange.png" alt="Linen Court from the street"></section>'
        )
        pages += '<section><h2>Healthy turns</h2><div class="pair"><img src="base/upper.png" alt="Upper turn"><img src="base/upper_back.png" alt="Upper turn in reverse"></div><img src="base/neck.png" alt="Service exit from above"></section>'
    if bridge:
        nav += ' · <a href="#bridge">Independent bridge</a>'
        pages += lofts(folder, os.path.relpath(bridge, folder))
    return nav + "</p>" + overview(base["plan"]) + pages + plans(base["plan"])


def overview(plan):
    uses = plan["uses"]

    def rectangle(u):
        lo, hi = bounds(u)
        x, y = coord(lo[0], hi[1])
        return f'<rect class="reserve" x="{x}" y="{y}" width="{(hi[0] - lo[0]) * scale}" height="{(hi[1] - lo[1]) * scale}"/>'

    def coord(x, y):
        return 78 + x * scale, 45 + (48000 - y) * scale

    def path(u, v):
        x, y = coord(*u[:2])
        a, b = coord(*v[:2])
        return f"M{x:.2f} {y:.2f}L{a:.2f} {b:.2f}"

    scale = 0.011
    svg = '<svg viewBox="0 0 610 435"><defs><marker id="tip" markerWidth="5" markerHeight="5" refX="4" refY="2.5" orient="auto"><path d="M0 0L5 2.5L0 5Z" fill="#104568"/></marker></defs>'
    svg += '<text x="16" y="24">N ↑   E →     |     PLAN / m</text>'
    for key in (
        "turn",
        "west",
        "east",
        "gallery",
        "porch",
        "stoop",
        "return",
        "foot",
        "stalls",
        "east_entry",
        "north_entry",
        "south_entry",
        "upper",
    ):
        u = uses[key]
        svg += rectangle(u)
    for label in ("link", "descent", "north_entry", "south_entry"):
        walk = plan["walks"][label]
        if label == "descent":
            # Show one pair of flights. The final run stacks directly over the west run.
            walk = walk[4:8]
        if label == "link":
            walk = walk[:5] + [uses["return"]["a"], uses["return"]["b"]] + walk[5:]
        for a, b in pairwise(walk):
            svg += f'<path class="route" marker-end="url(#tip)" d="{path(a, b)}"/>'
    for name, anchor, x, y in (
        ("Return floor", uses["turn"]["a"], 285, 32),
        ("Iron gallery", uses["gallery"]["b"], 434, 156),
        ("Service stair", uses["return"]["b"], 282, 236),
        ("Porter → public", uses["east_entry"]["a"], 205, 338),
        ("Clock Market", uses["east_entry"]["b"], 125, 386),
        ("Tile court", plan["walks"]["link"][0], 431, 284),
    ):
        a, b = coord(*anchor[:2])
        svg += f'<path d="M{a} {b}L{x - 7} {y - 5}" stroke="#627781"/><text x="{x}" y="{y}">{name}</text>'
    svg += '<path d="M18 405v6h55v-6" fill="none" stroke="#233"/><text x="84" y="415">5 m</text></svg>'

    # A folded longitudinal section. Include the level parts at each end of the runs.
    profile = (
        '<svg viewBox="0 0 610 435"><text x="16" y="24">UNFOLDED SECTION / m</text>'
    )
    scale = 0.009
    x = 45.0
    order = ("last", "east", "west", "return")
    descent = plan["walks"]["descent"]
    for idx, key in enumerate(order):
        u = uses[key]
        a, b = u["a"], u["b"]
        y = 340 - scale * a[2]
        yy = 340 - scale * b[2]
        right = x + scale * abs(a[1] - b[1])
        height = u["height"] * scale
        if idx:
            # Include both approaches, from the previous toe to the next nose.
            start = 2 * idx + 1
            level = [uses[order[idx - 1]]["b"], *descent[start : start + 2], a]
            across = sum(dist(p[:2], q[:2]) for p, q in pairwise(level))
            r = x + across * scale
            profile += f'<rect class="reserve" x="{x}" y="{y - height}" width="{r - x}" height="{height}"/><path class="route" d="M{x} {y}H{r}"/>'
            right += r - x
            x = r
        profile += f'<text x="{x - 16}" y="{y - 30}">+{a[2] / 1000:g}</text><polygon class="reserve" points="{x},{y} {x},{y - height} {right},{yy - height} {right},{yy}"/><path class="route" d="M{x} {y}L{right} {yy}"/>'
        x = right
    profile += f'<text x="{x + 6}" y="{yy - 4}">+{b[2] / 1000:g}</text>'
    profile += '<text x="35" y="66">Roof → gallery level → market</text><text x="35" y="89">Clear above each grade · 2.1 m</text>'
    profile += '<text x="35" y="366">Straightened returns · levels from the kit plan</text><path d="M18 405v6h45v-6" fill="none" stroke="#233"/><text x="74" y="415">5 m</text></svg>'
    return (
        '<section id="layout"><h2>From the roof to the square</h2><p>The last flight stacks above the west run. Follow the arrows down to the porter passage and the three public entries.</p>'
        + '<div class="pair">'
        + svg
        + profile
        + "</div><p>At easting 2.2 m, the porter band opens from 1.0 to 1.6 m. The turn is a separate reservation. A clean line between gates does not cover the outside corners.</p></section>"
    )


def plans(plan):
    return (
        "<section><h2>Undetailed plan</h2>"
        + "".join(f"<h3>{key}</h3>" + charts(key, u) for key, u in plan["uses"].items())
        + "</section>"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--bridge", type=Path)
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--change", default="base")
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    if args.plan:
        doc = tomllib.loads((ROOT / "world.toml").read_text())
        p = doc["step"]["buildings"]["params"].copy()
        if args.change != "base":
            p.update(doc["change"][args.change]["step"]["buildings"]["params"])
        body = overview(blueprint(p)) + plans(blueprint(p))
    else:
        body = render(args.folder, args.bridge)
    page = (
        STYLE
        + '<header id="index"><small>BELLPORT &nbsp; / &nbsp; CIRCULATION STUDY</small><h1>Down to Clock Market</h1>From the stepped house to three public arrivals</header>'
        + TOP
    )
    page += "<main><p>World millimetres · east, north, up. Teal marks promised volume, blue marks travel. Grey shows selected stock bounds. Rust marks interfering member bounds, amber the unsupported area. Sections project across the full band. Hover for IDs. Use the numeric report for face intersections.</p>"
    target = args.folder / ("plan.html" if args.plan else "index.html")
    target.write_text(page + body + "</main>", encoding="utf-8")
    print(target)
