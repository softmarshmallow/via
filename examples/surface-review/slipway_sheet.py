"""Read one slipway.py report on stdin. Everything in the sheet is disposable."""

from html import escape
import json
import math
import sys


def view(row, eye):
    screen = row["projection"] == "XZ"

    def project(p):
        x, y, z = p
        if not eye:
            return (250 + x / 7, 250 - z / 7) if screen else (250 + (x-1500) / 7, 140 - y / 7)
        # Eyes at (360,-2800,1500) looking north and (-1600,0,1500) looking uphill.
        across, run, pitch = (x-360, y+2800, .25) if screen else (-y, x+1600, .5)
        down = 1500 - z
        scale = (355 if screen else 390) / (run + pitch * down)
        return 250 + scale * across * math.hypot(1, pitch), 140 + scale * (down - pitch * run)

    def mesh(triangles, style):
        for tri in triangles:
            xy = " ".join("%.2f,%.2f" % project(p) for p in tri)
            yield f'<polygon points="{xy}" class="{style}"/>'

    label = "Eye at 1.5 m" if eye else row["projection"] + " · 7 mm per drawing unit"
    parts = []
    if not eye:
        parts.extend(mesh(row["request"], "required" if row["stock"] is not None else "unseen"))
    parts.extend(mesh(row["stock"] or (), "plain" if eye else "measured"))
    if not eye:
        # Each request is drawn by quad(). Outline it even when completely covered.
        for first, second in zip(row["request"][::2], row["request"][1::2]):
            parts.extend(mesh([(*first, second[1])], "outline"))
    if row["stock"] is None and eye:
        parts.append('<text x="250" y="140" text-anchor="middle">No capture</text>')
    if not eye and "first_gap_mm" in row:
        for y in row["first_gap_mm"]:
            height = project((0, int(y), 0))[1]
            parts.append(f'<path d="M36 {height} h428" stroke="#222a4b" stroke-dasharray="6 5"/>')
    return f'<figure><svg viewBox="0 0 500 280">{"".join(parts)}</svg><figcaption>{label}</figcaption></figure>'


def sheet(data):
    yield """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Slipway and screen</title>
<style>
body{max-width:1060px;margin:auto;padding:3%;background:#faf9f5;color:#153337;font:17px/1.5 system-ui}
h1,h2{font:normal 2.5em Georgia;margin:.25em 0}h2{font-size:1.75em}p{max-width:78ch}
article{border-top:1px solid #acc2be;padding:16px 0;break-inside:avoid}
div{display:flex;flex-wrap:wrap;gap:14px}figure{margin:0;flex:1 1 310px}
svg{width:100%;background:#e8eeec}.required{fill:#ed9368}.unseen{fill:none;stroke:#808888}
.outline{fill:none;stroke:#49217a;stroke-width:2}.measured{fill:#137468;fill-opacity:.84;stroke:#174e46}
.plain{fill:#247a70;stroke:#247a70;stroke-width:.5}
small,figcaption{font:14px ui-monospace,monospace}summary{cursor:pointer}pre{overflow:auto;font-size:14px}
</style><body><small>VIA / SPATIAL DESIGN III</small><h1>Slipway and screen</h1>
<p>Violet outlines the request. Teal shows the delivered triangles. Orange marks exposed
areas inside the request. Dashes locate three line tests. Check the numbers for narrow
gaps. The eye view shows only the supplied faces.</p>
<p>All coordinates are east, north and up in mm. Motion, load capacity, lighting and artistic
acceptance remain untested. Expand any case to see its inputs and findings.</p>"""
    for name, row in data["sections"].items():
        yield f'<article><h2>{escape(name)}</h2><div>{view(row, False)}{view(row, True)}</div>'
        verdict = ("Unknown · " + escape(row["unknown"]) if "unknown" in row
                   else f'{row["missing_mm2"]:,} mm² missing')
        yield f'<p>Requested {row["required_mm2"]:,} mm² in {row["projection"]} · <b>{verdict}</b></p>'
        if "first_gap_mm" in row:
            for y, gap in row["first_gap_mm"].items():
                result = (f'first gap {gap["deficit_mm"]} mm at {gap["distance_mm"]} mm'
                          if gap else "continuous")
                yield f'<small>N {int(y):+} mm · {result}</small><br>'
        yield f'<details><summary>Inspect record</summary><pre>{escape(json.dumps(row, indent=2))}</pre></details></article>'
    tops, trials = data["trestles"], data["comparisons"]
    lost = [r for r in trials if r["narrow"] != r["eligible"]]
    same = sum(r["narrow"]["first"] == r["eligible"]["first"] for r in lost)
    wide = sum(r["wide"] == r["eligible"] for r in trials)
    yield f"""<article><h2>What changes the first finding?</h2>
<p>On separate flat tops, {sum(tops["individual"])} of {len(tops["individual"])} interior
lines hold. The continuous incline first lacks support for {tops["incline"]["deficit_mm"]} mm.
Inserting a vertex 200 mm along it gives {tops["divided"]["deficit_mm"]} mm.
No movement between tops was measured.</p>
<p>On the feed table, allowing for width matched all eligible results in {wide} of
{len(trials)} comparisons. Endpoint bounds alone lost conflicts in {len(lost)}.
In {same} of those, the first hit still matched. See <code>comparisons</code> in the JSON
for direction, frame, candidates and conflicts.</p></article></body></html>"""


if __name__ == "__main__":
    print("\n".join(sheet(json.load(sys.stdin))))
