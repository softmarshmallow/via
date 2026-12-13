"""Dressed ashlar and carved tracery for a ruined garden cloister."""

from bisect import bisect_right
from dataclasses import dataclass
from functools import partial
from itertools import pairwise
from math import cos, hypot, pi, sin, sqrt
from random import Random

import ornament
from crest import BED_POLICY, BearingReport, WallBearing, chip_corner, stock_trials
from masonry.curve import (
    Arch,
    ArcPath,
    CuttableStock,
    InsertSeat,
    PolylinePath,
    SupportPolicy,
    SupportRegion,
    SupportResult,
    check_contact,
    check_insert,
    cut_outlines,
    fit_opening_course,
    plan_courses,
    solid_intervals,
    triangulate_face,
)

DEFAULT_SEED = 917801
DEFAULT_RISE_MM = 1360
DEFAULT_WIDTH_MM = 2080
DEFAULT_PITCH_MM = 340
WINDOW_X_MM = 2550
WINDOW_SPRING_MM = 2960
SILL_Z_MM = 1025
MAIN_ORIGIN_X_MM = -4340
MAIN_Y_MM = 2000
INSERT_X_MM = MAIN_ORIGIN_X_MM + WINDOW_X_MM
INSERT_HEIGHT_MM = 680
INSERT_HALF_WIDTH_MM = 410
INSERT_HALF_DEPTH_MM = 180
INSERT_FOOTPRINT_HALF_MM = (75, 55)
INSERT_SEAMS = (("foot", 0, 90, 75, "-z"), ("crown", INSERT_HEIGHT_MM, 45, 65, "+z"))

LIMESTONE = (
    (0.45, 0.380, 0.286),
    (0.52, 0.441, 0.339),
    (0.39, 0.348, 0.279),
    (0.47, 0.423, 0.350),
    (0.44, 0.420, 0.342),
    (0.36, 0.356, 0.288),
    (0.52, 0.429, 0.287),
    (0.425, 0.398, 0.326),
    (0.46, 0.438, 0.373),
)
CARVED = (0.61, 0.532, 0.405)
MORTAR = (0.259, 0.230, 0.174)


@dataclass(frozen=True)
class InsertReport:
    seats: dict[str, SupportResult]
    lancet_clearance_mm: float
    arch_clearance_mm: float


@dataclass(frozen=True)
class GardenBearingReport(BearingReport):
    insert: InsertReport


def shade(rgb, scale):
    return tuple(value * scale for value in rgb)


def mix(a, b, t):
    return a + (b - a) * t


def area(poly):
    return sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(poly, poly[1:] + poly[:1])) * 0.5


def clean(poly):
    points = []
    for point in poly:
        if not points or hypot(point[0] - points[-1][0], point[1] - points[-1][1]) > 0.000015:
            points.append(point)
    if len(points) > 2 and hypot(points[0][0] - points[-1][0], points[0][1] - points[-1][1]) < 0.000015:
        points.pop()
    return points


def metres(polygon_mm):
    return [(x / 1000, z / 1000) for x, z in polygon_mm]


def millimetres(polygon):
    return tuple((x * 1000, z * 1000) for x, z in polygon)


def on_lattice(polygon):
    return metres((round(x, 3), round(z, 3)) for x, z in millimetres(polygon))


def cut_stock(polygon, openings_mm):
    return [metres(outline) for outline in cut_outlines(millimetres(polygon), openings_mm)]


def point_edge_distance(p, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz)
    t = min(1, max(0, t))
    return hypot(p[0] - mix(a[0], b[0], t), p[1] - mix(a[1], b[1], t))


def inset_outline(poly, bevel):
    """Inset each true corner without crossing narrow parts of the stone."""
    edges = list(pairwise(poly + poly[:1]))
    limits = [hypot(b[0] - a[0], b[1] - a[1]) for a, b in edges]
    normals = [((a[1] - b[1]) / size, (b[0] - a[0]) / size) for (a, b), size in zip(edges, limits)]
    for i, (a, b) in enumerate(edges):
        for j, (c, d) in enumerate(edges[i + 2 :], i + 2):
            if i == 0 and j == len(edges) - 1:
                continue
            gap = min(
                point_edge_distance(a, c, d), point_edge_distance(b, c, d),
                point_edge_distance(c, a, b), point_edge_distance(d, a, b),
            )
            limits[i] = min(limits[i], gap)
            limits[j] = min(limits[j], gap)
    inset = []
    for i, (x, z) in enumerate(poly):
        ax, az = normals[i - 1]
        bx, bz = normals[i]
        size = hypot(ax + bx, az + bz)
        # Keep each swept edge within a quarter of its clearance to any other edge.
        step = min(2 * bevel / size, limits[i - 1] * 0.24, limits[i] * 0.24) / size
        inset.append((x + (ax + bx) * step, z + (az + bz) * step))
    return on_lattice(inset)


def end_span(name, triangles, probe, end):
    spans = solid_intervals(triangles, at=probe)
    if not spans:
        raise ValueError(f"{name}: no stone at probe {probe} mm; check the member profile")
    return spans[end]


def across_wall(triangles):
    """Rotate the measurement axis from vertical to horizontal without reversing winding."""
    return tuple(tuple((z, -y, x) for x, y, z in triangle) for triangle in triangles)


class Stonework:
    def __init__(self, mesh, ground, seed):
        self.mesh = mesh
        self.ground = ground
        self.rng = Random(seed)
        self.seed = seed

    def color(self, z=1, carved=False):
        base = CARVED if carved else self.rng.choice(LIMESTONE)
        damp = mix(0.70, 1.0, min(1.0, max(0.0, (z + 0.15) / 0.95)))
        tone = self.rng.uniform(0.89, 1.10)
        if not carved and z < 0.71 and self.rng.random() < 0.46 - max(0, z) * 0.48:
            moss = (0.284, 0.321, 0.204)
            stain = self.rng.uniform(0.29, 0.74)
            return tuple(mix(c * damp * tone, m, stain) for c, m in zip(base, moss))
        return shade(base, damp * tone)

    def face(self, rgb, a, b, c, d=None):
        """Triangulate warped facets so each triangle has its own normal."""
        for p, q, r in ((a, b, c), (a, c, d)) if d is not None else ((a, b, c),):
            u, v, w = (q[i] - p[i] for i in range(3))
            x, y, z = (r[i] - p[i] for i in range(3))
            if (v * z - w * y) ** 2 + (w * x - u * z) ** 2 + (u * y - v * x) ** 2 > 1e-19:
                self.mesh.face(rgb, (p, q, r))

    def core(self, poly, plane, depth, rgb):
        poly = on_lattice(poly)
        front = [plane(x, z, -depth * 0.5) for x, z in poly]
        back = [plane(x, z, depth * 0.5) for x, z in poly]
        self.caps(poly, plane, depth, rgb)
        for i in range(len(front)):
            j = (i + 1) % len(front)
            self.face(rgb, front[i], back[i], back[j], front[j])

    def caps(self, poly, plane, depth, rgb):
        for triangle in triangulate_face(millimetres(poly)):
            points = metres(triangle)
            self.face(rgb, *(plane(x, z, -depth * 0.5) for x, z in points))
            self.face(rgb, *(plane(x, z, depth * 0.5) for x, z in reversed(points)))

    def mortar_bed(self, plane, depth, rgb, openings, a, b, base, top):
        stock = [(a, base - 0.007), (b, base - 0.007), (b, top + 0.010), (a, top + 0.010)]
        for outline in cut_stock(stock, openings):
            self.core(outline, plane, depth * 0.72, rgb)

    def block(self, poly, plane, depth, rgb, bevel=0.017, rough=0.75, *, fitted=False):
        """Dress the boundary of a stone and close both working faces."""
        poly = clean(poly)
        if len(poly) < 3 or abs(area(poly)) < 0.00006:
            return
        if area(poly) < 0:
            poly.reverse()
        cx = sum(x for x, _ in poly) / len(poly)
        cz = sum(z for _, z in poly) / len(poly)
        w = (max(x for x, _ in poly) - min(x for x, _ in poly)) * 0.5
        h = (max(z for _, z in poly) - min(z for _, z in poly)) * 0.5
        bevel = min(bevel, w * 0.25, h * 0.25, depth * 0.22)
        clipped = poly
        if rough > 0.55 and not fitted:
            clipped = []
            for idx, p in enumerate(poly):
                cut = bevel * self.rng.uniform(0.73, 1.58)
                for q in (poly[idx - 1], poly[(idx + 1) % len(poly)]):
                    t = min(0.28, cut / max(0.000001, hypot(p[0] - q[0], p[1] - q[1])))
                    clipped.append((mix(p[0], q[0], t), mix(p[1], q[1], t)))
        face_outline = inset_outline(clipped, bevel) if fitted else None
        profiles = []
        for offset, rim in (
            (-depth * 0.5, 1.0),
            (-depth * 0.5 + bevel, 0.0),
            (depth * 0.5 - bevel, 0.0),
            (depth * 0.5, 1.0),
        ):
            ring = []
            if fitted and rim:
                profiles.append([plane(x, z, offset) for x, z in face_outline])
                continue
            for x, z in clipped:
                f = self.rng.uniform(0.88, 1.16) if rim else 1.0
                inset = bevel * f * rim
                jitter = self.rng.uniform(-bevel * 0.32, bevel * 0.32) * rough
                ring.append(
                    plane(
                        x + (cx - x) * inset / max(w, inset),
                        z + (cz - z) * inset / max(h, inset),
                        offset + jitter * (1 - rim),
                    )
                )
            profiles.append(ring)
        for k, (front, back) in enumerate(pairwise(profiles)):
            for i in range(len(front)):
                j = (i + 1) % len(front)
                color = shade(rgb, self.rng.uniform(0.94, 1.06) * (0.96 if k == 1 else 1.07))
                self.face(color, front[i], back[i], back[j], front[j])
        if fitted:
            self.caps(face_outline, plane, depth, rgb)
            return
        for ring, direction in ((profiles[0], -1), (profiles[-1][::-1], 1)):
            center = plane(cx, cz, direction * (depth * 0.5 + bevel * 0.012 * rough))
            for a, b in zip(ring, ring[1:] + ring[:1]):
                spall = self.rng.uniform(-0.00225, 0.00225) * rough
                self.face(shade(rgb, 1.0 + spall), center, a, b)

    def rect(self, plane, x0, z0, x1, z1, depth, rgb, bevel=0.015, rough=0.6):
        self.block([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], plane, depth, rgb, bevel, rough)

    def ashlar_wall(self, name, plane, length, crest, bottom, depth, openings=(), pitch=0.34, course=0.184):
        """Dress intact wall stock and stage the exposed courses until the arch is in place."""
        run = PolylinePath(((0, 0), (round(length * 1000, 3), 0)))
        count = int((max(z for _, z in crest) - bottom) / course) + 1
        stock = CuttableStock(pitch * 1000, pitch * 330)
        plan = plan_courses(
            run,
            section_offsets_mm=(-75, 75),
            stock=stock,
            course_count=count,
            max_section_step_mm=260,
        )
        stops = tuple(s for s, _ in crest)
        opening_bounds = []
        for opening in openings:
            xs, zs = zip(*metres(opening))
            opening_bounds.append((min(xs), min(zs), max(xs), max(zs)))
        bearing = WallBearing(plane, self.mesh, openings)
        pending = []

        def top_at(s):
            k = min(len(crest) - 2, max(0, bisect_right(stops, s) - 1))
            a, b = crest[k : k + 2]
            return mix(a[1], b[1], (s - a[0]) / (b[0] - a[0]))

        lower_joints = ()
        lower_exposed = ()
        for i, pieces in enumerate(plan.courses):
            z0 = bottom + i * course
            bed, crown = z0 + 0.0035, z0 + course - 0.009
            intervals = fit_opening_course(
                tuple((piece.from_mm, piece.to_mm) for piece in pieces),
                bed * 1000,
                crown * 1000,
                openings,
                stock=stock,
                lower_joints_mm=lower_joints,
                joint_mm=14,
            )
            lower_joints = tuple(end for (_, end), (start, _) in pairwise(intervals) if end == start)
            exposed = []
            for start_mm, end_mm in intervals:
                a = start_mm * 0.001 + 0.007
                b = end_mm * 0.001 - 0.007
                slot = a, b
                left, right = top_at(a), top_at(b)
                mean_top = (left + right) * 0.5
                if z0 + 0.064 > mean_top:
                    exposed.append(slot)
                    continue
                base = z0 + self.rng.uniform(0.001, 0.006)
                top = z0 + course - self.rng.uniform(0.007, 0.011)
                if any(
                    lo < b and a < hi and floor < z0 + course and z0 < peak
                    for lo, floor, hi, peak in opening_bounds
                ):
                    # Seat the dressed field stock on the same bed used to size the arch cuts.
                    base, top = bed, crown
                bare = top + 0.12 > mean_top
                # Retain the mortared wall fabric below the crest, including its arch cuts.
                # Stock exposed across the roof line or touching a cut corner is fitted below.
                skyline = min(left, right, *(z for s, z in crest if a < s < b))
                # A course above exposed or missing stock needs its own bearing check,
                # even where the surviving wall above it reaches the full stock height.
                surface = bare or skyline < top
                derived = surface or any(a < hi and lo < b for lo, hi in lower_exposed)
                if derived:
                    exposed.append(slot)
                poly = [(a, base), (b, base), (b, top), (a, top)]
                if bare:
                    # Keep useful level ledges near the next course. Break one corner instead
                    # of cutting a complete run of stock to the angle of the ruin silhouette.
                    a += self.rng.uniform(0, 0.034)
                    b -= self.rng.uniform(0, 0.031)
                    cap = min(top, mean_top + self.rng.uniform(0.030, 0.062))
                    poly = [(a, base), (b, base), (b, cap), (a, cap)]
                    if cap < top - 0.012 or (abs(left - right) > 0.055 and self.rng.random() < 0.37):
                        dip = min((cap - base) * 0.36, self.rng.uniform(0.026, 0.051))
                        shoulder = self.rng.uniform(0.16, 0.33)
                        if left <= right:
                            poly[-1:] = [(mix(a, b, shoulder), cap), (a, cap - dip)]
                        else:
                            poly[2:3] = [(b, cap - dip), (mix(b, a, shoulder), cap)]
                solids = cut_stock(poly, openings)
                intact = len(solids) == 1 and set(solids[0]) == set(on_lattice(poly))
                setback = self.rng.uniform(-0.027, 0.027) if bare else self.rng.uniform(-0.017, 0.015)
                twist = self.rng.uniform(-0.18, 0.18) if bare else self.rng.uniform(-0.048, 0.048)

                def shifted(x, z, d, offset=setback, skew=twist, mid=(a + b) * 0.5):
                    return plane(x, z, d + offset + skew * (x - mid))

                color = self.color(z0)
                if not solids:
                    continue
                thickness = depth * self.rng.uniform(0.92, 1.06)
                bevel = self.rng.uniform(0.010, 0.024)
                for j, solid in enumerate(solids):
                    label = f"{name}/course-{i:02d}/stock-{round(start_mm * 1000):07d}/{j}"
                    if derived:
                        mortar = None if surface else (plane, depth, openings)
                        dress = partial(
                            self.prepare_crest, label, shifted, thickness, color, bevel, not intact, mortar
                        )
                        wear = Random(f"{self.seed}/{label}/shoulder")
                        chip = None
                        if bare and abs(left - right) > 0.09 and wear.random() < 0.72:
                            chip = (1 if left > right else -1, wear.uniform(0.032, 0.057))
                        pending.append((label, solid, intact, slot, dress, chip, pitch))
                        continue
                    start = self.capture()
                    self.block(solid, shifted, thickness, color, bevel, fitted=not intact)
                    bearing.root(label, start, self.capture())
                if not derived and sum(area(solid) for solid in solids) > 0.0018:
                    # Extend the recessed mortar over the bed and head joints before cutting
                    # it against the opening, so the bed cannot project into the reveal.
                    start = self.capture()
                    mortar = shade(MORTAR, self.rng.uniform(0.9, 1.14))
                    self.mortar_bed(plane, depth, mortar, openings, a - 0.006, b + 0.006, base, top)
                    label = f"{name}/course-{i:02d}/mortar-{round(start_mm * 1000):07d}"
                    bearing.root(label, start, self.capture())
            lower_exposed = tuple(exposed)
        return bearing, pending

    def prepare_crest(self, name, plane, depth, color, bevel, fitted, mortar, poly):
        """Dress each trial with the member's stream, independent of its neighbours' fits."""
        original_mesh, original_rng = self.mesh, self.rng
        self.mesh, self.rng = type(original_mesh)(), Random(f"{self.seed}/{name}")
        try:
            self.block(poly, plane, depth, color, bevel, fitted=fitted)
            if mortar is not None:
                main_plane, main_depth, openings = mortar
                xs, zs = zip(*poly)
                mortar_color = shade(MORTAR, self.rng.uniform(0.9, 1.14))
                self.mortar_bed(
                    main_plane, main_depth, mortar_color, openings, min(xs) - 0.006, max(xs) + 0.006, min(zs), max(zs)
                )
            return self.mesh
        finally:
            self.mesh, self.rng = original_mesh, original_rng

    def lay_crest(self, bearing, pending, arches):
        for name, start, stop in arches:
            bearing.root(name, start, stop)
        for name, poly, can_refit, slot, dress, chip, pitch in pending:
            failure = None
            original_height = max(z for _, z in poly) - min(z for _, z in poly)
            min_refit = max(pitch * 0.53, original_height)
            for adjusted, trial in stock_trials(poly, can_refit, slot, min_refit):
                trial = clean(trial)
                if len(trial) < 3:
                    continue
                width = max(s for s, _ in trial) - min(s for s, _ in trial)
                height = max(z for _, z in trial) - min(z for _, z in trial)
                # Narrow slivers of field stock read as standing teeth. Preserve the
                # smaller proportions of fitted cuts where they seat against an arch.
                minimum_width = max(pitch * 0.53, height) if can_refit else max(0.098, height * 0.78)
                if width < minimum_width or area(trial) < width * 0.056:
                    continue
                if chip is not None and adjusted != "kept":
                    trial = clean(chip_corner(trial, *chip))
                if adjusted not in {"kept", "trimmed"} and any(
                    sum(area(piece) for piece in cut_stock(trial, (opening,))) < area(trial) - 0.000001
                    for opening in bearing.openings
                ):
                    continue
                mesh = dress(trial)
                block, bed = bearing.trial(name, mesh, trial, adjusted)
                if bed is None:
                    continue
                conflict = bearing.blocked_by(block) if bed.passed else bed.message
                if conflict is None:
                    bearing.accept(block, mesh)
                    break
                if failure is None:
                    failure = conflict
            else:
                bearing.omitted.append(
                    {
                        "name": name,
                        "station_range_mm": (min(s for s, _ in poly) * 1000, max(s for s, _ in poly) * 1000),
                        "elevation_range_mm": (min(z for _, z in poly) * 1000, max(z for _, z in poly) * 1000),
                        "reason": failure or "fragment too small for dressed crest stock",
                    }
                )
        return bearing.verify()

    def arch(self, plane, arch, bands, pieces, bottom_mm=None, jamb_pitch=0.225, *, backing=False, root=None):
        """Lay pointed voussoirs and their stepped mouldings in separate courses."""
        joints = [0.0] + [(i + self.rng.uniform(-0.13, 0.13)) / pieces for i in range(1, pieces)] + [1.0]
        spring = arch.spring_mm / 1000
        bottom = None if bottom_mm is None else bottom_mm / 1000
        parts = []

        def fixed(kind, start):
            if root is not None:
                parts.append((f"{root}/{kind}-{len(parts):03d}", start, self.capture()))

        for band, (inner, outer, offset, thick, light) in enumerate(bands):

            def layer(x, z, d):
                return plane(x, z, d + offset)

            for side in (-1, 1):
                for poly in arch.band(side, joints, inner * 1000, outer * 1000, gap=0.004):
                    color = shade(self.color(spring, light > 0.94), light)
                    start = self.capture()
                    self.block(metres(poly), layer, thick, color, 0.006 if thick < 0.12 else 0.012, 0.42)
                    if band == 0:
                        fixed("voussoir", start)
                if bottom is None or spring <= bottom:
                    continue
                count = max(1, round((spring - bottom) / jamb_pitch))
                for i in range(count):
                    a = mix(bottom, spring, i / count) + 0.004
                    b = mix(bottom, spring, (i + 1) / count) - 0.005
                    x0, x1 = sorted(
                        (
                            arch.point(side, 0, inner * 1000)[0] / 1000,
                            arch.point(side, 0, outer * 1000)[0] / 1000,
                        )
                    )
                    color = shade(self.color(a, light > 0.94), light)
                    start = self.capture()
                    self.rect(layer, x0, a, x1, b, thick, color, 0.006 if thick < 0.14 else 0.012, 0.47)
                    if band == 0:
                        fixed("jamb", start)
        if backing:
            # Recess a continuous bed behind the bevels and open face joints.
            inner, outer, _, depth, _ = bands[0]
            for side in (-1, 1):
                for poly in arch.band(side, joints, inner * 1000, outer * 1000):
                    start = self.capture()
                    self.core(metres(poly), plane, depth * 0.48, MORTAR)
                    fixed("mortar", start)
                if bottom is not None and spring > bottom:
                    x0, x1 = sorted(arch.point(side, 0, grow * 1000)[0] / 1000 for grow in (inner, outer))
                    start = self.capture()
                    self.core(
                        [(x0, bottom), (x1, bottom), (x1, spring), (x0, spring)],
                        plane,
                        depth * 0.48,
                        MORTAR,
                    )
                    fixed("mortar", start)
        return parts

    def rail(self, plane, x0, x1, z, glyph, stock):
        """Cut a stringcourse or sill with a layered carved limestone profile."""
        count = max(1, round((x1 - x0) / stock))
        stations = (
            [x0]
            + [mix(x0, x1, i / count) + self.rng.uniform(-0.034, 0.034) for i in range(1, count)]
            + [x1]
        )
        for base, top, depth, light in glyph:
            for a, b in pairwise(stations):
                self.rect(
                    plane,
                    a + 0.004,
                    z + base,
                    b - 0.005,
                    z + top,
                    depth,
                    shade(self.color(z, light > 0.9), light),
                    0.008,
                    0.37,
                )

    def capture(self):
        return len(self.mesh.indices)

    def emitted(self, start):
        return tuple(self.mesh.triangles_mm(start))

    def insert_transition(self, plane, name, outline, depth_mm):
        """Dress one host transition while leaving its contact face flat."""
        start = self.capture()
        color = shade(CARVED, 0.94 if name == "crown" else 0.91)
        dressing = Stonework(self.mesh, self.ground, f"{self.seed}/insert-seat/{name}")
        dressing.block(metres(outline), plane, depth_mm / 1000, color, 0.006, 0.25, fitted=True)
        return self.emitted(start)

    def buttress(self, x, y, height, width, lean=0.02):
        def plane(s, z, d):
            return (x + s + lean * z, y + d, z)

        for i in range(round(height / 0.23)):
            z0 = -0.13 + i * 0.23
            scale = 1 - 0.28 * (i * 0.23 / height)
            depth = (0.60 if i % 5 else 0.71) * scale
            half = width * scale * 0.5
            center = -0.17 - depth * 0.5

            def shifted(s, z, d):
                return plane(s, z, d + center)

            z1 = min(height, z0 + 0.218)
            self.rect(shifted, -half, z0, half, z1, depth, self.color(z0), 0.021)

        def layer(s, z, d):
            return plane(s, z, d - 0.43)

        self.rail(
            layer,
            -width * 0.57,
            width * 0.57,
            0.22,
            ((-0.079, -0.013, 0.77, 0.85), (-0.013, 0.072, 0.72, 1)),
            width,
        )
        self.rail(
            layer,
            -width * 0.43,
            width * 0.43,
            height - 0.15,
            ((-0.016, 0.045, 0.56, 0.93), (0.045, 0.109, 0.51, 1.01)),
            width,
        )

    def foreground(self):
        # This measured arc curves around the inside of the garden.
        path = ArcPath((65, 1560), 5100, 209.5, 60.7)
        width = 248
        plan = plan_courses(
            path,
            section_offsets_mm=(-width, width),
            stock=CuttableStock(367, 133),
            course_count=8,
            max_section_step_mm=124,
        )
        crest = (
            (0, 1.38),
            (0.08, 1.24),
            (0.18, 1.12),
            (0.30, 0.80),
            (0.42, 0.57),
            (0.52, 0.37),
            (0.62, 0.29),
            (0.70, 0.46),
            (0.82, 0.66),
            (0.91, 0.90),
            (1, 0.79),
        )
        stops = tuple(t for t, _ in crest)

        def skyline(station):
            t = station / plan.length_mm
            k = min(len(crest) - 2, bisect_right(stops, t) - 1)
            a, b = crest[k : k + 2]
            return mix(a[1], b[1], (t - a[0]) / (b[0] - a[0]))

        for i, pieces in enumerate(plan.courses):
            for piece in pieces:
                a, b = piece.from_mm + 5, piece.to_mm - 5
                sections = piece.sections
                stations = [section.station_mm for section in sections]

                def plane(s, z, d):
                    idx = min(len(stations) - 2, bisect_right(stations, s) - 1)
                    t = (s - stations[idx]) / (stations[idx + 1] - stations[idx])
                    first, second = sections[idx].points_mm, sections[idx + 1].points_mm
                    rails = [
                        tuple(mix(a, b, t) * 0.001 for a, b in zip(start, end))
                        for start, end in zip(first, second)
                    ]
                    xy = tuple(mix(j, k, 0.5 + d / (width * 0.002)) for j, k in zip(*rails))
                    return *xy, self.ground(*xy) + z

                z0 = -0.13 + i * 0.183
                h = min(z0 + 0.174, skyline((a + b) * 0.5) - self.rng.uniform(0.006, 0.051))
                if h - z0 < 0.055:
                    continue
                depth = self.rng.uniform(0.411, 0.494)
                if h + 0.12 >= skyline((a + b) * 0.5):
                    depth *= self.rng.uniform(0.89, 1.04)

                # The block coordinate is metres while Via's stations are millimetres.
                def at(x, z, d):
                    return plane(x * 1000, z, d)

                self.block(
                    [
                        (a * 0.001, z0),
                        (b * 0.001, z0 + 0.004),
                        (b * 0.001, h - self.rng.uniform(0, 0.018)),
                        (a * 0.001, h),
                    ],
                    at,
                    depth,
                    self.color(z0),
                    self.rng.uniform(0.013, 0.021),
                )
                if h + 0.035 >= skyline((a + b) * 0.5) and i >= 2 and self.rng.random() < 0.23:
                    start, end = a * 0.001 + 0.012, b * 0.001 - 0.016
                    self.rect(at, start, h + 0.003, end, h + 0.083, depth + 0.05, self.color(z0), 0.014)

    def fallen(self):
        patches = (
            (-4.19, 1.46, 16, 0.64),
            (-3.03, 1.14, 15, 0.61),
            (-0.26, 1.67, 9, 0.30),
            (2.58, 1.89, 14, 0.51),
            (-4.20, -0.96, 16, 0.57),
            (-2.55, -3.13, 18, 0.49),
            (-0.27, -3.43, 17, 0.43),
            (3.93, -0.04, 18, 0.57),
            (4.28, -0.49, 13, 0.48),
        )
        for px, py, count, radius in patches:
            for i in range(count):
                angle = self.rng.uniform(0, 2 * pi)
                spread = radius * sqrt(self.rng.random())
                x, y = px + cos(angle) * spread, py + sin(angle) * spread
                yaw = self.rng.uniform(0, 2 * pi)
                tilt = self.rng.uniform(-0.45, 0.45)
                z = self.ground(x, y)
                large = i < 3
                w = self.rng.uniform(0.22, 0.49) if large else self.rng.uniform(0.056, 0.24)
                h = self.rng.uniform(0.15, 0.34) if large else w * self.rng.uniform(0.38, 0.74)

                def plane(s, v, d):
                    dx = s * cos(tilt) - v * sin(tilt)
                    return (
                        x + dx * cos(yaw) - d * sin(yaw),
                        y + dx * sin(yaw) + d * cos(yaw),
                        z + s * sin(tilt) + v * cos(tilt),
                    )

                self.block(
                    [
                        (-w * 0.48, -0.039),
                        (w * 0.43, -0.028),
                        (w * 0.53, h * 0.56),
                        (w * 0.21, h),
                        (-w * 0.33, h * 0.88),
                        (-w * 0.53, h * 0.39),
                    ],
                    plane,
                    w * self.rng.uniform(0.61, 1.11),
                    self.color(z + 0.31),
                    min(0.028, w * 0.14),
                    0.86 if w > 0.135 else 0.50,
                )

    def threshold(self):
        plates = (
            (0.99, 1.92, 0.42, 0.35, -0.07),
            (1.37, 1.93, 0.31, 0.34, 0.045),
            (1.71, 1.95, 0.39, 0.33, 0.08),
            (1.47, 1.62, 0.29, 0.21, -0.25),
            (1.02, 2.22, 0.31, 0.18, 0.18),
        )
        for x, y, w, h, yaw in plates:
            z = self.ground(x, y) - 0.018

            def plane(u, v, d):
                xx, yy = x + u * cos(yaw) - v * sin(yaw), y + u * sin(yaw) + v * cos(yaw)
                return xx, yy, z - d + u * 0.02

            poly = [
                (-w * 0.44, -h * 0.38),
                (w * 0.40, -h * 0.51),
                (w * 0.51, -h * 0.12),
                (w * 0.38, h * 0.44),
                (-w * 0.33, h * 0.52),
                (-w * 0.50, h * 0.18),
            ]
            stone = shade((0.42, 0.391, 0.295), self.rng.uniform(0.89, 1.11))
            self.block(poly, plane, 0.114, stone, 0.016, 0.77)


def check_dimensions(rise_mm, width_mm, pitch_mm):
    for name, value, low, high in (
        ("window-rise-mm", rise_mm, 1200, 1540),
        ("window-width-mm", width_mm, 1800, 2320),
        ("block-pitch-mm", pitch_mm, 270, 440),
    ):
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"--{name} must be an integer from {low} to {high} mm; got {value!r}")


def insert_base_mm(window_rise_mm):
    return WINDOW_SPRING_MM + window_rise_mm - 720


def insert_mounts():
    """Native mount positions in the insert's local Via millimetres."""
    return {
        name: {"at": [0, 0], "rise": height, "connector": f"tracery_{name}"}
        for name, height, _, _, _ in INSERT_SEAMS
    }


def host_mounts(window_rise_mm):
    """Native mount positions on the separately exported cloister."""
    base = insert_base_mm(window_rise_mm)
    return {
        name: {"at": [INSERT_X_MM, MAIN_Y_MM], "rise": base + height, "connector": f"tracery_{name}"}
        for name, height, _, _, _ in INSERT_SEAMS
    }


def fitted_insert(stone, plane, rise, central_lancet, outer_arch, triangles, mounts):
    """Emit flat-ended host stones and check contact against the positioned insert."""
    base = insert_base_mm(rise)
    top = base + INSERT_HEIGHT_MM

    def curved_end(name, member, end):
        # Key the rough end into the existing arch by 2 mm. The finished insert
        # face at the other end stays flush with its matching seat.
        inset = -2 if end == -1 else 2
        return [
            (WINDOW_X_MM + dx, end_span(name, member, (INSERT_X_MM + dx, MAIN_Y_MM), end)[end] + inset)
            for dx in (-60, 0, 60)
        ]

    foot = curved_end("central lancet", central_lancet, -1)
    foot.extend(((WINDOW_X_MM + 122, base), (WINDOW_X_MM - 122, base)))
    crown = [(WINDOW_X_MM - 74, top), (WINDOW_X_MM + 74, top)]
    crown.extend(reversed(curved_end("outer arch", outer_arch, 0)))
    hosts = {
        "foot": stone.insert_transition(plane, "foot", foot, 228),
        "crown": stone.insert_transition(plane, "crown", crown, 228),
    }
    expected_mounts = host_mounts(rise)
    positioned_mounts = {
        name: {
            "at": [INSERT_X_MM + mount["at"][0], MAIN_Y_MM + mount["at"][1]],
            "rise": base + mount["rise"],
            "connector": mount["connector"],
        }
        for name, mount in mounts.items()
    }
    for name, expected in expected_mounts.items():
        if positioned_mounts.get(name) != expected:
            raise ValueError(f"window insert {name}: mount must match the host socket {expected}")

    positioned = tuple(
        tuple((x + INSERT_X_MM, y + MAIN_Y_MM, z + base) for x, y, z in triangle)
        for triangle in triangles
    )
    seats = tuple(
        InsertSeat(
            name,
            expected_mounts[name]["connector"],
            SupportRegion(
                name,
                (INSERT_X_MM - width, MAIN_Y_MM - depth, INSERT_X_MM + width, MAIN_Y_MM + depth),
                direction,
            ),
        )
        for name, _, width, depth, direction in INSERT_SEAMS
    )
    contact = check_insert(
        "window insert",
        positioned,
        mounts=positioned_mounts,
        seats=seats,
        hosts=hosts,
        envelope_mm=(
            INSERT_X_MM - INSERT_HALF_WIDTH_MM, MAIN_Y_MM - INSERT_HALF_DEPTH_MM, base,
            INSERT_X_MM + INSERT_HALF_WIDTH_MM, MAIN_Y_MM + INSERT_HALF_DEPTH_MM, top,
        ),
        policy=SupportPolicy(sample_mm=10, max_overhang_mm=0, gap_tolerance_mm=0.002, max_overlap_mm=0.002),
    )
    lancet_gap, arch_gap = ornament.check_clearance(positioned, outer_arch, central_lancet)
    return InsertReport(contact, round(lancet_gap, 3), round(arch_gap, 3))


def build(
    mesh,
    ground,
    *,
    window_rise_mm=DEFAULT_RISE_MM,
    window_width_mm=DEFAULT_WIDTH_MM,
    block_pitch_mm=DEFAULT_PITCH_MM,
    seed=DEFAULT_SEED,
    insert_variant="quatrefoil",
    insert_mesh=None,
    authored_insert=None,
):
    """Emit the host and check either a carved or an authored local insert."""
    check_dimensions(window_rise_mm, window_width_mm, block_pitch_mm)
    s = Stonework(mesh, ground, seed)
    width_scale = window_width_mm / DEFAULT_WIDTH_MM

    def main(x, z, d):
        return (MAIN_ORIGIN_X_MM / 1000 + x, MAIN_Y_MM / 1000 + d, z)

    # Surviving wall lengths are independent of the arch profile. Short torn faces
    # interrupt the level beds, with the highest remnant left of the crown.
    crest = [
        (0, 3.63),
        (0.51, 3.66),
        (0.73, 3.61),
        (0.79, 4.44),
        (1.10, 4.44),
        (1.18, 5.18),
        (1.65, 5.22),
        (1.98, 5.18),
        (2.10, 5.12),
        (2.28, 5.20),
        (2.78, 5.20),
        (3.00, 5.19),
        (3.13, 4.50),
        (3.47, 4.49),
        (3.72, 4.46),
        (3.82, 4.98),
        (4.16, 4.98),
        (4.48, 5.02),
        (4.57, 4.25),
        (4.88, 4.22),
        (5.02, 3.50),
        (5.63, 3.49),
        (6.13, 3.53),
        (6.23, 2.77),
        (6.58, 2.69),
        (6.96, 2.71),
    ]
    window = Arch(WINDOW_X_MM, window_width_mm / 2, WINDOW_SPRING_MM, window_rise_mm)
    door = Arch(5710, 760, 1780, 790)
    main_wall, main_stock = s.ashlar_wall(
        "main",
        main,
        6.96,
        crest,
        -0.17,
        0.515,
        (window.opening(1040, 185), door.opening(-220, 177)),
        block_pitch_mm / 1000,
    )
    moulded = (
        (0, 0.185, 0, 0.515, 0.86),
        (0.007, 0.041, -0.288, 0.117, 0.83),
        (0.037, 0.083, -0.338, 0.100, 1.03),
        (0.081, 0.112, -0.290, 0.094, 0.89),
        (0.111, 0.154, -0.314, 0.098, 1.07),
        (0.148, 0.209, -0.273, 0.085, 0.99),
        (0.021, 0.093, 0.259, 0.093, 0.95),
        (0.107, 0.176, 0.262, 0.084, 1.02),
    )
    start = s.capture()
    window_roots = s.arch(
        main, window, moulded, 12, SILL_Z_MM + 50, backing=True, root="main/fixed-window-arch"
    )
    outer_arch = s.emitted(start)
    door_roots = s.arch(
        main,
        door,
        (
            (0, 0.177, 0, 0.609, 0.86),
            (0.014, 0.057, -0.337, 0.127, 1.03),
            (0.059, 0.094, -0.337, 0.096, 0.86),
            (0.088, 0.155, -0.357, 0.134, 1.04),
            (0.150, 0.182, -0.323, 0.082, 0.96),
            (0.035, 0.159, 0.339, 0.104, 0.96),
        ),
        10,
        -160,
        backing=True,
        root="main/fixed-door-arch",
    )
    sill_left = (window.x_mm - window.half_width_mm - 280) / 1000
    sill_right = (window.x_mm + window.half_width_mm + 290) / 1000
    start = s.capture()
    s.rail(
        main,
        sill_left,
        sill_right,
        SILL_Z_MM / 1000,
        (
            (-0.223, -0.130, 0.70, 0.81),
            (-0.129, -0.071, 0.76, 0.94),
            (-0.075, 0.011, 0.85, 1.05),
            (0.005, 0.058, 0.79, 1.06),
        ),
        0.40,
    )
    sill_bed = (
        (sill_left, (SILL_Z_MM + 39) / 1000),
        (sill_right, (SILL_Z_MM + 39) / 1000),
        (sill_right, (SILL_Z_MM + 62) / 1000),
        (sill_left, (SILL_Z_MM + 62) / 1000),
    )
    s.core(sill_bed, main, 0.18, MORTAR)
    sill = s.emitted(start)
    for a, b in ((0.014, sill_left), (sill_right + 0.01, 4.92), (6.51, 6.93)):
        s.rail(
            main,
            a,
            b,
            0.16,
            ((-0.104, -0.004, 0.64, 0.77), (-0.002, 0.10, 0.67, 0.91), (0.101, 0.152, 0.62, 0.94)),
            0.44,
        )

    inner = (
        (0, 0.077, 0, 0.24, 0.89),
        (0.008, 0.036, -0.144, 0.079, 1.01),
        (0.037, 0.076, -0.115, 0.073, 0.89),
        (0.015, 0.073, 0.126, 0.072, 0.98),
    )
    lancets = []
    feet = [(window, moulded[0][1], outer_arch)]
    for dx, w, spring, rise in ((-678, 237, 2650, 550), (0, 314, 2780, 680), (678, 237, 2650, 550)):
        lancet = Arch(
            window.x_mm + dx * width_scale, w * width_scale, spring, rise + window_rise_mm - DEFAULT_RISE_MM
        )
        start = s.capture()
        s.arch(main, lancet, inner, 7, SILL_Z_MM + 48, 0.255, backing=True)
        body = s.emitted(start)
        lancets.append(body)
        feet.append((lancet, inner[0][1], body))

    for arch, outer, body in feet:
        for side in (-1, 1):
            x_mm, _ = arch.point(side, 0, outer * 500)
            at = x_mm + MAIN_ORIGIN_X_MM, MAIN_Y_MM
            name = f"window sill and jamb at x={at[0]:g} mm"
            check_contact(
                name, end_span(name, sill, at, -1), end_span(name, body, at, 0), max_overlap_mm=20
            )

    profiles = tuple(across_wall(body) for body in lancets)
    for pair, (left, right) in enumerate(pairwise(profiles), 1):
        for z_mm in (1200, 1950, 2550):
            at = z_mm, -MAIN_Y_MM
            name = f"window mullion {pair} at z={z_mm} mm"
            check_contact(
                name, end_span(name, left, at, -1), end_span(name, right, at, 0), max_overlap_mm=45
            )

    for dx in (-350, 350):
        center = (window.x_mm + dx * width_scale) / 1000
        for z, glyph in (
            (SILL_Z_MM / 1000 + 0.105, ((-0.045, 0.035, 0.37, 0.93), (0.035, 0.078, 0.31, 1.04))),
            ((2650 - 20) / 1000, ((-0.054, 0.016, 0.325, 0.96), (0.016, 0.075, 0.365, 1.03))),
        ):
            s.rail(main, center - 0.078, center + 0.078, z, glyph, 0.17)

    if authored_insert is None:
        local = type(mesh)() if insert_mesh is None else insert_mesh
        ornament.make(local, insert_variant)
        triangles, mounts = local.triangles_mm(), insert_mounts()
    else:
        triangles, mounts = authored_insert
    insert_report = fitted_insert(s, main, window_rise_mm, lancets[1], outer_arch, triangles, mounts)
    if insert_mesh is None and authored_insert is None:
        mesh.append(
            local,
            offset=(INSERT_X_MM / 1000, MAIN_Y_MM / 1000, insert_base_mm(window_rise_mm) / 1000),
        )

    # A perpendicular fragment and freestanding edges define the lost roof.
    def west(a, z, d):
        return (-4.28 + d, 1.91 - a, z)

    west_opening = Arch(1620, 470, 1200, 730)
    west_wall, west_stock = s.ashlar_wall(
        "west",
        west,
        3.22,
        [
            (0, 3.51),
            (0.26, 3.48),
            (0.55, 2.93),
            (0.74, 2.68),
            (1.02, 2.88),
            (1.22, 2.81),
            (1.46, 2.55),
            (1.68, 2.65),
            (1.89, 2.43),
            (2.11, 2.36),
            (2.34, 1.90),
            (2.57, 2.01),
            (2.82, 1.53),
            (2.96, 1.59),
            (3.22, 1.28),
        ],
        -0.15,
        0.475,
        (west_opening.opening(520, 129),),
        0.31,
        0.187,
    )
    west_roots = s.arch(
        west,
        west_opening,
        (
            (0, 0.129, 0, 0.50, 0.84),
            (0.021, 0.093, -0.268, 0.092, 1.03),
            (0.037, 0.118, 0.262, 0.079, 0.97),
        ),
        8,
        520,
        0.193,
        backing=True,
        root="west/fixed-arch",
    )
    s.rail(west, 0.98, 2.31, 0.475, ((-0.067, 0.005, 0.55, 0.89), (0.003, 0.066, 0.60, 1.03)), 0.34)
    s.buttress(-4.03, 1.96, 2.36, 0.46, 0.006)
    s.buttress(-0.33, 1.96, 1.96, 0.33, -0.021)
    s.buttress(2.43, 1.98, 1.86, 0.31, -0.014)

    def east(a, z, d):
        return (3.61 + 0.768 * a - 0.640 * d, -0.62 + 0.640 * a + 0.768 * d, z)

    east_void = Arch(975, 322, 740, 550)
    east_sill_mm = 175
    east_wall, east_stock = s.ashlar_wall(
        "east",
        east,
        1.91,
        [
            (0, 0.63),
            (0.30, 1.02),
            (0.52, 1.60),
            (0.87, 1.81),
            (1.17, 1.58),
            (1.41, 1.32),
            (1.69, 0.86),
            (1.91, 0.48),
        ],
        -0.17,
        0.384,
        (east_void.opening(east_sill_mm, 119),),
        0.268,
        0.173,
    )
    east_roots = s.arch(
        east,
        east_void,
        (
            (0, 0.115, 0, 0.402, 0.86),
            (0.011, 0.080, -0.214, 0.088, 1.02),
            (0.028, 0.105, 0.199, 0.082, 0.99),
        ),
        7,
        203,
        0.177,
        backing=True,
        root="east/fixed-arch",
    )
    s.rail(
        east, 0.46, 1.48, east_sill_mm / 1000, ((-0.074, 0.012, 0.50, 0.83), (0.012, 0.075, 0.52, 0.99)), 0.31
    )
    # The fitted arches and their emitted, continuous mortar beds are fixed assemblies.
    # Decorative mouldings, the insert and its seats play no role in crest bearing.
    reports = (
        s.lay_crest(main_wall, main_stock, window_roots + door_roots),
        s.lay_crest(west_wall, west_stock, west_roots),
        s.lay_crest(east_wall, east_stock, east_roots),
    )
    s.foreground()
    s.fallen()
    s.threshold()
    return GardenBearingReport(
        BED_POLICY,
        tuple(root for report in reports for root in report.roots),
        tuple(block for report in reports for block in report.blocks),
        tuple(block for report in reports for block in report.omitted),
        insert_report,
    )
