"""Edit the brief against a prepared town. Nothing here is read by the worker."""

import argparse
import json
from pathlib import Path
import sys
from html import escape

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "steps"))
from saffron import plan


def overview(data, p, close=False, level=2000):
    left, top, span = (43, 43, 37) if close else (-180, 204, 360)
    scale = 720 / span

    def xy(x, y):
        return (round((x - left) * scale, 2), round((top - y) * scale, 2))

    def points(path):
        return " ".join("%s,%s" % xy(*v[:2]) for v in path)

    out = ['<svg viewBox="0 0 720 610" xmlns="http://www.w3.org/2000/svg">']

    def box(key, x, y, r, t, colour):
        a, b = xy(x, t)
        out.append(
            f'<rect x="{a}" y="{b}" width="{(r - x) * scale}" height="{(t - y) * scale}" fill="{colour}" stroke="#38525b"><title>{escape(key)}</title></rect>'
        )

    def label(x, y, name):
        a, b = xy(x, y)
        out.append(f'<text x="{a}" y="{b}">{escape(name)}</text>')

    def line(key, path, stroke, width, dash=""):
        out.append(
            f'<polyline points="{points(path)}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-dasharray="{dash}"><title>{escape(key)}</title></polyline>'
        )

    if not close:
        box("Sea · schematic", -181, -102, 181, -25, "#b4d6d9")
    for i, poly in enumerate(data["footprints"]):
        out.append(
            f'<polygon points="{points(poly)}" fill="#dad8cd" stroke="#aaa89e"><title>Footprint {i}</title></polygon>'
        )
    for name, path in data["paths"].items():
        if len(path) > 1:
            line(name, path, "#bba894", 4 if close else 2)
    x, y = [v / 1000 for v in p["shop"]]
    n, back = p["rim"][2] / 1000, p["rear"] / 1000
    tea = p["tea"][1] / 1000
    if close:
        box("Passage", x - 9, y, x - 3, y + 10, "#d8b176")
        box("Perfume", x - 3, y, x + 3, back, "#e4d0a2")
        box("Loggia", x - 3.5, tea, x + 3.5, tea + 3.6, "#c4d4bb")
        label(x - 8.7, y + 2, "Arch")
        label(x - 2.6, y + 2, "Perfumer")
        label(x - 3, tea + 2, "Tea porch")
        label(46, 34, "Bourse")
        label(48, 14.7, "Spice Row")
        if level > 2000:
            box("Deck", x - 3, back, x + 3, n, "#d1e7e5")
            box(
                "Link",
                p["opening"][0] / 1000,
                n,
                p["opening"][1] / 1000,
                tea,
                "#b9d9d2",
            )
            box("Turn", *[p["turn"][i] / 1000 for i in (0, 1, 3, 4)], "#fefbf3")
        lane = p["rise"][0][1] / 1000
        start, end = (a[0] / 1000 for a in p["rise"])
        box(
            "Flight" if level > 2000 else "Flight overhead",
            start,
            lane - 1.25,
            end,
            lane + 1.25,
            "#e6e2d8" if level == 2000 else "#a9c9c4",
        )
        for i in range(1, 23):
            j = start + (end - start) * i / 23
            line("tread", [(j, lane - 1.25), (j, lane + 1.25)], "#a3947e", 1)
        names = ("silk", "cloth") if level == 2000 else ("blend", "tea")
        for name in names:
            pts = [[q[0] / 1000, q[1] / 1000] for q in p["walks"][name]]
            line(
                name,
                pts,
                "#133f58" if name in ("silk", "blend") else "#a04b24",
                4,
                "8 5" if name in ("cloth", "tea") else "",
            )
        if level == 2000:
            label(46, 37, "Shared walk")
        label(44, 41.6, "N ↑    ENU metres")
        line("5 m", [(72, 15), (77, 15)], "#153941", 4)
        label(72, 15.4, "5 m")
    else:
        box("Saffron Passage", 49, 13, 71, 40, "#e09c49")
        for x, y, label_ in [
            (-27, 187, "North gate"),
            (-154, 66, "Garden road"),
            (-97, 15, "Dyers"),
            (-72, -36, "Salt house"),
            (-27, -7, "Customs"),
            (76, 24, "Saffron Passage"),
            (93, 1, "Shipyard"),
            (14, 109, "Abbey"),
            (-59, -85, "Beacon"),
            (-168, 184, "N ↑"),
        ]:
            label(x, y, label_)
        line("50 m", [(95, -75), (145, -75)], "#153941", 4)
        label(95, -70, "50 m")
    return "".join(out) + "</svg>"


def render(site, out, depth):
    data = json.loads((site / "export/buildings/town.json").read_bytes())
    p = plan(data["positions"], {"perfume_mm": depth})
    low, high = p["link"]
    x, y, z, r, t, h = p["under"]
    changes = f"""<section><p>Keep the arch, cloth crossing and tea porch fixed.
The rear of the {depth / 1000:g} m perfume lease moves the public stair and near bridge seat together.</p>
<dl><dt>Back wall</dt><dd>N {p["rear"] / 1000:g} m</dd>
<dt>Flight axis</dt><dd>N {p["rise"][0][1] / 1000:g} m</dd>
<dt>Bridge</dt><dd>N {low[1] / 1000:g} → {high[1] / 1000:g} m</dd>
<dt>Rise</dt><dd>+{low[2] / 1000:g} → +{high[2] / 1000:g} m</dd>
<dt>Lane under flight</dt><dd>{(r - x) / 1000:g} m wide × {(h - z) / 1000:g} m high</dd></dl>
<p>Read the street and shop separately. Check the lane in section. White space between the plots makes no claim about access.</p></section>"""
    charts = [
        ("Town · site in amber", overview(data, p)),
        ("Street · +2 m", overview(data, p, True)),
        ("What follows the lease?", changes),
        ("Shop · +6.2 to +6.8 m", overview(data, p, True, 6200)),
    ]
    out.write_text(
        """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>Saffron Passage · layout</title><style>body{background:#f9f6ef;color:#1c3943;font:16px/1.55 system-ui;margin:3% auto;padding:0 4%;max-width:1450px}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(540px,100%),1fr));gap:22px}
svg{display:block;width:100%;background:white}text{font:600 17px system-ui;fill:#123444;paint-order:stroke;stroke:white;stroke-width:4}
h1,h2{font-family:Georgia;font-weight:normal}p{max-width:70ch}
section{background:white;padding:1rem 1.5rem}dl{display:grid;grid-template-columns:1fr 1.3fr}dt,dd{border-top:1px solid #ccc;margin:0;padding:8px 0}dt{font-weight:600}</style>
<h1>Saffron Passage</h1><p>The town shows existing routes and selected footprints. Amber marks the eastern leases.
The street and shop drawings are proposals. The crossing under the stair stays on the street.
Dashed lines mark the cloth bypass below and tea route above. The white square is reserved for turning.</p>
<main>"""
        + "".join(f"<article><h2>{t}</h2>{s}</article>" for t, s in charts)
        + "</main>",
        encoding="utf-8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("site", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--depth", type=int, default=10000)
    args = parser.parse_args()
    render(args.site, args.out, args.depth)
