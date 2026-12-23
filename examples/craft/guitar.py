"""Draw the Sundial archtop from the scale line, bout curves and two sound holes."""

import argparse
import sys
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import Joints, geometry, tree
from shapes import (
    Frame,
    Part,
    area,
    disk,
    grid,
    inset,
    pipe,
    plate,
    rect,
    roundpath,
    spar,
    turn,
)

PAINT = {
    "wood": ("FFEDCE", 0.04, 0.39, "walnut"),
    "lacquer": ("9A3013", 0.13, 0.46, "turned"),
    "black": ("191728", 0.12, 0.31, None),
    "lining": ("210F0B", 0.0, 0.7, None),
    "shell": ("FFE6B1", 0.14, 0.36, "turned"),
    "pearl": ("C8F5ED", 0.4, 0.34, "turned"),
    "blue": ("0C8180", 0.32, 0.23, "turned"),
    "wire": ("EBDAC1", 0.76, 0.42, None),
}
BRIDGE = 245
SCALE = 640
NUT = BRIDGE + SCALE
FOOT = {"left": -28, "right": 28}
ORIGIN = (0, 0, 0)


@dataclass(frozen=True)
class Bowl:
    waist: int
    depth: int
    rise: int
    horns: int

    def carve(self, x, y, back=False):
        """Lift the two plates and their bindings together. The ribs taper at the neck."""
        width = 179 + (self.waist - 120) * 0.6
        arch = self.rise * np.maximum(0, 1 - (x / width) ** 2) ** 2
        arch *= np.maximum(0, 1 - ((y - BRIDGE) / 246) ** 2) ** 2
        return -self.depth + y * 0.026 - 0.52 * arch if back else arch

    def eye(self, hand):
        return hand * (90 + (self.waist - 120) * 0.4)


def curve(n, start, *segments):
    """Sample each cubic up to the start of the next one."""
    spans = []
    t = np.arange(n)[:, None] / n
    weights = np.hstack(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3))
    for a, b, end in segments:
        spans.append(weights @ [start, a, b, end])
        start = end
    return np.vstack(spans)


def outline(bowl, n):
    w = bowl.waist

    def side(cut):
        shoulder = (
            [
                ((w, 375), (178, 416), (165, 493)),
                ((161, 517), (144, 508), (128, 480)),
                ((102, 432), (57, 431), (48, 470)),
                ((38, 512), (60, 546), (0, 546)),
            ]
            if cut
            else [
                ((w, 353), (166, 377), (166, 434)),
                ((166, 510), (89, 546), (0, 546)),
            ]
        )
        return curve(
            n, (0, 12), ((132, 12), (210, 74), (210, 169)), ((210, 242), (w, 258), (w, 318)), *shoulder
        )

    bass = side(bowl.horns == 2)
    rim = np.vstack((side(bowl.horns > 0), (0, 546), bass[:0:-1] * (-1, 1)))
    return rim.tolist()


def sound_hole(bowl, hand, n):
    # Two scrolls and small opposing nicks. The inner lip is cut in the same contour.
    loop = curve(
        n,
        (-7, 63),
        ((-8, 45), (-20, 39), (2, 5)),
        ((4, 2), (11, 6), (11, 2)),
        ((11, -1), (6, -1), (7, -4)),
        ((19, -36), (37, -69), (16, -81)),
        ((-3, -90), (-6, -62), (10, -64)),
        ((18, -65), (16, -73), (20, -70)),
        ((26, -61), (7, -42), (-6, -6)),
        ((-8, -2), (-16, -6), (-16, -2)),
        ((-16, 1), (-11, 0), (-10, 3)),
        ((-22, 45), (-28, 71), (-21, 78)),
        ((-10, 93), (8, 75), (-1, 67)),
        ((-4, 65), (-7, 70), (-7, 63)),
    )
    path = (loop * (hand, 1) + (bowl.eye(hand), BRIDGE)).tolist()
    return path if area(path) > 0 else path[::-1]


def inlays():
    """Closed, disjoint islands in the back. The two long strips follow the book joint."""
    for y, end in [(30, BRIDGE - 79), (BRIDGE + 79, 526)]:
        for hand in (-1, 1):
            yield "lines", "shell", rect(hand * 2, (y + end) * 0.5, 1.2, end - y)
        yield "rays", "honey", rect(0, (y + end) * 0.5, 1.4, end - y)
    yield (
        "sun",
        "pearl",
        [(np.cos(t) * r, BRIDGE + np.sin(t) * r) for t, r in zip(np.arange(16) * np.pi / 8, (18, 10) * 8)],
    )
    lengths = [48, 30, 40, 30, 76, 30, 40, 30]
    for i, length in enumerate(lengths * 2):
        t = np.pi * i / 8
        u, v = np.cos(t), np.sin(t)
        jewel = [(20, 0), (24, -3.7), (length, 0), (24, 3.7)]
        yield (
            ("rays" if i % 2 else "tips"),
            ("honey" if i % 2 else "shell"),
            [(x * u - y * v, BRIDGE + x * v + y * u) for x, y in jewel],
        )


def skin(bowl, border, holes, step, back):
    """Cut the planar boundary first, then bend the triangulation over the arch."""
    from mathutils import Vector
    from mathutils import geometry as triangulation

    vertices, cuts = [], []
    islands = list(inlays()) if back else []
    for path in [border, *holes, *(item[2] for item in islands)]:
        cuts.append(list(range(len(vertices), len(vertices) + len(path))))
        vertices.extend(path)
    # Free interior stations give the carved surface curvature between the cuts.
    for y in np.arange(19.3, 542, step):
        for x in np.arange(-199.6, 201, step):
            vertices.append((x, y))
    if not back:
        vertices.extend(p for x in FOOT.values() for p in bearings(x))
    _, _, faces, sources, _, owners = triangulation.delaunay_2d_cdt(
        list(map(Vector, vertices)), [], cuts, 1, 1e-5, True
    )
    # A cutout leaves an opening. An inlay takes the same triangles away from
    # the wood and assigns them to the named island, with no overlaid faces.
    groups = [("wood", "wood"), *((name, finish) for name, finish, _ in islands)]
    tri, labels = [], []
    for face, owners_here in zip(faces, owners, strict=True):
        if 0 not in owners_here:
            continue
        if not back and len(owners_here) > 1:
            continue
        if len(owners_here) > 2:
            raise ValueError("Inlays overlap. Separate the rays and the centre strips.")
        tri.append(face)
        labels.append(groups[max(owners_here)][0])
    tri = np.asarray(tri)
    labels = np.asarray(labels)
    used, indices = np.unique(tri.ravel(), return_inverse=True)
    tri = indices.reshape(-1, 3)
    # Blender triangulates in its precision. Lift the maker's original stations
    # so that the plate, inner lining and binding export exactly the same rim.
    if any(len(sources[i]) != 1 for i in used):
        raise ValueError("Ambiguous carving stations. Move the grid off the contour.")
    x, y = np.array(vertices)[[sources[i][0] for i in used]].T

    def height(x, y):
        return bowl.carve(x, y, back)

    z = height(x, y)
    # Same surface normal on both sides of a change in station density.
    dx = (height(x - 0.1, y) - height(x + 0.1, y)) / 0.2
    dy = (height(x, y - 0.1) - height(x, y + 0.1)) / 0.2
    normals = np.stack([dx, dy, np.ones_like(z)], axis=1)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    key = "body.back" if back else "body.top"
    for inner in [False, True]:
        v = np.column_stack((x, y, z + (6 if back else -6) * inner))
        uv = np.column_stack((0.03 + abs(x) / 258, y / 590))
        flip = back != inner
        oriented = tri[:, ::-1] if flip else tri
        normal = -normals if flip else normals
        if inner:
            yield Part(key + ".inside", "lining", v, normal, uv, oriented, ORIGIN)
        else:
            for region, finish in dict(groups).items():
                name = key if region == "wood" else key + "." + region
                selected = oriented[labels == region]
                keep, idx = np.unique(selected.ravel(), return_inverse=True)
                yield Part(name, finish, v[keep], normal[keep], uv[keep], idx.reshape(-1, 3), ORIGIN)


def trim(bowl, path, name, finish, profile, back=False):
    rows = []
    for w, depth in profile:
        rim = inset(path, w)
        x, y = np.asarray(rim + rim[:1]).T
        z = bowl.carve(x, y, back) + (-depth if back else depth)
        rows.append(np.column_stack((x, y, z)))
    return grid(name, finish, rows, row_first=False, flip=back, smooth_seams=True, repeats=(8, 1))


def shell(bowl, n, explode):
    path = outline(bowl, n * 2)
    slots = [sound_hole(bowl, hand, n) for hand in (-1, 1)]
    for back in [False, True]:
        dz = 72 * (-1 if back else 1) if explode else 0
        yield from Frame(at=(0, 0, dz)).carry(plate_set(bowl, n, path, slots, back))
    for w, name, finish in [(0, "ribs", "lacquer"), (6, "inner", "lining")]:
        ring = inset(path, w)
        x, y = np.array(ring + ring[:1]).T
        lo = bowl.carve(x, y, True) + 6
        hi = bowl.carve(x, y) - 6
        yield grid(
            "body." + name,
            finish,
            [np.column_stack((x, y, z)) for z in (lo, hi)],
            row_first=False,
            flip=bool(w),
            smooth_seams=True,
            repeats=(5, 1),
        )


def plate_set(bowl, n, path, slots, back):
    yield from skin(bowl, inset(path, 6), [] if back else slots, 144 / n, back)
    key = "body.back." if back else "body."
    rolled = [(0, -6), (0, -1.2), (0.35, -0.35), (1.2, 0), (3, 0)]
    yield trim(bowl, path, key + "binding", "shell", rolled, back)
    for i, finish in enumerate(("black", "honey", "black")):
        yield trim(bowl, path, key + f"line{i}", finish, [(3 + i, 0), (4 + i, 0)], back)
    if back:
        return
    for i, slot in enumerate(slots):
        yield trim(
            bowl,
            slot,
            f"body.scroll{i}",
            "shell",
            [(0, 0), (0.8, 0), (1.2, -0.4), (1.2, -5.6), (0.8, -6), (0, -6)],
        )


def bearings(x):
    return [(x + dx, BRIDGE + dy) for dx in (-7, 7) for dy in (-3, 3)]


def shoe(bowl, key, x, lift):
    """Carve the underside of a shoe over the arch and keep its top horizontal."""
    from mathutils import Vector
    from mathutils import geometry as triangulation

    foot = plate("bridge." + key, "black", rect(x, BRIDGE, 22, 14, 3), 0, 30, 0.8)
    # Give the contact face a sample at each bearing corner.
    select = (foot.normals[:, 2] == -1) & (foot.normals[:, :2] == 0).all(axis=1)
    foot.faces = foot.faces[~select[foot.faces].all(axis=1)]
    ids = np.flatnonzero(select).tolist()
    for point in bearings(x):
        ids.append(len(foot.points))
        foot.points = np.vstack((foot.points, (*point, 0)))
        foot.normals = np.vstack((foot.normals, (0, 0, -1)))
        foot.uv = np.vstack((foot.uv, np.array(point) / 42))
    _, _, fs, _, _, _ = triangulation.delaunay_2d_cdt(
        [Vector(foot.points[i, :2]) for i in ids], [], [], 0, 1e-6, True
    )
    foot.faces = np.vstack((foot.faces, np.asarray(ids)[fs][:, ::-1]))
    x, y, z = foot.points.T
    underside = z < 2
    z[underside] += bowl.carve(x[underside], y[underside])
    return foot.translated((0, 0, lift))


def bridge(bowl, n, misfit):
    for key, x in FOOT.items():
        yield shoe(bowl, key, x, 2 if misfit and key == "left" else 0)
        at = (x, BRIDGE, 0)
        yield disk("bridge." + key + ".wheel", "brass", at, 30, 33, 8, steps=n * 2)
        yield disk("bridge." + key + ".screw", "honey", at, 33, 35, 3.5, steps=n)
    yield plate("bridge.rail", "black", rect(0, BRIDGE, 88, 10, 3), 35, 39, 0.8)
    yield plate("bridge.cap", "brass", rect(0, BRIDGE, 76, 8, 2), 39, 40, 0.3)
    for i in range(6):
        at = ((i - 2.5) * 11, BRIDGE, 0)
        yield plate(f"bridge.saddle{i}", "shell", rect(0, 0, 7, 5, 1), 40, 43, 0.35, pos=at)


def pickup(bowl, key, y, n):
    bottom = bowl.carve(0, y) - 4
    yield plate(key + ".ring", "black", rect(0, y, 96, 43, 6), bottom, 29, 1.5)
    yield plate(key + ".cover", "honey", rect(0, y, 75, 36, 4), 29, 35, 1.8)
    yield plate(key + ".rail", "bronze", rect(0, y - 6, 68, 6, 2), 35, 35.6, 0.2)
    for i in range(6):
        yield disk(key + f".pole{i}", "nickel", ((i - 2.5) * 10, y + 7, 0), 35, 35.9, 2.8, steps=n)
    for side in (-1, 1):
        at = (side * 42, y, 0)
        yield disk(key + f".adjust{side}", "nickel", at, 29, 30.2, 2.4, steps=n)
        if n > 11:
            yield plate(key + f".slot{side}", "iron", rect(0, 0, 3.8, 0.6), 30.2, 30.5, 0.1, pos=at, yaw=32)


def tail(n):
    # Anchor the two rails at the end block. Keep daylight between the rails and the plate.
    yield plate("tail.block", "ebony", rect(0, 30, 58, 30, 9), -55, 0, 3)
    yield plate("tail.hinge", "brass", rect(0, 16, 68, 10, 3), -42, 11, 1.5)
    yield disk("tail.pin", "honey", (0, 16, 11), -37, 37, 5, 1, "x", n * 2)
    yield disk("tail.button", "brass", (0, 0, -24), -12, -7, 5.5, 1, "down", n * 2)
    yield disk("tail.knob", "honey", (0, 0, -24), -7, 0, 10, 2, "down", n * 2)
    for sign in (-1, 1):
        yield spar(f"tail.rail{sign}", "honey", [(sign * 23, 16, 11), (sign * 27, 133, 27)], 3, sides=n)
    arms = [(0, 21), (15, 34), (16, 101), (26, 116), (42, 120), (42, 146), (0, 150)]
    wings = arms + [(-x, y) for x, y in arms[-2:0:-1]]
    shield = roundpath(wings, 6, 5 if n > 6 else 2)
    eyes = [rect(hand * 10, 72, 5.5, 60, 2.7) for hand in (-1, 1)]
    plaque = roundpath([(0, 36), (6, 42), (6, 105), (20, 124), (-20, 124), (-6, 105), (-6, 42)], 3)
    tilt = Frame.turn("x", 8, (0, 0, 5))
    yield from tilt.carry(
        [
            plate("tail.brass", "honey", shield, 0, 6, 0.9, holes=eyes),
            plate("tail.shield", "black", plaque, 6, 7.5, 0.45),
            plate("tail.spire", "pearl", [(0, 50), (4, 97), (0, 112), (-4, 97)], 7.5, 8, 0.1),
        ]
    )
    for i in range(6):
        yield disk(f"tail.eye{i}", "bronze", ((i - 2.5) * 11, 136, 0), 27, 32, 3.1, steps=n)


def dressing(bowl, n):
    yield from pickup(bowl, "pickup.high", 390, n)
    if bowl.horns:
        yield from pickup(bowl, "pickup.low", 312, n)
    # The notch on the floating guard follows the extra pickup.
    x = bowl.eye(1)
    points = [
        (52, 412),
        (129, 413),
        (117, 389),
        (91, 376),
        (x - 24, 340),
        (x - 26, 296),
        (43, 260),
        (35, 260),
    ]
    points += [(35, 285), (53, 289), (53, 336), (36, 340)] if bowl.horns else [(32, 287)]
    points += [(36, 353), (52, 366)]
    guard = roundpath(points[::-1], 10, 5 if n > 6 else 3)
    yield plate("guard.rim", "shell", guard, 25, 28, 0.6)
    yield plate("guard.face", "black", inset(guard, 1.4), 28, 30, 0.25)
    # A brass sun in a turquoise bezel with individually cut pearl rays.
    centre = (78, 379, 0)
    yield disk("guard.sun", "honey", centre, 30, 30.6, 7, 0.25, steps=2 * n)
    yield pipe("guard.bezel", "blue", centre, 30, 30.42, 10, 2, steps=2 * n)
    for i in range(-3, 5):
        ray = [(0, 12), (2.3, 14), (0, 21 if i % 2 else 25), (-2.3, 14)]
        yield plate(f"guard.ray{i}", "pearl", ray, 30, 30.32, 0.07, pos=centre, yaw=i * 24)
    for i, (x, y) in enumerate([(108, 399), (50, 350)]):
        yield disk(f"guard.stay{i}", "brass", (x, y, 0), 0, 25, 4, steps=n)
        yield disk(f"guard.stud{i}", "honey", (x, y, 0), 30, 31, 2, steps=n)
    yield disk("guard.pin", "pearl", centre, 30.6, 30.96, 2.5, steps=n)
    for i, (x, y) in enumerate([(157, 180), (168, 134), (123, 113)]):
        key = f"control.{i}"
        z = bowl.carve(x, y)
        at = (x, y, z)
        yield disk(key + ".stem", "brass", at, -2, 5, 5, steps=n)
        yield turn(
            key + ".knob",
            "black",
            at,
            [(5, 0), (5, 15), (7, 16), (10, 12), (19, 10), (21, 9), (21, 0)],
            steps=2 * n,
        )
        yield disk(key + ".cap", "honey", at, 21, 22, 8, steps=2 * n)
        if n > 11:
            for j in range(10):
                tick = Frame.turn("z", j * 30 - 130, at)
                mark = plate(key + f".tick{j}", "shell", rect(0, 12, 0.8, 3), 8.7, 10.1, 0.2)
                yield from tick.carry([mark])
        yield plate(key + ".pointer", "black", rect(0, 4, 1.4, 7), 22, 22.4, 0.15, pos=at, yaw=40 * i - 30)


def neck(n):
    # The heel broadens against the neck block. The neck has a rounded D section.
    heel = [
        (498, 24, -46),
        (538, 29, -52),
        (556, 29, -45),
        (573, 28, -14),
        (591, 27, 5),
        (838, 21, 8),
        (863, 21, 6),
        (889, 24, 8),
    ]
    rows = []
    for y, radius, low in heel:
        rows.append(
            [
                (radius * np.cos(a), y, 24 + (24 - low) * np.sin(a))
                for a in np.linspace(np.pi, 2 * np.pi, 2 * n + 1)
            ]
        )
    yield grid("neck.shaft", "wood", rows, row_first=True, repeats=(1, 1))
    # Close the heel and peghead against the same section edges.
    for i, j in [(0, 1), (-1, -1)]:
        points = np.array(rows[i])
        points = np.vstack((points, [0, points[0, 1], 24]))
        faces = [[2 * n + 1, k, k + 1][::j] for k in range(2 * n)]
        yield Part(
            f"neck.end{i}",
            "ebony",
            points,
            np.tile([0, -j, 0], (len(points), 1)),
            points[:, [0, 2]] / 42,
            np.array(faces),
            ORIGIN,
        )
    board = [(-32, 411), (32, 411), (22, NUT - 3), (-22, NUT - 3)]
    # Close the flat of the D section against the bound fingerboard.
    yield grid("neck.flat", "wood", [((-r, y, 24), (r, y, 24)) for y, r, _ in heel], row_first=False)
    yield plate("neck.binding", "shell", board, 24, 28, 0.8)
    yield plate("neck.board", "black", inset(board, 1.6), 28, 32, 0.75)
    yield plate("neck.nut", "shell", rect(0, NUT, 44, 6, 1.6), 24, 34, 0.5)
    last = NUT
    for i in range(1, 22):
        y = BRIDGE + SCALE * 2 ** (-i / 12)
        half = 19 + 10 * (NUT - y) / (NUT - 411)
        yield disk(f"neck.fret{i}", "nickel", (0, y, 32), -half, half, 0.98, 0.18, "x", n)
        if i in (1, 3, 5, 7, 9, 12, 15, 17, 19):
            cy = (last + y) * 0.5
            h = (last - y) * 0.28
            for hand in (-1, 1):
                key = f"neck.tile{i}.{hand}"
                tile = [
                    (hand * x, cy + dy * h)
                    for x, dy in [(1, -0.35), (half - 4, -1), (half - 4, 0.35), (1, 1)]
                ]
                yield plate(key, "pearl", tile, 32, 32.18, 0.06, steps=1)
        if i == 12:
            for j in (-1, 1):
                yield disk(f"neck.mark{j}", "blue", (j * 10, cy, 0), 32.18, 32.4, 2, steps=n)
        last = y


HEAD = Frame.turn("x", -13, (0, NUT + 3, 26))


def post(i):
    place = min(i, 5 - i)
    return ((-1 if i < 3 else 1) * (26 + 2 * place), 43 + 43 * place, 13)


def head(n, custom):
    sides = [(22, 0), (24, 12), (41, 29), (46, 150), (49, 174), (31, 172), (13, 180), (0, 189)]
    cap = roundpath(sides + [(-x, y) for x, y in sides[-2::-1]], 10, 4 if n > 6 else 2)
    yield plate("head.block", "wood", cap, -19, 0, 1.6)
    yield plate("head.binding", "shell", inset(cap, 1.6), 0, 2, 0.6)
    yield plate("head.top", "black", inset(cap, 3.4), 2, 3, 0.28)
    # A single named ornament fits either carving, independent of any body cut.
    if custom:
        emblem = [
            (np.cos(t) * r, 103 + np.sin(t) * r * 1.4)
            for t, r in zip(np.arange(16) * np.pi / 8, (17, 6, 13, 6) * 4)
        ]
    else:
        emblem = [(0, 67), (12, 100), (0, 133), (-12, 100)]
    yield plate("head.inlay", "pearl", emblem, 3, 3.35, 0.1)
    yield disk("head.inlay.centre", "blue", (0, 101, 0), 3.35, 3.8, 5, steps=n * 2)
    for i in range(3):
        key = f"head.crown{i}"
        v = [(x, y + 7 * i) for x, y in [(0, 138), (29, 149), (26, 154), (0, 144), (-26, 154), (-29, 149)]]
        yield plate(key, "honey" if i == 1 else "pearl", v, 3, 3.33, 0.1)
    yield plate("head.plate", "bronze", roundpath([(-9, 5), (9, 5), (3, 37), (-3, 37)], 4), 3, 4, 0.25)
    for i in range(6):
        x, y, _ = post(i)
        s = np.sign(x)
        at = (x, y, 0)
        k = f"head.machine{i}"
        yield disk(k + ".collar", "honey", at, 3, 6.5, 7, 0.8, steps=2 * n)
        yield disk(k + ".peg", "nickel", at, 6.5, 17, 3.1, steps=n)
        yield disk(k + ".drum", "brass", at, -32, -19, 11, steps=2 * n)
        yield disk(k + ".back", "black", at, -33, -32, 7, steps=n)
        if n > 10:
            yield disk(k + ".seal", "honey", at, -34, -33, 4, steps=6)
            yield plate(k + ".stamp", "bronze", rect(0, 0, 4, 0.7), -34.3, -34, 0.08, pos=at, yaw=45)
        tx = s * 59
        yield spar(k + ".pin", "brass", [(x, y, -26), (tx, y, -26)], 3.3, sides=n)
        yield disk(k + ".nut", "honey", (s * 50, y, -26), -3, 3, 5, 0.6, "x", 6)
        yield plate(k + ".key", "pearl", rect(0, 0, 21, 24, 8), -30, -22, 3, pos=(s * 65, y, 0))
        if n > 11:
            yield disk(k + ".screw", "honey", (s * 65, y, 0), -22, -21, 2, steps=n)
            for j in range(4):
                yield pipe(k + f".coil{j}", "wire", at, 8 + j, 8.9 + j, 3.82, 0.75, steps=n)


def strings(n):
    for i in range(6):
        radius = 0.71 - i * 0.065
        x, u = (i - 2.5) * 11, (i - 2.5) * 7.2
        path = [(x, 136, 32), (x, BRIDGE, 43 + radius), (u, NUT, 34 + radius), HEAD.point(post(i))]
        yield spar(f"string.{i + 1}", "wire", path, radius, sides=12 if n > 10 else 8, start=(1, 0, 0))


def check_seams(parts, level):
    """Require each edge of this hollow body twice, once in each direction."""
    shell_parts = {k: v for k, v in parts.items() if k.startswith("body.")}
    if not shell_parts:
        raise ValueError(f"{level} shell unknown. Restore the body.")
    triangles = np.concatenate(list(shell_parts.values()))
    _, ids = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    edges = ids.reshape(-1, 3)[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    lo, hi = np.sort(edges, axis=1).T
    _, groups, counts = np.unique(lo * len(ids) + hi, return_inverse=True, return_counts=True)
    balance = np.bincount(groups, weights=np.sign(edges[:, 1] - edges[:, 0]))
    bad = (counts != 2) | (balance != 0)
    if bad.any():
        face = int(np.argmax(bad[groups])) // 3
        for key, faces in shell_parts.items():
            if face < len(faces):
                raise ValueError(
                    f"{level} {key} triangle {face} at an unmatched edge. "
                    "Restore the shared carving stations."
                )
            face -= len(faces)


def inspect(model, record, bowl):
    parts = dict(geometry(model, record))
    check_seams(parts, record["level"])
    joints = Joints(parts, record["level"])
    for key, x in FOOT.items():
        for u, v in bearings(x):
            joints.require_gap(
                "body.top",
                "bridge." + key,
                (u, v, 0),
                (u, v, 32),
                target=0,
                tolerance=0.02,
                remedy=f"Reseat the {key} foot.",
            )
    for i in range(6):
        x = 11 * (i - 2.5)
        joints.require_gap(
            f"bridge.saddle{i}",
            f"string.{i + 1}",
            (x, BRIDGE, 41),
            (x, BRIDGE, 48),
            target=0,
            tolerance=0.02,
            remedy="Refit the saddle under the string.",
        )
    a, b, c = parts["neck.shaft"].transpose(1, 0, 2)
    if np.any(np.cross(b - a, c - a)[:, 2] >= 0):
        raise ValueError("neck.shaft faces the fretboard. Reverse the D section.")
    for i in range(2):
        # Corresponding edges of each strip must advance the same way at the scrolls.
        key = f"body.scroll{i}"
        first, second = parts[key][::2], parts[key][1::2]
        outer = first[:, 1, :2] - first[:, 0, :2]
        inner = second[:, 1, :2] - second[:, 2, :2]
        if np.any((outer * inner).sum(axis=1) <= 0):
            raise ValueError(f"{key} folded inside a notch. Widen the notch or narrow the scroll.")
    # Measure the edge-normal projection between the outside and inside of
    # each front binding strip. Mitered corners themselves are a little wider.
    first, second = parts["body.binding"][::2], parts["body.binding"][1::2]
    start = np.split(first[:, 0, :2], 4)[0]
    end = np.split(first[:, 1, :2], 4)[0]
    edge = end - start
    strip = np.split(second[:, 2, :2], 4)[-1] - start
    width = (edge[:, 0] * strip[:, 1] - edge[:, 1] * strip[:, 0]) / np.linalg.norm(edge, axis=1)
    if not np.allclose(width, 3, atol=0.001, rtol=0):
        raise ValueError("body.binding width changed. Restore the 3 mm parallel offset.")
    guard = tree(parts["guard.rim"])
    for location in ["high", "low"] if bowl.horns else ["high"]:
        if guard.overlap(tree(parts[f"pickup.{location}.ring"])):
            raise ValueError(f"Open the guard notch around pickup.{location}.")
    top = tree(np.concatenate([parts[k] for k in ["body.top", "body.scroll0", "body.scroll1", "guard.rim"]]))
    bottom = tree(parts["body.back.inside"])
    for sign in (-1, 1):
        for dx, dy in [(0, 0), (-13, 70), (11, -74)]:
            at = (bowl.eye(sign) + dx * sign, BRIDGE + dy, 30)
            if top.ray_cast(at, (0, 0, -1))[0] or bottom.ray_cast(at, (0, 0, -1))[0] is None:
                raise ValueError(f"Open the soundboard over the intact back at {at} mm.")


def draw(args):
    bowl = Bowl(148, 96, 26, 0) if args.edit else Bowl(120, 74, 19, 0)
    bowl = replace(bowl, horns=2 if args.double else int(args.swap))
    copies = {}
    for level, n in [("close", 18), ("play", 11), ("far", 6)]:
        parts = []
        for offset, group in [
            ((0, 0, 0), shell(bowl, n, args.explode)),
            ((0, 0, 154), bridge(bowl, n, args.misfit)),
            ((0, 0, 154), tail(n)),
            ((0, 0, 154), dressing(bowl, n)),
            ((0, 80, 0), neck(n)),
            ((0, 145, 0), HEAD.carry(head(n, args.custom))),
            ((0, 0, 245), strings(n)),
        ]:
            parts.extend(p.translated(offset) if args.explode else p for p in group)
        mounts = {} if args.explode else {"bridge": (0, BRIDGE, 43), "nut": (0, NUT, 34)}
        model, record = encode(parts, mounts, level, palette=PAINT)
        if not args.explode:
            inspect(model, record, bowl)
            print(level, "closed shell, 8 bearings, 6 saddles and 6 sound hole samples")
        print(level, len(parts), "parts", sum(len(p.faces) for p in parts), "triangles")
        copies[level] = (model, record)
    write_pack(args.folder, "guitar", copies)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--edit", action="store_true", help="broaden the waist and recarve the deeper body")
    cut = p.add_mutually_exclusive_group()
    cut.add_argument("--swap", action="store_true", help="cut the right shoulder and add a second pickup")
    cut.add_argument("--double", action="store_true", help="cut both shoulders and add the second pickup")
    p.add_argument("--custom", action="store_true", help="inlay a star on the headstock")
    view = p.add_mutually_exclusive_group()
    view.add_argument("--misfit", action="store_true", help="lift one foot but leave its marker in place")
    view.add_argument(
        "--explode", action="store_true", help="spread for inspection only, without mounts or fit"
    )
    draw(p.parse_args(sys.argv[sys.argv.index("--") + 1 :]))
