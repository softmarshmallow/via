"""Disposable drawings. SVG coordinates are projected, never fed back to a build."""

import argparse
import json
import sys
import tomllib
from html import escape
from math import dist
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inspect_market import PANE

INK = "#203750"
SEA = "#147c76"
RUST = "#bd4729"
GOLD = "#be892a"
PALE = "#dbe9e5"


class Sheet:
    def __init__(self, title, axes, bounds):
        self.title, self.axes = title, axes
        left, bottom, right, top = bounds
        self.bottom = bottom
        self.scale = min(560 / (right - left), 300 / (top - bottom))
        self.left = (left + right - 560 / self.scale) / 2
        self.items = []

    def point(self, p):
        return (
            32 + self.scale * (p[0] - self.left),
            330 - self.scale * (p[1] - self.bottom),
        )

    def line(self, key, points, colour=INK, fill="none", weight=2, dash=""):
        pts = " ".join("{:.2f},{:.2f}".format(*self.point(p)) for p in points)
        self.items.append(
            f'<polyline points="{pts}" stroke="{colour}" fill="{fill}" '
            f'stroke-width="{weight}" stroke-dasharray="{dash}">'
            f"<title>{escape(key)}</title></polyline>"
        )

    def box(self, key, rect, colour=INK, fill=PALE):
        a, b, c, d = rect
        self.line(key, [(a, b), (c, b), (c, d), (a, d), (a, b)], colour, fill, 1.4)

    def label(self, p, text, colour=INK):
        x, y = self.point(p)
        self.items.append(
            f'<text x="{x + 3:.1f}" y="{y - 5:.1f}" fill="{colour}">{escape(text)}</text>'
        )

    def html(self):
        return (
            f'<article><h2>{escape(self.title)}</h2><svg viewBox="0 0 630 360">'
            + "".join(self.items)
            + f"</svg><footer>{escape(self.axes)}</footer></article>"
        )


def page(out, name, note, sheets, links=(), views=()):
    out.write_text(
        """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<style>body{font:16px/1.6 system-ui;color:#203750;background:#f3f0e8;max-width:1380px;margin:3% auto;padding:0 3%}
main{display:grid;gap:18px;grid-template-columns:repeat(auto-fit,minmax(min(100%,520px),1fr))}
article{background:white;padding:16px;border-top:4px solid #147c76}svg{width:100%}
h2{font-size:18px;margin:0}text{font:14px system-ui;paint-order:stroke;stroke:white;stroke-width:3.5}
a,footer{color:#14625d}a{display:inline-block;margin:0 1em 1em 0}p{max-width:90ch}img{width:100%}</style>"""
        + f"<title>{escape(name)}</title><h1>{escape(name)}</h1><p>{escape(note)}</p>"
        + "".join(f'<a href="{escape(h)}">{escape(t)}</a>' for h, t in links)
        + "<main>"
        + "".join(
            f'<article><h2>{escape(t)}</h2><img alt="{escape(t)}" src="{escape(h)}"></article>'
            for h, t in views
        )
        + "".join(s.html() for s in sheets)
        + "</main>",
        encoding="utf-8",
    )


def layout(p):
    x, g, h, d = (p[k] for k in ("stair", "mouth", "level", "door"))
    for title in (
        "Site · approaches",
        "Lower cut · +1200",
        f"Gallery cut · +{h + 500}",
    ):
        s = Sheet(
            title,
            "E →   N ↑   mm · world.toml / step.market.params",
            (-500, -5200, 9000, 6000),
        )
        s.box("workshops", (0, 2400, 6000, 5500))
        s.box("tower", (6000, 2400, 8000, 5500))
        s.box("cooper · nominal envelope", (6000, 1500, 8000, 2600), GOLD, "#f5e3c7")
        lower = title.startswith("Lower")
        s.box(
            "gallery above arcade",
            (0, 0, 6000, 2400),
            SEA,
            "none" if lower else "#edf6f3",
        )
        top = -4800 + 4800 * 1200 / h if lower else 0
        s.box("stair", (x, -4800, x + 1000, top), INK)
        if lower:
            s.line(
                "above cut",
                [(x, top), (x, 0), (x + 1000, 0), (x + 1000, top)],
                INK,
                "none",
                1,
                "4 4",
            )
            for a in (100, 5650):
                s.box("support", (a, 450, a + 250, 700), INK, INK)
        s.line("shop approach", [(d, 100), (d, 2400)], SEA, "none", 4, "6 3")
        s.label((d, 2400), f"door {d}")
        s.label((6000, 3200), "tower")
        s.label((x, -4500), f"↑ stair {x}–{x + 1000}")
        if x:
            s.box("residual strip", (0, -4800, x, 0), GOLD, "none")
            s.label((0, -2100), p["strip"] or "?")
        if not lower:
            for a, b in ((0, g), (g + 1000, 6000)):
                if p["protection"]:
                    s.line("required rim", [(a, 0), (b, 0)], RUST, "none", 5)
                else:
                    s.line("advisory rim", [(a, 0), (b, 0)], GOLD, "none", 3, "5 5")
            if not p["protection"]:
                s.label((3500, -300), "advisory only", GOLD)
            s.label((2000, 50), f"open {g}–{g + 1000}")
            if title.startswith("Gallery"):
                s.line(
                    "turn",
                    [(x + 500, 0), (x + 500, 1200), (d, 1200)],
                    SEA,
                    "none",
                    3,
                    "5 4",
                )
        yield s
    s = Sheet(
        "Across the shutters · looking north",
        "E →   U ↑   mm · desired pane in amber",
        (0, 0, 9000, 9400),
    )
    for i in range(3):
        z = i * h
        s.box("storey", (0, z, 6000, z + h))
        s.label((250, z + 125), f"+{z}")
        if i < 2:
            s.box("door", (d - 600, z, d + 600, z + 2200), SEA, "white")
    s.box("tower", (6000, 0, 8000, 9000))
    s.box("pane", PANE, GOLD, "white")
    yield s
    s = Sheet(
        "Across the strip · stair halfway",
        "E →   U ↑   mm · N −2400 · projection of gallery behind",
        (-500, -500, 6500, 4300),
    )
    s.line("street", [(0, 0), (6000, 0)], INK)
    s.line("behind", [(0, h), (6000, h)], SEA, "none", 2, "5 4")
    s.box("stair", (x, 0, x + 1000, h // 2))
    s.label((x, h // 2), f"+{h // 2}")
    if x:
        s.label((0, 150), f"{x} mm", GOLD)
    yield s
    s = Sheet(
        "Along the stair · projected street",
        f"N →   U ↑   mm · E {x + 500} · dashed planned floors",
        (-5200, -500, 6000, 9400),
    )
    s.line("street", [(-5000, 0), (0, 0), (2400, h), (5600, h)], GOLD)
    s.line("rise", [(-4800, 0), (0, h), (2400, h)], SEA, "none", 5)
    s.label((0, h), f"turn +{h}")
    for i in range(4):
        s.line("workshop", [(2400, i * h), (5500, i * h)], INK, "none", 2, "6 3")
    yield s


def survey(folder):
    """Station and Village, from final feature IDs and the delivered grid."""
    import numpy as np

    rows = json.loads((folder / "features.json").read_text())["features"]
    flights = sorted(
        (f for f in rows if f["kind"] == "flight" and f["name"].startswith("stair_")),
        key=lambda f: f["attrs"]["z0"],
    )
    decks = [f for f in rows if f["kind"] == "storey"]
    if not decks:
        raise ValueError("Expected Station or Village storeys in features.json")
    site = Sheet(
        "Site · all floor outlines",
        "E →   N ↑   metres · door paths in amber",
        (0, 13, 64, 51),
    )
    for f in decks:
        for piece in f["pieces"]:
            pts = piece["outer"]
            site.line(f["name"], pts + pts[:1], SEA)
    for f in rows:
        if f["kind"] == "doorway":
            site.line(f["name"], f["points"], GOLD, "none", 4)
    yield site
    if flights:
        meets = json.loads((folder / "meets.json").read_text())["meets"]
        ends = {
            m["a"]: m["b"].removesuffix(".floor")
            for m in meets
            if m["b"].endswith(".floor")
        }
        section = Sheet(
            "Unfolded flights · landings omitted",
            "run →   U ↑   m · z0 to z1 by chainage",
            (0, 0, 18, 11),
        )
        offset = 0
        for f in flights:
            a = f["attrs"]
            s = Sheet(
                f"{f['name']} · +{a['z0']} to +{a['z1']} m",
                "E →   N ↑   m · upper cut with approach below",
                (16, 28, 24, 36),
            )
            deck = next(d for d in decks if d["name"] == ends[f["name"] + ".end"])
            for piece in deck["pieces"]:
                ring = piece["outer"]
                s.line(deck["name"], ring + ring[:1], SEA, PALE)
            pts = [p[:2] for p in f["points"]]
            s.line(f["name"], pts, RUST, "none", 5)
            s.label(pts[0], "foot")
            s.label(pts[-1], "arrival")
            s.label((19, 32), deck["name"])
            length = sum(map(dist, pts, pts[1:]))
            section.line(
                f["name"],
                [(offset, a["z0"]), (offset + length, a["z1"])],
                SEA,
                "none",
                5,
            )
            section.label((offset, a["z0"]), f"{f['name']} +{a['z0']}")
            offset += length
            yield s
        section.label((offset, a["z1"]), f"+{a['z1']}")
        yield section
    else:
        grid = np.load(folder / "fields/height.npy")
        frame = json.loads((folder / "manifest.json").read_text())["frame"]
        ox, oy = frame["extent"][:2]
        step = frame["resolution"]
        i = round((18 - ox) / step)
        samples = [
            (oy + j * step, z)
            for j, z in enumerate(grid[:, i])
            if 14 <= oy + j * step <= 48
        ]
        s = Sheet(
            f"Street section · E {ox + i * step:g} m",
            f"N →   U ↑   m · terrain posts every {step:g} m, schematic slab spans",
            (14, 5, 48, 23),
        )
        s.line("height.npy", samples, RUST)
        for f in decks:
            for piece in f["pieces"]:
                xs, ys = zip(*piece["outer"])
                if min(xs) <= ox + i * step <= max(xs):
                    z = f["attrs"]["level"]
                    s.line(f["name"], [(min(ys), z), (max(ys), z)], SEA, "none", 4)
                    s.label((min(ys), z), f"+{z}")
        yield s


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--build", type=Path)
    parser.add_argument("--change", action="append", default=[])
    args = parser.parse_args()
    if args.build:
        page(
            args.output,
            args.build.name,
            "Hover for IDs in features.json. Floor projections do not assert contact or clearance.",
            survey(args.build),
        )
    else:
        doc = tomllib.loads(Path(__file__).with_name("world.toml").read_text())
        params = doc["step"]["market"]["params"].copy()
        for change in args.change:
            params.update(
                doc["change"][change]
                .get("step", {})
                .get("market", {})
                .get("params", {})
            )
        page(
            args.output,
            "Exchange / sketch",
            "Study the stair mouth. Solid red marks a request, dashed amber an advisory edge. "
            "The section projects the upper bank. Neighbour positions are schematic.",
            layout(params),
        )
