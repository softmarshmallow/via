"""Export public ground-contact and rock examples as OBJ, SVG, and JSON."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, replace
from fractions import Fraction
from itertools import pairwise
from math import atan2, cos, pi, sin
from pathlib import Path

from land.contact import BearingZone, ClearanceZone, ContactSample, audit_contact
from land.rock import RockStation, RouteExclusion, plan_rock

BANDS = ("#514441", "#a66748", "#d5ad77")
TRACK_COLOR = "#4f8585"
REFUSED_COLOR = "#a6453d"
PLAN_SCALE = 0.057
SECTION_SCALE = 0.047
SCARP = (
    RockStation("west point", (0, 0), 1300, 950, 1450),
    RockStation("west bench", (2000, 150), 1860, 1120, 1650),
    RockStation("middle bench", (4000, 260), 2450, 1300, 1750),
    RockStation("upper bench", (6000, 150), 2150, 1120, 1600),
    RockStation("east point", (8000, 350), 1520, 850, 1300),
)
OUTCROP = (
    RockStation("low end", (1400, 4000), 460, 390, 440),
    RockStation("ledge", (2200, 4230), 1000, 790, 1080),
    RockStation("knoll", (3200, 4400), 1600, 940, 1070, (1, 3)),
    RockStation("high end", (4300, 4220), 530, 420, 490, (1, 3)),
)
TRACK = RouteExclusion("track", ((280, -820), (1150, -820)), 200)
MOVED = replace(TRACK, points_mm=((6350, -770), (7210, -720)))
BLOCKED = replace(TRACK, points_mm=((4300, -2300), (4300, 2300)))


def height(points):
    return [height_at(x, y) for x, y in points]


def height_at(x, y):
    return x // 16 + y // 22


def feet():
    intervals = []
    for name, start, width in (("west foot", 4800, 730), ("east foot", 7050, 1050)):
        samples = tuple(
            ContactSample((x, y), ((height_at(x, y) - 24, 1190),))
            for x in (start, start + width // 2, start + width)
            for y in (3580, 4050)
        )
        intervals.append(BearingZone(name, samples, max_burial_mm=28))
    opening = ClearanceZone(
        "under the lintel",
        tuple(
            ContactSample((x, 3800), ((1190, 1450),)) for x in range(5650, 7051, 200)
        ),
        min_clearance_mm=500,
    )
    report = audit_contact(height, bearing=intervals, clearance=(opening,))
    return report, ((4800, 5530), (7050, 8100))


def rock_faces(sections, cut_spans):
    for i, (left, right) in enumerate(pairwise(sections)):
        for j, (a, b, c, d) in enumerate(
            zip(left.columns, right.columns, left.columns[1:], right.columns[1:])
        ):
            # Remove only the front of the requested bays. The end bays keep
            # both toes so their clearances can be inspected beside the track.
            if i in cut_spans and j < 2:
                continue
            yield a, b, d
            yield a, d, c


def track_outline(route):
    start, end = route.points_mm
    heading = atan2(end[1] - start[1], end[0] - start[0])
    return tuple(
        (
            round(x + route.radius_mm * cos(angle)),
            round(y + route.radius_mm * sin(angle)),
        )
        for (x, y), offset in ((end, -pi / 2), (start, pi / 2))
        for step in range(17)
        for angle in (heading + offset + step * pi / 16,)
    )


def split_face(face, a, b):
    def signed(point):
        return (b[0] - a[0]) * (point[1] - a[1]) - (b[1] - a[1]) * (point[0] - a[0])

    inside, outside = [], []
    previous = face[-1]
    previous_side = signed(previous)
    for point in face:
        side = signed(point)
        if side * previous_side < 0:
            t = Fraction(previous_side, previous_side - side)
            crossing = tuple(x + t * (y - x) for x, y in zip(previous, point))
            inside.append(crossing)
            outside.append(crossing)
        if side >= 0:
            inside.append(point)
        if side <= 0:
            outside.append(point)
        previous, previous_side = point, side
    return inside, outside


def partition_face(face, outline):
    """Partition one survey triangle by the convex track outline in its plane."""
    remaining, verge = face, []
    for a, b in pairwise((*outline, outline[0])):
        remaining, outside = split_face(remaining, a, b)
        if len(outside) >= 3:
            verge.append(outside)
        if len(remaining) < 3:
            return verge, ()
    return verge, (remaining,)


class Obj:
    def __init__(self):
        self.records = [
            "# Via synthetic ground authoring example, metres and Y up.",
            "mtllib ground.mtl",
        ]
        self.vertices = {}

    def point(self, vertex):
        if vertex not in self.vertices:
            self.vertices[vertex] = len(self.vertices) + 1
            x, y, z = vertex
            position = " ".join(f"{float(value / 1000):.6f}" for value in (x, z, -y))
            self.records.append(f"v {position}")
        return self.vertices[vertex]

    def face(self, a, b, c):
        u, v = tuple(q - p for p, q in zip(a, b)), tuple(q - p for p, q in zip(a, c))
        if all(
            x * y == p * q
            for x, y, p, q in (
                (u[0], v[1], u[1], v[0]),
                (u[1], v[2], u[2], v[1]),
                (u[0], v[2], u[2], v[0]),
            )
        ):
            return
        indices = [self.point(vertex) for vertex in (a, b, c)]
        self.records.append("f " + " ".join(map(str, indices)))

    def quad(self, a, b, c, d):
        self.face(a, b, c)
        self.face(a, c, d)

    def polygon(self, polygon):
        for b, c in pairwise(polygon[1:]):
            self.face(polygon[0], b, c)

    def ground(self, outline, refused):
        verge, track = [], []
        xs, ys = zip(*outline)
        west, east, south, north = min(xs), max(xs), min(ys), max(ys)
        for x in range(-1000, 9500, 500):
            for y in range(-2500, 6000, 500):
                ring = ((x, y), (x + 500, y), (x + 500, y + 500), (x, y + 500))
                a, b, c, d = ((*point, height_at(*point)) for point in ring)
                for face in ((a, b, c), (a, c, d)):
                    if x + 500 < west or x > east or y + 500 < south or y > north:
                        verge.append(face)
                        continue
                    outside, inside = partition_face(face, outline)
                    verge.extend(outside)
                    track.extend(inside)
        for name, material, faces in (
            ("survey", "sand", verge),
            ("track", "refused_track" if refused else "track", track),
        ):
            self.records.extend((f"o {name}", f"usemtl {material}"))
            for polygon in faces:
                self.polygon(polygon)

    def rock(self, name, plan, cut_spans):
        if not plan.passed:
            return
        skin = {}

        def vertex(column, level):
            return (*column.xy_mm, column.layer_bounds_mm[level])

        self.records.append(f"o {name}")
        for a, b, c in rock_faces(plan.sections, cut_spans):
            for start, stop in ((a, b), (b, c), (c, a)):
                if (stop, start) in skin:
                    del skin[stop, start]
                else:
                    skin[start, stop] = None
            upper_layer = max(
                layer
                for layer in range(len(BANDS))
                if any(
                    col.layer_bounds_mm[layer] < col.layer_bounds_mm[layer + 1]
                    for col in (a, b, c)
                )
            )
            self.records.append(f"usemtl band_{upper_layer}")
            self.face(*(vertex(col, -1) for col in (a, b, c)))
            self.records.append("usemtl band_0")
            self.face(*(vertex(col, 0) for col in (a, c, b)))
        for layer in range(len(BANDS)):
            self.records.append(f"usemtl band_{layer}")
            for a, b in skin:
                self.quad(
                    vertex(a, layer),
                    vertex(b, layer),
                    vertex(b, layer + 1),
                    vertex(a, layer + 1),
                )

    def footing(self, name, left, right, low, high, underside, top):
        ring = ((left, low), (right, low), (right, high), (left, high))
        bottom = tuple((x, y, underside(x, y)) for x, y in ring)
        upper = tuple((x, y, top) for x, y in ring)
        self.records.extend((f"o {name}", "usemtl footing"))
        self.quad(*upper)
        self.quad(*reversed(bottom))
        for i in range(4):
            j = (i + 1) % 4
            self.quad(bottom[i], bottom[j], upper[j], upper[i])


def _polygon(points, fill, stroke="#463e37", opacity=1):
    positions = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return (
        f'<polygon points="{positions}" fill="{fill}" stroke="{stroke}" '
        f'opacity="{opacity}"/>'
    )


def _line(points, color, width=2):
    positions = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return (
        f'<polyline points="{positions}" fill="none" stroke="{color}" '
        f'stroke-width="{width:.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _section_svg(parts, label, section, left, top):
    parts.append(f'<text x="{left}" y="{top - 14}" font-size="18">{label}</text>')
    if section is None:
        parts.append(
            f'<text x="{left}" y="{top + 38}">Reserved crest intersects the track.</text>'
        )
        return
    columns = section.columns
    crest_y = columns[2].xy_mm[1]

    def xy(column, z):
        return (
            left + 155 + SECTION_SCALE * (column.xy_mm[1] - crest_y),
            top + 170 - SECTION_SCALE * z,
        )

    for layer, color in enumerate(BANDS):
        upper = [xy(column, column.layer_bounds_mm[layer + 1]) for column in columns]
        bottom = [
            xy(column, column.layer_bounds_mm[layer]) for column in reversed(columns)
        ]
        parts.append(_polygon((*upper, *bottom), color))
    parts.append(_line([xy(column, column.ground_mm) for column in columns], "#537055"))


def svg(path, title, route, outline, scarp, outcrop, contact, spans):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="920" height="990" viewBox="0 0 920 990">',
        '<rect width="920" height="990" fill="#f8f2e7"/>',
        '<g font-family="system-ui,sans-serif" fill="#292622">',
        f'<text x="48" y="54" font-size="30">{title}</text>',
        '<text x="48" y="92" font-size="18">Footprints and protected track</text>',
        '<rect x="48" y="105" width="824" height="475" rx="8" fill="#e9dfcb"/>',
    ]

    def plan_xy(point):
        x, y = point
        return 122 + x * PLAN_SCALE, 426 - y * PLAN_SCALE

    for plan, color in ((scarp, "#ad8965"), (outcrop, "#b99870")):
        if plan.passed:
            parts.append(
                _polygon([plan_xy(point) for point in plan.footprint_mm], color)
            )
            crest = [plan_xy(section.columns[2].xy_mm) for section in plan.sections]
            parts.append(_line(crest, "#584735"))
            for x, y in crest:
                parts.append(
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#584735"/>'
                )
    for x0, x1 in spans:
        parts.append(
            _polygon(
                [
                    plan_xy(point)
                    for point in ((x0, 3580), (x1, 3580), (x1, 4050), (x0, 4050))
                ],
                "#777c79",
            )
        )
    route_color = TRACK_COLOR if scarp.passed else REFUSED_COLOR
    parts.append(
        _polygon([plan_xy(point) for point in outline], route_color, stroke="none")
    )
    parts.append(_line([plan_xy(point) for point in route.points_mm], "#f8f2e7", 1.3))
    if not scarp.passed:
        parts.append(
            _line([plan_xy(station.crest_mm) for station in SCARP], REFUSED_COLOR)
        )
        problem = next(
            item for item in scarp.diagnostics if item.code == "route_conflict"
        )
        x, y = plan_xy(problem.xy_mm)
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="none" stroke="{REFUSED_COLOR}" stroke-width="2"/>'
        )
        parts.append('<text x="646" y="164" font-size="16">Scarp refused</text>')
    elif route == MOVED:
        parts.append(_line([plan_xy(point) for point in TRACK.points_mm], "#f8f2e7", 2))
        parts.append(
            '<text x="646" y="164" font-size="16">White: previous track</text>'
        )
    else:
        old_crest = SCARP[2].crest_mm
        current_crest = scarp.sections[2].columns[2].xy_mm
        if current_crest != old_crest:
            x, y = plan_xy(old_crest)
            parts.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="none" '
                'stroke="#f8f2e7" stroke-width="2"/>'
            )
            parts.append(
                '<text x="646" y="147" font-size="16">Ring: previous crest station</text>'
            )
            parts.append(
                '<text x="646" y="169" font-size="16">Dip changes from +21% to −24%</text>'
            )
    parts.append(
        f'<rect x="647" y="195" width="30" height="11" rx="5" fill="{route_color}"/>'
    )
    parts.append(
        f'<text x="689" y="206" font-size="16">{2 * route.radius_mm} mm track</text>'
    )
    parts.append(_line(((647, 529), (647 + 1000 * PLAN_SCALE, 529)), "#292622"))
    parts.append('<text x="647" y="554" font-size="16">1 m</text>')
    _section_svg(
        parts,
        "Scarp section",
        scarp.sections[len(scarp.sections) // 2] if scarp.passed else None,
        48,
        630,
    )
    _section_svg(parts, "Outcrop section", outcrop.sections[2], 508, 630)
    parts.append(_line(((753, 780), (753 + 1000 * SECTION_SCALE, 780)), "#292622"))
    parts.append('<text x="753" y="805" font-size="16">1 m</text>')
    west, east = contact.bearing
    clearance = contact.clearance[0].worst.gap_mm
    parts.append('<text x="48" y="859" font-size="18">Bearing under the lintel</text>')
    parts.append(
        f'<text x="48" y="898" font-size="16">West {west.coverage:.0%} · East '
        f"{east.coverage:.0%} · Minimum measured clearance {clearance} mm</text>"
    )

    def bearing_xy(x, z):
        return 610 + (x - 4600) * SECTION_SCALE, 950 - z * SECTION_SCALE

    for x0, x1 in spans:
        footprint = (
            (x0, 1190),
            (x1, 1190),
            (x1, height_at(x1, 3800)),
            (x0, height_at(x0, 3800)),
        )
        parts.append(_polygon([bearing_xy(x, z) for x, z in footprint], "#777c79"))
    parts.append(
        _polygon(
            [
                bearing_xy(x, z)
                for x, z in ((4800, 1190), (8100, 1190), (8100, 1450), (4800, 1450))
            ],
            "#777c79",
        )
    )
    parts.append(
        _line([bearing_xy(x, height_at(x, 3800)) for x in (4600, 8300)], "#537055")
    )
    parts.append("</g></svg>")
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def _material_text():
    sets = (
        ("sand", "#b5a88d"),
        ("footing", "#777c79"),
        ("track", TRACK_COLOR),
        ("refused_track", REFUSED_COLOR),
        *((f"band_{index}", color) for index, color in enumerate(BANDS)),
    )
    return "".join(
        f"newmtl {name}\nKd "
        + " ".join(
            f"{int(color[index : index + 2], 16) / 255:.3f}" for index in (1, 3, 5)
        )
        + "\n\n"
        for name, color in sets
    )


def export(out, name, title, route, outcrop, scarp, contact, spans):
    directory = out / name
    directory.mkdir(parents=True, exist_ok=True)
    obj = Obj()
    outline = track_outline(route)
    obj.ground(outline, refused=not scarp.passed)
    obj.rock("scarp", scarp, cut_spans=(1, 2))
    obj.rock("outcrop", outcrop, cut_spans=(1,))
    obj.footing("lintel", 4800, 8100, 3550, 4080, lambda x, y: 1190, 1450)
    for index, (left, right) in enumerate(spans):
        obj.footing(
            f"foot_{index}",
            left,
            right,
            3580,
            4050,
            lambda x, y: height_at(x, y) - 24,
            1190,
        )
    (directory / "ground.obj").write_text(
        "\n".join(obj.records) + "\n", encoding="utf-8"
    )
    (directory / "ground.mtl").write_text(_material_text(), encoding="utf-8")
    svg(directory / "ground.svg", title, route, outline, scarp, outcrop, contact, spans)
    data = {
        "outcrop": dict(passed=outcrop.passed, **asdict(outcrop)),
        "scarp": dict(passed=scarp.passed, **asdict(scarp)),
        "footings": dict(passed=contact.passed, **asdict(contact)),
        "route": asdict(route),
    }
    (directory / "ground.json").write_text(
        json.dumps(data, indent=2) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    contact, spans = feet()
    outcrop = plan_rock(OUTCROP, height, seed=51, dip_permille=360)
    base = plan_rock(SCARP, height, seed=61, dip_permille=210, routes=(TRACK,))
    moved = plan_rock(SCARP, height, seed=61, dip_permille=210, routes=(MOVED,))
    new_stations = (
        *SCARP[:2],
        replace(SCARP[2], crest_mm=(4200, 380), rise_mm=2730),
        *SCARP[3:],
    )
    edited = plan_rock(
        new_stations, height, seed=61, dip_permille=-240, routes=(TRACK,)
    )
    refused = plan_rock(SCARP, height, seed=61, dip_permille=210, routes=(BLOCKED,))
    for plan in (outcrop, base, moved, edited):
        if not plan.passed:
            raise RuntimeError(f"An accepted example broke: {plan.diagnostics}")
    if (
        not contact.passed
        or refused.passed
        or refused.sections
        or base.sections[2] != moved.sections[2]
        or base.sections[0] == moved.sections[0]
        or base.sections[-1] == moved.sections[-1]
    ):
        raise RuntimeError(
            "The route edit, refusal, or independent bearing example broke."
        )
    for name, title, route, plan in (
        ("base", "Layered rock and ground contact", TRACK, base),
        ("moved-path", "The track moves east", MOVED, moved),
        ("crest-dip", "The crest and dip change", TRACK, edited),
        ("impossible", "A track cuts the crest", BLOCKED, refused),
    ):
        export(args.out, name, title, route, outcrop, plan, contact, spans)


if __name__ == "__main__":
    main()
