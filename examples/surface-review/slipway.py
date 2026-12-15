"""Static review of a slipway and a screen. ENU mm, exact unless marked rounded."""

from dataclasses import asdict
from fractions import Fraction
from itertools import product
import json
import os
import sys

if not sys.flags.isolated and os.getenv("VIA_TEST_SOURCE"):
    from lib.review import geometry as g, surfaces as s
    from lib.masonry.curve import solid_intervals
else:
    import via

    g, s = via.library("review.geometry"), via.library("review.surfaces")
    # This authoring package ships as library source, without a public module ID.
    sys.path.insert(0, str(via.runtime_path() / "lib"))
    from masonry.curve import solid_intervals


def quad(a, b, c, d):
    return ((a, b, c), (c, d, a))


def projected(poly, axis):
    """Area on XY or XZ, in squared input units. Keep the rational patch vertices."""
    return abs(sum(a[0] * b[axis] - b[0] * a[axis]
                   for a, b in zip(poly, poly[1:] + poly[:1]))) / Fraction(2)


def backing(required, stock, axis):
    """For one known plane with nonoverlapping panels. Never sum duplicate cover."""
    def integral(value):
        if value != int(value):
            raise ValueError("Preserve fractional areas before using this sheet for other stock.")
        return int(value)

    area = sum(projected(t, axis) for t in required)
    row = dict(required_mm2=integral(area), missing_mm2=None)
    if stock is None:
        return dict(row, unknown="No capture. Supply the installed faces.")
    faces = [f for name, mesh in (("request", required), ("stock", stock))
             for f in s.visual_faces(g.Part(name, mesh), uncertainty_um=0)]
    common = repeated = 0
    for hit in s.overlaps(faces):
        size = projected(hit.patch_um, axis) / 1_000_000
        if hit.first[0] == hit.second[0]:
            repeated += size
        else:
            common += size
    row.update(pair_sum_mm2=integral(common), repeated_mm2=integral(repeated))
    if repeated:
        return dict(row, unknown="Overlapping triangles. Inspect the diagonal before summing.")
    return dict(row, missing_mm2=integral(area - common))


def apron(left, right):
    return quad((0, left, 0), (3000, left, 600), (3000, right, 600), (0, right, 0))


def screen(left, right):
    return quad((left, 0, 0), (right, 0, 0), (right, 0, 1500), (left, 0, 1500))


def line(y):
    return (0, y, 0), (3000, y, 600)


def launch(half_width, *, stale=None):
    """A single yard edit. Hold old stock only to simulate a missed refit."""
    width = half_width if stale is None else stale
    return apron(-half_width, half_width), apron(-width, width)


def sections():
    """The yard owns the extent. The projectionist chooses one picture or two."""
    full, stock = launch(700)
    rails = apron(-700, -100) + apron(100, 700)
    a, b, c = stock[0]
    d = stock[1][1]
    panels = screen(-1200, -90) + screen(90, 1200)
    cases = [
        ("Full apron", full, stock),
        ("Short side", full, apron(-700, 300)),
        ("Slot", full, apron(-700, 210) + apron(225, 700)),
        ("Wrong diagonal", full, ((a, b, d), (a, b, c))),
        ("Open middle", full, rails),
        ("Cradle", apron(-560, -440) + apron(440, 560), rails),
        ("Wider brief", *launch(800, stale=700)),
        ("Refit", *launch(800)),
        ("Removed stock", full, ()),
        ("Lost capture", full, None),
        ("Panorama", screen(-1200, 1200), panels),
        ("Two pictures", screen(-1200, -90) + screen(90, 1200), panels),
    ]
    for name, required, stock in cases:
        vertical = all(y == 0 for tri in required for _, y, _ in tri)
        row = dict(request=required, stock=stock, projection="XZ" if vertical else "XY",
                   **backing(required, stock, 2 if vertical else 1))
        if not vertical and stock is not None:
            bed = g.Support("apron", stock)
            # Only the line is queried. There are no obstacles in this pass.
            body = g.Envelope(700, 1800, 1200, 0)
            row["first_gap_mm"] = {
                str(y): asdict(hit) if (hit := g.clearance(line(y), body, [], [bed])) else None
                for y in (-500, 0, 500)
            }
        yield name, row


def trestles():
    """Three independent flat tops under a continuous rising line."""
    tops = [g.Support(str(i), quad((x, -400, z), (x + 500, -400, z),
                                  (x + 500, 400, z), (x, 400, z)))
            for i, (x, z) in enumerate(((0, 0), (500, 100), (1000, 200)))]
    body = g.Envelope(250, 1800, 1200, 0)
    start, end = (0, 0, 0), (1500, 0, 300)
    continuous = g.clearance((start, end), body, [], tops)
    divided = g.clearance((start, (200, 0, 40), end), body, [], tops)
    discrete = [g.clearance(((500*i + 50, 0, 100*i), (500*i + 450, 0, 100*i)), body, [], [top])
                for i, top in enumerate(tops)]
    return dict(incline=asdict(continuous), divided=asdict(divided),
                individual=[hit is None for hit in discrete])


def turn(p):
    x, y, z = p
    return round((3*x - 4*y) / 5) + 50, round((4*x + 3*y) / 5) - 30, z + 65


def fixture(seam, place):
    """One placed batch. Only the table is eligible for support."""
    def face(*points):
        return quad(*map(place, points))

    route = tuple(map(place, ((0, 0, 0), (1000, 0, 250))))
    plates = tuple(t for l, r in ((0, seam), (seam, 1000))
                   for t in face((l, -200, l//4), (r, -200, r//4),
                                 (r, 200, r//4), (l, 200, l//4)))
    parts = (
        g.Part("fin", (), face((550, 125, 210), (600, 125, 210), (600, 175, 210), (550, 175, 210))),
        g.Part("lip", face((35, -80, 45), (45, -80, 45), (45, 80, 45), (35, 80, 45))),
        g.Part("below", face((0, -60, -90), (500, -60, -90), (500, 60, -90), (0, 60, -90))),
        g.Part("flag", face((100, -60, 90), (150, -60, 90), (150, 60, 90), (100, 60, 90)),
               category="decoration"),
    )
    return route, g.Support("table", plates), parts


def crop(route, parts, pad):
    """Closed bounds for obstacles in this fixture. Leave eligible support intact."""
    bounds = [(min(axis) - pad, max(axis) + pad) for axis in list(zip(*route))[:2]]
    bounds.append((min(p[2] for p in route), max(p[2] for p in route) + 200))

    def meets(part):
        vertices = [p for f in part.triangles + part.colliders for p in f]
        return all(min(vals) <= hi and max(vals) >= lo
                   for vals, (lo, hi) in zip(zip(*vertices), bounds))

    return tuple(p for p in parts if meets(p))


def inspect(route, bed, parts, tolerance=0):
    entry = tuple(b - a for a, b in zip(*route))[:2]
    zone = g.Reservation("feed", bed.id, *route, 150, 0, 200, ("solid",))
    body = g.Envelope(150, 200, 100, tolerance)
    first = g.clearance(route, body, parts, [bed])
    return dict(first=asdict(first) if first else None,
                conflicts=[asdict(h) for h in g.conflicts(zone, parts, [bed], entry)])


def comparisons():
    frames = {"local": lambda p: p, "quarter": lambda p: (-p[1], p[0], p[2]), "turned": turn}
    for (name, place), seam, lip, direction in product(frames.items(), (320, 332), (True, False), (1, -1)):
        route, bed, parts = fixture(seam, place)
        route = route[::direction]
        parts = tuple(p for p in parts if p.category == "solid" and (lip or p.id != "lip"))
        narrow, wide = (crop(route, parts, pad) for pad in (0, 150))
        yield dict(frame=name, seam=seam, lip=lip, direction=direction, route=route,
                   eligible_ids=[p.id for p in parts], wide_ids=[p.id for p in wide],
                   narrow_ids=[p.id for p in narrow],
                   eligible=inspect(route, bed, parts),
                   wide=inspect(route, bed, wide), narrow=inspect(route, bed, narrow))


def enclosure():
    # A single closed, outward-wound fixture and a short query entirely inside.
    pts = list(product((-500, 500), (-400, 400), (-100, 600)))
    box = tuple(t for face in ((1, 5, 7, 3), (0, 2, 6, 4), (0, 4, 5, 1),
                               (4, 6, 7, 5), (6, 2, 3, 7), (2, 0, 1, 3))
                for t in quad(*(pts[i] for i in face)))
    shell = g.Part("case", box)
    sight = g.sightlines((0, 0, 80), [(200, 0, 80), (700, 0, 80)], [shell])
    bed = g.Support("table", quad((-500, -200, 0), (500, -200, 0), (500, 200, 0), (-500, 200, 0)))
    return dict(boundary=inspect(((0, 0, 0), (200, 0, 0)), bed, [shell]),
                rays=sight.occluders, occupied=solid_intervals(box, at=(0, 0)))


if __name__ == "__main__":
    print(json.dumps(dict(sections=dict(sections()), trestles=trestles(), enclosure=enclosure(),
                          comparisons=list(comparisons())), indent=2))
