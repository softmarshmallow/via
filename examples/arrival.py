"""Compose disposable spatial reviews from the two examples' ordinary outputs.

Only the standard library is needed. No data from this file reaches a build.
"""

import argparse
import json
import os
from html import escape
from pathlib import Path

STYLE = """
*{box-sizing:border-box}
body{background:#f6f5ef;color:#153642;margin:0;font:16px/1.5 system-ui,sans-serif}
header,main{padding:18px 4vw;max-width:1440px;margin:auto}
header{border-bottom:1px solid #cbd1ca;display:flex;align-items:center;gap:18px;flex-wrap:wrap}
small,header b{font:650 12px/1.55 ui-monospace,monospace;text-transform:uppercase;letter-spacing:.09em}
select{color:inherit;background:white;padding:9px 12px;font-size:15px;border:1px solid #87989b;border-radius:5px;max-width:100%}
h1{font:normal clamp(29px,3.4vw,49px)/1.14 Georgia;margin:.25em 0}
h2{font:normal 26px Georgia;margin:.8em 0 .3em}
a{color:#075e63;text-underline-offset:3px}
p{margin:.48em 0;max-width:85ch}
article{background:#fff;border:1px solid #ccd1c9;padding:15px 18px;margin:12px 0}
.grid{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(275px,1fr);gap:22px}
figure{margin:0;min-width:0}
svg,img{width:100%;display:block}
svg{background:#fafbf8}
svg text{font:500 16px system-ui;fill:#143642;paint-order:stroke;stroke:#fafbf8;stroke-width:5;stroke-linejoin:round}
svg .context{stroke:#99a39e;fill:#e7e9e2;stroke-width:1.2}
svg .actual{stroke:#196656;fill:#d8eee5;stroke-width:1.5}
svg .intent{stroke:#413666;fill:#8077bc;fill-opacity:.1;stroke-width:2.5;stroke-dasharray:9 5}
svg .open{fill:none;stroke:#97601f;stroke-width:5;stroke-dasharray:3 5}
svg .good{stroke:#166953;fill:none;stroke-width:7}
svg .walk{stroke:#004f9b;fill:none;stroke-width:3.5;stroke-linecap:round}
svg .issue{stroke:#af341f;stroke-width:2.5}
svg .axis{stroke:#153642;stroke-width:1.5}
svg .hot{fill:#972c19;font-weight:700}
figcaption{font-size:14px;color:#445e66;margin:6px 0}
dl{display:grid;grid-template-columns:115px 1fr;margin:.8em 0}
dt,dd{border-top:1px solid #d4d8d2;padding:8px 0;margin:0;font-size:15px;overflow-wrap:anywhere}
dt{font-weight:650}
.note{background:#eee8da;padding:9px 13px;font-size:14px}
.eyes{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr))}
details{margin:.85em 0}summary{cursor:pointer;font-weight:bold}
@media(max-width:900px){.grid{display:block}header,main{padding:12px 3vw}article{padding:10px}}
@media(max-width:560px){.drawing{overflow:auto}.drawing svg{min-width:535px}}
"""


class Marks:
    """Local world coordinates, fixed-size type and line weights in every detail."""

    def __init__(self, rect, name):
        a, b, r, t = rect
        self.scale = min(624 / (r - a), 318 / (t - b))
        self.cx, self.cy = (a + r) / 2, (b + t) / 2
        self.name = name
        self.items = []

    def at(self, x, y):
        return round(350 + (x - self.cx) * self.scale, 2), round(
            201 - (y - self.cy) * self.scale, 2
        )

    def path(self, kind, key, points):
        coords = " ".join("%s,%s" % self.at(*p[:2]) for p in points)
        self.items.append(
            f'<polyline class="{kind}" points="{coords}"><title>{escape(key)}</title></polyline>'
        )

    def area(self, kind, key, box):
        x, y, r, t = box
        self.path(kind, key, [(x, y), (r, y), (r, t), (x, t), (x, y)])

    def text(self, p, name, red=False):
        x, y = self.at(*p)
        self.items.append(
            f'<text x="{x}" y="{y}" class="{"hot" if red else ""}">{escape(name)}</text>'
        )

    def pin(self, p, key):
        x, y = self.at(*p)
        self.items.append(
            f'<circle cx="{x}" cy="{y}" r="10" stroke="#a13321" fill="none" stroke-width="2"><title>{escape(key)}</title></circle>'
        )

    def svg(self, units, bar):
        end = 34 + bar * self.scale
        return f"""<div class="drawing"><svg role="img" aria-label="{escape(self.name)}" viewBox="0 0 700 410">
<defs><pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="#ffdfc6"/><path d="M-1 1L1 -1M0 8L8 0M7 9L9 7" stroke="#bb4e2c" stroke-width="2"/></pattern>
<clipPath id="frame"><rect x="20" y="35" width="660" height="333"/></clipPath></defs>
<text x="32" y="24">{escape(units)}</text><g clip-path="url(#frame)" style="--ink:url(#hatch)">
{"".join(self.items)}</g><path class="axis" d="M34 380v10m0 -5H{end}m0 -5v10"/><text x="{end + 9}" y="390">{bar} mm</text>
<text x="529" y="390">Local cut · ENU</text></svg></div>""".replace(
            'class="issue"', 'class="issue" fill="url(#hatch)"'
        )


def read(path):
    return json.loads(path.read_bytes()) if path.is_file() else {}


def trace(m, points, z):
    line = [p for p in points if abs(p[2] - z) < 90]
    if len(line) > 1:
        m.path("walk", "Capsule centre · sampled each physics tick", line)
        return f"{len(line)} samples within ±90 mm of this level"
    return "Unknown · no walk at this level"


def walked(d, route):
    for stem in ("finished", "failed"):
        log = d / (stem + ".log")
        if log.exists() and read(d / (stem + ".json")).get(route):
            for line in log.read_text().splitlines():
                if line.startswith("PASS route " + route + " "):
                    return "Completed"
                if line.startswith("FAIL " + route + " "):
                    return "Lost ground" if "lost ground" in line else "Stopped"
    return "Unknown"


def exchange(path, key):
    row = read(path / "results.json").get(key, {})
    params = read(path / key / "export/market/kit.json").get("brief")
    if not params or "mouth" not in row:
        return dict(
            title="Arrival evidence unavailable",
            svg="",
            facts=[("Result", "Unknown")],
            trace="Missing brief or incomplete kit",
            note="Rebuild the example to inspect this arrival.",
            sources=[path / "results.json"],
            eyes=[],
        )
    native = read(path / "native.json").get(key, {}).get("full", {})
    parts = native.get("parts", {})

    def plate(k):
        return parts.get(k, {}).get("body")

    z = params["level"]
    a, b = row["mouth"]
    outside = row["outside_mouth"]
    hit = row["intersections"]
    m = Marks([100, -950, 3500, 1400], "Top tread and landing")
    for k in ("gallery", "quay", "stair/14", "stair/15"):
        q = plate(k)
        if q and q[5] <= z and q[5] > z - 250:
            m.area(
                "actual" if k == "gallery" else "context", k, [q[0], q[1], q[3], q[4]]
            )
    m.area("intent", "Arrival", [a, 0, b, 1200])
    m.path("open", "Fixed mouth", [(a, 0), (b, 0)])
    m.text((a + 45, 980), f"{b - a} wide")
    if plate("gallery"):
        m.text((290, 480), "Gallery")
    if plate("stair/15"):
        m.text((plate("stair/15")[0] - 600, -220), "stair/15")
    for left, right in outside:
        m.area("issue", "Outside fixed mouth", [left, 0, right, 130])
        m.text((left + 24, 230), f"× {right - left} mm", True)
    for tread, owner, (x, y, _, r, t, _) in hit:
        m.area("issue", tread + " ∩ " + owner, [x, y, r, t])
    if hit:
        m.text((hit[0][2][3] + 60, -400), "× Quay", True)
    if row["arrival"]:
        for left, right in row["arrival"]:
            m.path("issue", "Obstruction", [(left, 0), (right, 0)])
    walk = native.get("probes", {}).get("landing", {})
    timing = trace(m, walk.get("trace", []), z)
    support = plate("gallery")
    seat = (
        "Unknown · no binding"
        if not support
        or not all(
            parts.get(k, {}).get(c)
            for k in ("gallery", "stair/15")
            for c in ("body", "mesh")
        )
        else f"{row['support']} · body top +{support[5]}"
    )
    facts = [
        ("Mouth", f"E {a}–{b} · fixed"),
        ("Alignment", f"Outside {outside}" if outside else "Inside mouth"),
        ("Delivered", seat),
        (
            "Obstruction",
            str(row["arrival"]) if row["arrival"] else "No stock above entry",
        ),
        (
            "Shared volume",
            ", ".join(k + " / " + o for k, o, _ in hit) or "None with quay",
        ),
        ("Rim", row["edge"]),
        (
            "Motion",
            ("Reached" if walk.get("reached") else "Stopped")
            if walk.get("trace") and type(walk.get("reached")) is bool
            else "Unknown",
        ),
    ]
    title = (
        "The missing rail hides a shifted arrival"
        if outside and not row["arrival"]
        else ("The quay overlaps two treads" if hit else "Where does the stair arrive?")
    )
    return dict(
        title=title,
        svg=m.svg(f"Arrival · +{z} mm    E →    N ↑", 500),
        facts=facts,
        trace=timing,
        note="Last two treads projected to plan. The 1,200 mm reservation begins at N 0. Test from the last tread only. Compare alignment with passage.",
        sources=[path / "results.json", path / "native.json", path / (key + ".html")],
        eyes=[
            (path / f"{key}-{level}-rim.png", label)
            for level, label in (("coarse", "Posts hidden"), ("full", "Finished"))
        ],
    )


def turn(path, key):
    d = path / key
    data = read(d / "review.json")
    plan = data["plan"]
    x, y, z, r, t, h = plan["turn"]
    m = Marks([x - 2450, y - 1400, x + 6050, t + 1400], "Upper turn")
    for ch, kind in (("visual", "context"), ("collider", "actual")):
        if data.get(ch + "_floor"):
            a, b = data[ch + "_floor"]
            m.area(kind, plan["floor"] + " / " + ch, [*a[:2], *b[:2]])
    end = plan["rise"][1]
    m.area(
        "context", "Flight projected", [x - 3050, end[1] - 1250, end[0], end[1] + 1250]
    )
    m.text((x - 1950, y + 1530), "Stair →")
    m.area("intent", "Waiting square", [x, y, r, t])
    m.text((x + 200, y + 280), f"{r - x} × {t - y}")
    l, b = plan["opening"]
    north = plan["rim"][2]
    m.path("open", "Bridge opening", [(l, north), (b, north)])
    m.text((l + 50, north - 290), "Tea ↑")
    hits = data["checks"]["turn/collider"]
    for k, (lo, hi) in (hits or {}).items():
        m.area("issue", k, [*lo[:2], *hi[:2]])
        m.pin([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2], k)
        m.text((hi[0] + 85, hi[1] - 100), "× post", True)
    runs = read(d / "finished.json")
    timing = trace(m, runs.get("blend", []), z)

    def decision(id):
        result = data["checks"].get(id)
        if result is None:
            return "Unknown"
        return (
            ", ".join(result)
            if isinstance(result, dict) and result
            else ("Disagreement" if result else "Clear")
        )

    facts = [
        ("Turn", f"E {x}–{r} · N {y}–{t}"),
        ("Clear height", f"{h - z} mm"),
        ("Floor body", decision("floor/collider")),
        ("Visual", decision("turn/visual")),
        ("Collision", decision("turn/collider")),
        ("Motion", walked(d, "blend")),
    ]
    return dict(
        title="A clear walk can miss a blocked corner"
        if hits
        else "Is there room to turn?",
        facts=facts,
        svg=m.svg(f"{plan['floor']} · +{z} mm    E →    N ↑", 1000),
        trace=timing,
        sources=[
            d / "review.json",
            d / "finished.json",
            d / "finished.log",
            path / ("base/short.html" if key == "courtyard" else "base/plan.html"),
        ],
        note="Upper cut. Flight shown in projection. The lower street is excluded. The red box bounds the offending member. Native triangles decide intrusion.",
        eyes=[
            (d / level / "turn.png", label)
            for level, label in (("plain", "Trim hidden"), ("finished", "Finished"))
        ],
    )


def edge(path, key):
    d = path / key
    report = read(d / "review.json")
    p = report["plan"]
    left, right, north, z = p["rim"]
    a, b = p["opening"]
    m = Marks([left - 900, 0, right + 700, 4200], "North edge coverage")
    facts = []
    for i, role in enumerate(("visible", "grip", "block")):
        y = 3500 - i * 1400
        gaps = report["checks"].get("rim/" + role)
        m.text((left - 860, y - 50), role)
        m.path("open", "Bridge", [(a, y), (b, y)])
        m.text(((a + b) / 2 - 480, y + 160), "opening")
        if gaps is None:
            facts.append((role, "Unknown"))
            continue
        for x, r in [(left, a), (b, right)]:
            if role == "grip" and p["grip_end"] and x == b:
                m.text((x, y - 330), "exempt")
                continue
            m.path("good", role, [(x, y), (r, y)])
        for x, r in gaps:
            m.area("issue", "Gap", [x, y - 85, r, y + 85])
            m.pin(((x + r) / 2, y), role)
            m.text((x, y - 400), f"× {r - x} mm", True)
        facts.append(
            (role, ", ".join(f"{x}–{r}" for x, r in gaps) or "No outstanding interval")
        )
    sweeps = read(path / "sequence.json").get(key, {}).get("sweeps", {})
    if sweeps:
        for x in sorted({line[0] for line in read(d / "probes.json").values()}):
            m.path("walk", "Probe", [(x, 530), (x, 870)])
    facts.append(
        (
            "Sweeps",
            f"{sum(bool(v[0]) for v in sweeps.values())}/{len(sweeps)} blocked"
            if sweeps
            else "Untested",
        )
    )
    return dict(
        title="Which part of the edge is still open?",
        svg=m.svg(f"Northing {north}   ·   E → mm   ·   +{z}", 1000),
        facts=facts,
        trace="Rows separate roles. Circles locate gaps even below one pixel. Blue ticks are probe stations.",
        note="Solid strokes show the requested extent under any marked gaps. The dotted interval leads to the tea bridge. Read equal-height coverage separately from the four opposed sweeps.",
        sources=[d / "review.json", d / "probe.log"],
        eyes=[(d / "finished/turn.png", "Upper approach · full detail")],
    )


def section(path, key):
    d = path / key
    report = read(d / "review.json")
    p = report["plan"]
    member = "rise" if key == "saffron" else "link"
    axis = 0 if member == "rise" else 1
    a, b = p[member]
    l, r = a[axis], b[axis]
    m = Marks([l - 900, a[2] - 1250, r + 1100, b[2] + 1200], "Vertical section")
    for side, extent in ((a, -1300), (b, 1400)):
        u = side[axis]
        m.path(
            "context",
            "approach level",
            [
                (u + extent, side[2] - 280),
                (u, side[2] - 280),
                (u, side[2]),
                (u + extent, side[2]),
            ],
        )
        m.text((u - 280, side[2] - 560), f"+{side[2]}")
    q = report["cuts"].get(member, [])
    if len(q) == 4:
        m.path("actual", "Bound incline", [q[0], q[1], q[3], q[2], q[0]])
    m.path("intent", "Required bearings", [(l, a[2]), (r, b[2])])
    if not axis:
        x, _, lo, t, _, hi = p["under"]
        m.area("intent", "Through lane", [x, lo, t, hi])
        m.text((x - 350, lo + 500), "Lane · 2,100")
    errors = report.get(member + "_collider_mm")
    if errors and max(errors):
        m.pin((l, a[2]), "Low seat")
        m.text((l - 220, a[2] + 600), f"× {errors[0]:g} mm", True)
    route = "tea" if axis else "blend"
    walks = read(d / "finished.json").get(route) or read(d / "failed.json").get(
        route, []
    )
    if walks:
        m.path(
            "walk",
            route,
            [(v[axis], v[2]) for v in walks if l - 900 <= v[axis] <= r + 900],
        )
    pose = "profile" if axis else "arch"
    return dict(
        title="Does the bridge meet both decks?"
        if axis
        else "Can the lane pass under the stair?",
        svg=m.svg(
            "N →   U ↑   ·   bridge" if axis else "E →   U ↑   ·   through the flight",
            1000,
        ),
        facts=[
            ("Member", p["fixtures"][member]),
            ("End errors", str(errors) + " mm" if errors else "Unknown"),
            ("Walk · " + route, walked(d, route)),
            *(
                []
                if axis
                else [
                    (
                        "Lane · visual",
                        clearance_label(report["checks"].get("under/visual")),
                    ),
                    (
                        "Lane · body",
                        clearance_label(report["checks"].get("under/collider")),
                    ),
                    ("Walk · silk", walked(d, "silk")),
                ]
            ),
        ],
        note="Support shown from measured collider corners. The dashed segment joins the design bearings. The blue path projects actual travel into the section. It can end early.",
        trace="Only the selected level and direction are shown. A walk does not test the whole width.",
        sources=[
            d / "review.json",
            d / "finished.log",
            d / "failed.log",
            d / "finished.json",
            d / "failed.json",
        ],
        eyes=[(d / level / (pose + ".png"), level) for level in ("plain", "finished")],
    )


def clearance_label(value):
    return "Unknown" if value is None else ("Obstructed" if value else "Clear")


def elevation(path, key):
    d = path / key
    row = read(d / "review.json")
    p = row["plan"]
    x, y, z, r, t, u = p["light"]
    m = Marks([x - 3000, z - 1550, r + 850, u + 700], "South face")
    for name, (a, b) in row.get("front", {}).items():
        m.area("context", name, [a[0], a[2], b[0], b[2]])
    m.area("intent", "Light", [x, z, r, u])
    for name, (a, b) in (row.get("at_light") or {}).items():
        m.area("issue", name, [max(a[0], x), max(a[2], z), min(b[0], r), min(b[2], u)])
    m.text((x + 85, u - 350), "Light" if p["light_use"] == "clear" else "Panel")
    return dict(
        title="Where does the canopy meet the light?",
        svg=m.svg("South elevation · E →   U ↑", 1000),
        facts=[
            ("Request", "Keep clear" if p["light_use"] == "clear" else "Blank panel"),
            (
                "Result",
                "Exempt"
                if p["light_use"] == "blank"
                else clearance_label(row["checks"].get("light")),
            ),
            (
                "Face",
                p["fixtures"]["pane"] if p["light_use"] == "clear" else "Blank panel",
            ),
            (
                "At face",
                (", ".join(row["at_light"]) or "No contact")
                if row.get("at_light") is not None
                else "Unknown",
            ),
            ("Depth band", f"N {y}–{t}"),
        ],
        trace="Elevation projects member bounds. Occlusion depends on the eye. No route check here.",
        note="Hatching shows projected contact in the band. A blank panel has no exposure promise. Overlap is independent of that decision.",
        sources=[d / "review.json"],
        eyes=[(d / "finished/glimpse.png", "View from the street")],
    )


def page(out, items, selected):
    def link(p):
        return escape(Path(os.path.relpath(p, out)).as_posix(), quote=True)

    caption, adapter, root, key = items[selected]
    row = adapter(root, key)
    nav = "".join(
        f'<option value="{i}.html" {"selected" if i == selected else ""}>{escape(t)}</option>'
        for i, (t, *_) in items.items()
    )
    facts = "".join(
        f"<dt>{escape(k)}</dt><dd>{escape(str(v))}</dd>" for k, v in row["facts"]
    )
    sources = " · ".join(
        f'<a href="{link(p)}">{escape(p.name)}</a>'
        for p in row["sources"]
        if p.is_file()
    )
    pics = "".join(
        f'<figure><a href="{link(p)}"><img src="{link(p)}" alt="{escape(label)}"></a><figcaption>{escape(label)} · {escape(key)}</figcaption></figure>'
        for p, label in row["eyes"]
        if p.is_file()
    )
    if not pics:
        pics = "<p>Camera evidence unavailable for this case.</p>"
    legend = (
        "Solid extent · dotted opening · hatched gap"
        if adapter == edge
        else "Dashed request · grey context · hatching for contact"
        if adapter == elevation
        else "Dashed request · pale body · blue walk · hatched conflict"
    )
    return f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>{escape(caption)}</title><style>{STYLE}</style>
<header><b>Via · Spatial review</b><select aria-label="Review question" onchange="location.href=this.value">{nav}</select>
<small>World millimetres</small></header><main>
<small>{escape(caption)} &nbsp; / &nbsp; {escape(key)}</small>
<h1>{escape(row["title"])}</h1>
<article class="grid"><figure>{row["svg"]}<figcaption>{legend}</figcaption></figure>
<div><dl>{facts}</dl><p class="note">{escape(row["trace"])}</p><p>{sources}</p></div></article>
<p>{escape(row["note"])}</p>
<h2>At the site</h2><div class="eyes">{pics}</div>
<p>Only pictured cuts and sampled paths were examined. Open a view at its original size to inspect the finish.</p>
</main>"""


def compose(out, exchange_dir=None, bellport_dir=None):
    out.mkdir(exist_ok=True, parents=True)
    items = {}
    if exchange_dir:
        for key in (
            "shift_quayside",
            "base",
            "shift",
            "shift_join",
            "refit_join",
            "refit_join_slide",
        ):
            items[key] = (
                "Exchange · " + key.replace("_", " "),
                exchange,
                exchange_dir,
                key,
            )
    if bellport_dir:
        for adapter, keys in (
            (turn, ("queue", "saffron", "courtyard")),
            (section, ("saffron", "stranded", "courtyard")),
            (edge, ("nick", "void", "brick", "handoff")),
            (elevation, ("canopy", "panel", "saffron")),
        ):
            for key in keys:
                items[adapter.__name__ + "-" + key] = (
                    "Bellport · " + adapter.__name__ + " / " + key,
                    adapter,
                    bellport_dir,
                    key,
                )
    for i, name in enumerate(items):
        html = page(out, items, name)
        (out / (name + ".html")).write_text(html, encoding="utf-8")
        if i == 0:
            (out / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--exchange", type=Path)
    parser.add_argument("--bellport", type=Path)
    flags = parser.parse_args()
    if not flags.exchange and not flags.bellport:
        parser.error("Supply a completed example run")
    compose(flags.out, flags.exchange, flags.bellport)
