"""Build local parts. Grids keep the drawing's units. Convert to mm before export."""

import itertools
from dataclasses import dataclass, replace
from math import cos, dist, hypot, isfinite, pi, radians, remainder, sin, tau

import numpy as np


@dataclass
class Part:
    """Mesh in local coordinates with its own finish, origin and optional rotation."""

    name: str
    finish: str
    points: np.ndarray
    normals: np.ndarray
    uv: np.ndarray
    faces: np.ndarray
    at: tuple
    rotation: tuple | None = None

    def translated(self, offset):
        """Carry this part in its parent's axes. Keep its local mesh unchanged."""
        return replace(self, at=tuple(a + b for a, b in zip(self.at, offset, strict=True)))


def rotation_rows(value):
    """Row order, with an absent rotation for the identity."""
    if value is None:
        return None
    r = np.asarray(value, dtype=float)
    if (
        r.shape != (3, 3)
        or not np.isfinite(r).all()
        or not np.allclose(r.T @ r, np.eye(3), rtol=0, atol=1e-12)
        or np.linalg.det(r) <= 0
    ):
        raise ValueError("Expected a proper rotation. Draw scale, shear or reflection in the mesh.")
    if np.array_equal(r, np.eye(3)):
        return None
    return tuple(map(tuple, r.tolist()))


@dataclass(frozen=True)
class Frame:
    """A local origin and right-handed axes in the parent drawing."""

    rotation: tuple | None = None
    at: tuple = (0, 0, 0)

    def __post_init__(self):
        origin = np.asarray(self.at, dtype=float)
        if origin.shape != (3,) or not np.isfinite(origin).all():
            raise ValueError("Give the frame a finite XYZ origin.")
        object.__setattr__(self, "at", tuple(origin.tolist()))
        object.__setattr__(self, "rotation", rotation_rows(self.rotation))

    @classmethod
    def turn(cls, axis, degrees, at=(0, 0, 0)):
        if axis not in ("x", "y", "z") or not isfinite(degrees):
            raise ValueError("Choose x, y or z and a finite angle in degrees.")
        angle = remainder(degrees, 360)
        if angle % 90 == 0:
            c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][int(angle / 90) % 4]
        else:
            c, s = cos(radians(angle)), sin(radians(angle))
        i = "xyz".index(axis)
        j, k = (i + 1) % 3, (i + 2) % 3
        r = np.eye(3)
        r[j, j], r[j, k], r[k, j], r[k, k] = c, -s, s, c
        return cls(r, at)

    def point(self, xyz):
        local = np.asarray(xyz, dtype=float)
        if local.shape != (3,) or not np.isfinite(local).all():
            raise ValueError("Give the point finite XYZ coordinates.")
        if self.rotation is not None:
            local = self.rotation @ local
        return tuple((local + self.at).tolist())

    def carry(self, parts):
        """Place each child without changing its local mesh or its source pose."""
        for part in parts:
            rotation = rotation_rows(part.rotation)
            if self.rotation is not None:
                rotation = (
                    self.rotation
                    if rotation is None
                    else rotation_rows(np.asarray(self.rotation) @ rotation)
                )
            at = part.at if self.rotation is None and not any(self.at) else self.point(part.at)
            yield replace(part, at=at, rotation=rotation)


def grid(name, finish, rows, *, row_first, flip=False, repeats=(1, 1), smooth_seams=False):
    """Split each quad along its top-left to bottom-right diagonal.

    With row_first the first edge advances one row, otherwise one column.
    A smooth seam matches tangents while keeping distinct UV endpoints.
    """
    problem = f"{name} needs a rectangular grid of finite XYZ points, at least two rows and columns."
    try:
        points = np.array(rows, float)
    except (TypeError, ValueError) as exc:
        raise ValueError(problem) from exc
    if points.ndim != 3 or points.shape[2] != 3 or min(points.shape[:2]) < 2 or not np.isfinite(points).all():
        raise ValueError(problem)
    h, w, _ = points.shape
    down, across = np.gradient(points, axis=(0, 1))
    if smooth_seams:
        if np.allclose(points[0], points[-1]):
            down[0] = down[-1] = points[1] - points[-2]
        if np.allclose(points[:, 0], points[:, -1]):
            across[:, 0] = across[:, -1] = points[:, 1] - points[:, -2]
    normals = np.cross(down, across) if row_first else np.cross(across, down)
    length = np.linalg.norm(normals, axis=-1, keepdims=True)
    if np.any(length == 0):
        raise ValueError(f"{name} has no grid normal. Separate coincident or collinear samples.")
    normals /= length
    first, second = (w, 1) if row_first else (1, w)
    starts = np.arange(h * w).reshape(h, w)[:-1, :-1].reshape(-1, 1)
    faces = (starts + [0, first, w + 1, 0, w + 1, second]).reshape(-1, 3)
    if flip:
        normals, faces = -normals, faces[:, ::-1]
    uv = np.stack(np.meshgrid(np.linspace(0, repeats[0], w), np.linspace(0, repeats[1], h)), axis=-1)
    return Part(
        name, finish, points.reshape(-1, 3), normals.reshape(-1, 3), uv.reshape(-1, 2), faces, (0, 0, 0)
    )


# Below this fraction of a unit vector, projection can lose half the
# precision of a double. Do not turn its residue into a seam.
_MIN_SIDE = np.sqrt(np.finfo(float).eps)


def path_tangents(name, path):
    """Centre a tangent at each station. Check spans before averaging."""
    if np.ndim(path) != 2 or np.shape(path)[1] != 3 or len(path) < 2:
        raise ValueError(f"{name} needs at least two XYZ stations. Check the path.")
    bad = np.flatnonzero(~np.isfinite(path).all(axis=1))
    if bad.size:
        raise ValueError(f"{name} station {bad[0]} needs finite coordinates. Check the path.")
    spans = np.diff(path, axis=0)
    lengths = np.linalg.norm(spans, axis=1)
    bad = np.flatnonzero((lengths == 0) | ~np.isfinite(lengths))
    if bad.size:
        raise ValueError(f"{name} station {bad[0] + 1} has no usable span. Separate the points.")
    directions = spans / lengths[:, None]
    back = np.flatnonzero(np.linalg.norm(directions[:-1] + directions[1:], axis=1) <= _MIN_SIDE)
    if back.size:
        raise ValueError(f"{name} reverses at station {back[0] + 1}. Split the run or round the bend.")
    tangent = np.gradient(path, axis=0)
    return tangent / np.linalg.norm(tangent, axis=1, keepdims=True)


def section_sides(name, tangents, start):
    """Carry a seam across successive planes given their unit tangents."""
    if len(tangents) < 2:
        raise ValueError(f"{name} needs at least two stations. Extend the run.")
    side = np.asarray(start, float)
    length = np.linalg.norm(side)
    if side.shape != (3,) or not np.isfinite(length) or length == 0:
        raise ValueError(f"{name} station 0 needs a finite nonzero start direction.")
    side = side / length
    result = np.empty((len(tangents), 3))
    for i, tangent in enumerate(tangents):
        axis = np.asarray(tangent, float)
        if axis.shape != (3,) or not abs(axis.dot(axis) - 1) <= 1e-12:
            raise ValueError(f"{name} station {i} needs a unit tangent. Check the bend.")
        if i and np.linalg.norm(axis + tangents[i - 1]) <= _MIN_SIDE:
            raise ValueError(f"{name} reverses at station {i}. Split the run.")
        side = side - side.dot(axis) * axis
        length = np.linalg.norm(side)
        if length <= _MIN_SIDE:
            raise ValueError(f"{name} loses its seam at station {i}. Change start or subdivide the bend.")
        side /= length
        # A small projection magnifies residual error in a nearly parallel tangent.
        if abs(side.dot(axis)) > 1e-12:
            side -= side.dot(axis) * axis
            side /= np.linalg.norm(side)
        result[i] = side
    return result


def spar(name, finish, path, radius, end=None, sides=8, *, start=None):
    """Taper round stock. Supply a starting seam for a run turning past its fixed guide."""
    if not isinstance(sides, (int, np.integer)) or sides < 3:
        raise ValueError(f"{name} needs at least three sides around each station.")
    if end is None:
        end = radius
    if not all(isfinite(r) and r > 0 for r in (radius, end)):
        raise ValueError(f"{name} needs a finite positive radius at each end.")
    path = np.asarray(path, float)
    along = path_tangents(name, path)
    if start is None:
        # Keep a fixed reference along the entire run when no starting seam is given.
        ref = np.eye(3)[np.argmin(abs(along[0]))]
        across = np.cross(along, ref)
        length = np.linalg.norm(across, axis=1)
        bad = length <= _MIN_SIDE
        bad[1:] |= (across[1:] * across[:-1]).sum(axis=1) <= 0
        if bad.any():
            raise ValueError(f"{name} loses its guide at station {bad.argmax()}. Supply a start direction.")
        across /= length[:, None]
    else:
        across = section_sides(name, along, start)
    up = np.cross(along, across)
    angles = np.linspace(0, tau, sides + 1)[None, :, None]
    normals = across[:, None] * np.cos(angles) + up[:, None] * np.sin(angles)
    widths = np.linspace(radius, end, len(path))
    rings = path[:, None] + normals * widths[:, None, None]
    body = grid(name, finish, rings, row_first=False, repeats=(1, 2))
    body.normals = normals.reshape(-1, 3)
    # A seam can stay upright while the inside of a tight elbow turns inside out.
    a, b, c = body.points[body.faces].transpose(1, 0, 2)
    outward = body.normals[body.faces].sum(axis=1)
    folded = (np.cross(b - a, c - a) * outward).sum(axis=1) <= 0
    if folded.any():
        station = 1 + folded.argmax() // (2 * sides)
        raise ValueError(f"{name} folds into station {station}. Round the bend or reduce the radius.")
    # Triangulate each flat end separately from the smooth sides.
    for index, sign in [(0, -1), (-1, 1)]:
        first = len(body.points)
        cap = first + np.arange(1, sides - 1)
        faces = np.stack((np.full_like(cap, first), cap, cap + 1), axis=1)[:, ::sign]
        body.faces = np.vstack((body.faces, faces))
        body.points = np.vstack((body.points, rings[index, :sides]))
        body.normals = np.vstack((body.normals, np.tile(sign * along[index], (sides, 1))))
        a = angles.ravel()[:sides]
        body.uv = np.vstack((body.uv, np.stack((np.cos(a), np.sin(a)), axis=1)))
    return body


def roundpath(pts, d, n=5):
    # Quadratic corners stop short of the midpoint of either incident edge.
    out = []
    for i, (x, y) in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        m = dist((x, y), a)
        l = dist((x, y), b)
        r = min(d, m * 0.48, l * 0.48)
        for j in range(n + 1):
            t = j / n
            out.append(
                (
                    x + (a[0] - x) * r / m * (1 - t) ** 2 + (b[0] - x) * r / l * t * t,
                    y + (a[1] - y) * r / m * (1 - t) ** 2 + (b[1] - y) * r / l * t * t,
                )
            )
    return out


def rect(x, y, w, h, fillet=0):
    v = [(x + i * w / 2, y + j * h / 2) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
    return roundpath(v, fillet) if fillet else v


def area(v):
    return sum(a * d - b * c for (a, b), (c, d) in zip(v, v[1:] + v[:1])) * 0.5


def offset(v):
    # Outward corner vectors for a unit parallel offset on each edge.
    out = []
    for i, (x, y) in enumerate(v):
        a, b = v[i - 1], v[(i + 1) % len(v)]
        m, l = dist((x, y), a), dist((x, y), b)
        u, w = (x - a[0]) / m, (y - a[1]) / m
        q, r = (b[0] - x) / l, (b[1] - y) / l
        f = 1 + u * q + w * r
        out.append(((w + r) / f, -(u + q) / f))
    return out


def inset(v, w):
    return [(x - a * w, y - b * w) for (x, y), (a, b) in zip(v, offset(v))]


def make_part(name, finish, v, n, tex, faces, pos, axis="z", yaw=0):
    points = np.array(v, float)
    normals = np.array(n, float)
    if axis == "down":
        points = points[:, [0, 2, 1]] * [1, -1, 1]
        normals = normals[:, [0, 2, 1]] * [1, -1, 1]
    elif axis == "x":
        points = points[:, [2, 0, 1]]
        normals = normals[:, [2, 0, 1]]
    elif axis != "z":
        raise ValueError(f"Unknown turning axis {axis}")
    if yaw:
        a = radians(yaw)
        rotation = np.array([[cos(a), sin(a), 0], [-sin(a), cos(a), 0], [0, 0, 1]])
        points = points @ rotation
        normals = normals @ rotation
    return Part(name, finish, points, normals, np.array(tex, float), np.array(faces), pos)


def _mathutils(subject):
    """Keep ordinary Python usable until an operation needs Blender."""
    try:
        import mathutils
    except ImportError as exc:
        raise RuntimeError(
            f"{subject} needs Blender's mathutils. Run python -m via.craft drawing.py output."
        ) from exc
    return mathutils


def plate(name, finish, path, lo, hi, b=0.3, holes=(), pos=(0, 0, 0), uv=None, yaw=0, steps=2, *, reverse_uv=False):
    """Bevel a closed XY contour with optional holes and extrude along Z.

    With a custom uv(x, y), reserve a narrow strip along the lower UV edge
    for returns and the back. Set reverse_uv to map both faces with uv.
    """
    tools = _mathutils(name)

    # Explicit rolled edge profiles. The cap is triangulated after cutting.
    if not 0 < b < (hi - lo) * 0.5:
        raise ValueError(f"{name} needs a bevel smaller than half its thickness")
    paths = [
        list(v) if (area(v) > 0) == (i == 0) else list(reversed(v)) for i, v in enumerate([path, *holes])
    ]
    v = []
    n = []
    tex = []
    faces = []

    def vertex(pt, no, st):
        v.append(pt)
        n.append(no)
        tex.append(st)
        return len(v) - 1

    loops = []
    xy = []
    for loop in paths:
        ring = inset(loop, b)
        loops.append(list(range(len(xy), len(xy) + len(loop))))
        xy.extend(tools.Vector(x) for x in ring)
    verts, _, fs, _, _, orig = tools.geometry.delaunay_2d_cdt(
        xy, [], [i if j == 0 else i[::-1] for j, i in enumerate(loops)], 1, 1e-6, True
    )
    if len(verts) != len(xy):
        raise ValueError(f"{name} offset crossed an edge. Widen the cut or reduce its bevel.")
    for s, z in [(1, hi), (-1, lo)]:
        start = len(v)
        for x, y in verts:
            vertex(
                (x, y, z),
                (0, 0, s),
                uv(x, y)
                if uv and (s > 0 or reverse_uv)
                else ((0.5 + x / 480, 0.024 + y / 18000) if uv else (x / 42, y / 42)),
            )
        for face, owner in zip(fs, orig):
            if len(owner) == 1 and owner[0] == 0:
                a, c, d = [start + i for i in face]
                faces.append([a, c, d] if s == 1 else [d, c, a])
    for loop in paths:
        off = offset(loop)
        L = len(loop)
        us = [0]
        for p, q in zip(loop, loop[1:] + loop[:1]):
            us.append(us[-1] + dist(p, q) / 42)
        prev = None
        for s in [-1, 1]:
            for i in range(steps + 1):
                a = pi / 2 * ((steps - i if s < 0 else i) / steps)
                z = (hi - b if s > 0 else lo + b) + s * sin(a) * b
                t = b * (1 - cos(a))
                row = []
                for j, (x, y) in enumerate(loop + [loop[0]]):
                    u, w = off[j % L]
                    h = hypot(u, w)
                    # Keep the face image off returns and rolled edges.
                    coord = (
                        (0.25 + us[j] * 0.018, 0.011 + 0.018 * (z - lo) / (hi - lo))
                        if uv
                        else (us[j], z / 42)
                    )
                    row.append(
                        vertex((x - u * t, y - w * t, z), (cos(a) * u / h, cos(a) * w / h, s * sin(a)), coord)
                    )
                if prev is not None and abs(z - v[prev[0]][2]) > 1e-7:
                    for j in range(L):
                        faces.extend(((prev[j], prev[j + 1], row[j + 1]), (prev[j], row[j + 1], row[j])))
                prev = row
    return make_part(name, finish, v, n, tex, faces, pos, yaw=yaw)


def turn(name, finish, pos, profile, axis="z", steps=64, *, repeat=(1, 1), smooth=False, yaw=0):
    """Revolve a list of (distance along axis, radius) stations."""
    Vector = _mathutils(name).Vector

    v, n, tex, f = [], [], [], []
    zmin = min(a for a, r in profile)
    length = max(a for a, r in profile) - zmin
    for (a, r), (c, t) in itertools.pairwise(profile):
        start = len(v)
        for i in range(steps + 1):
            theta = tau * i / steps
            x, y = cos(theta), sin(theta)
            normal = Vector((x * (c - a), y * (c - a), r - t)).normalized()
            for z, h in [(a, r), (c, t)]:
                v.append((x * h, y * h, z))
                n.append(tuple(normal))
                if a == c:
                    tex.append((x * h / 34 + 0.5, y * h / 34 + 0.5))
                else:
                    tex.append((i / steps * repeat[0], (z - zmin) / length * repeat[1]))
            if i:
                last = start + (i - 1) * 2
                if r:
                    f.append((last, last + 2, last + 3))
                if t:
                    f.append((last, last + 3, last + 1))
    # Smooth shallow changes between strips while keeping shoulders sharp.
    if smooth:
        stride = 2 * (steps + 1)
        for j in range(1, len(profile) - 1):
            for i in range(steps + 1):
                a = j * stride + i * 2
                b = a - stride + 1
                p, q = Vector(n[a]), Vector(n[b])
                if p.dot(q) > 0.886:
                    n[a] = n[b] = tuple((p + q).normalized())
    return make_part(name, finish, v, n, tex, f, pos, axis, yaw)


def disk(name, finish, pos, lo, hi, r, b=0.28, axis="z", steps=48, **kw):
    b = min(b, (hi - lo) * 0.43, r * 0.42)
    return turn(
        name,
        finish,
        pos,
        [
            (lo, 0),
            (lo, r - b),
            (lo + b * 0.29, r - b * 0.29),
            (lo + b, r),
            (hi - b, r),
            (hi - b * 0.29, r - b * 0.29),
            (hi, r - b),
            (hi, 0),
        ],
        axis,
        steps,
        **kw,
    )


def pipe(name, finish, pos, lo, hi, r, w, b=0.2, axis="z", steps=64, **kw):
    b = min(w * 0.38, b, (hi - lo) * 0.41)
    return turn(
        name,
        finish,
        pos,
        [
            (lo, r - w + b),
            (lo, r - b),
            (lo + b, r),
            (hi - b, r),
            (hi, r - b),
            (hi, r - w + b),
            (hi - b, r - w),
            (lo + b, r - w),
            (lo, r - w + b),
        ],
        axis,
        steps,
        **kw,
    )
