"""Rush. Form an oval basket from alternating courses and a wrapped bow."""

import argparse
import sys
from dataclasses import dataclass
from math import ceil, cos, pi, sin, tau
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, probe, tree
from shapes import disk, make_part, plate, rect

STAKES = 32
TOP = 108
SOCKET = 124
HINGE = 97
REST_LIFT = 103


@dataclass(frozen=True)
class Detail:
    name: str
    hoop: int
    cane: int
    strand: int
    bevel: int


LEVELS = (Detail("close", 100, 24, 8, 3), Detail("play", 56, 12, 6, 2), Detail("far", 32, 8, 6, 1))


def sweep(name, finish, path, guide, width, thickness, steps, sides, repeat=1, end_scale=1):
    """Sweep an oval section along a curve. Width and thickness are half sizes in mm."""
    points, normals, uv, faces = [], [], [], []
    for i in range(steps + 1):
        t = i / steps
        centre = np.asarray(path(t))
        along = np.subtract(path(t + 0.0001), path(t - 0.0001))
        across = np.cross(along, guide(t))
        if not np.linalg.norm(across):
            raise ValueError(f"{name} needs a guide across the curve at station {i}.")
        along /= np.linalg.norm(along)
        across /= np.linalg.norm(across)
        face = np.cross(across, along)
        scale = end_scale if i in (0, steps) else 1
        for j in range(sides + 1):
            angle = tau * j / sides
            x, y = cos(angle), sin(angle)
            points.append(centre + face * (thickness * scale * x) + across * (width * scale * y))
            normal = face * (x / thickness) + across * (y / width)
            normals.append(normal / np.linalg.norm(normal))
            uv.append((t * repeat, j / sides))
            if i and j:
                k = len(points) - 1
                faces.extend([(k - sides - 2, k - sides - 1, k), (k - sides - 2, k, k - 1)])
    return make_part(name, finish, points, normals, uv, faces, (0, 0, 0))


def radial(t):
    return cos(t * tau), 0, sin(t * tau)


def mould(t, y, narrow, offset=0):
    # Pin the rim. Pull the bottom inward on both axes for the deep flare.
    inset = (1 - y / TOP) * (22 if narrow else 0)
    return (
        (94 + y * 0.25 - inset + offset) * cos(t * tau),
        y,
        (55 + y * 0.19 - 0.6 * inset + offset) * sin(t * tau),
    )


def height(row):
    return 12 + 8.55 * row


def weave(level, narrow):
    radius = mould(0, 0, narrow)[0] + 2
    foot = disk("base", "toast", (0, 0, 0), -9, 0, radius, 2.4, "down", level.hoop)
    foot.points[:, 2] *= 0.59
    foot.normals[:, 2] /= 0.59
    foot.normals /= np.linalg.norm(foot.normals, axis=1, keepdims=True)
    yield foot

    for stake in range(STAKES):
        angle = stake / STAKES
        yield sweep(
            f"stake{stake}",
            "toast",
            lambda t, angle=angle: mould(angle, 5 + (TOP - 5) * t, narrow),
            lambda t, angle=angle: radial(angle),
            3.6,
            1.3,
            1,
            level.strand,
            2,
        )

    # Each upright needs a vertex on the course, even in the distant copy.
    steps = ceil(level.hoop / STAKES) * STAKES
    for row in range(11):

        def course(t, row=row):
            offset = (-1) ** row * 3.7 * cos(tau * t * STAKES / 2)
            return mould(t, height(row), narrow, offset)

        colour = "jade" if row in (2, 8, 9) else "reed"
        yield sweep(f"row{row}", colour, course, radial, 4.15, 1.31, steps, level.strand, 16)
    for y, r, colour in [(7, 3, "toast"), (102, 2.7, "jade"), (TOP, 5.1, "toast")]:
        yield sweep(
            f"hoop{y}", colour, lambda t, y=y: mould(t, y, narrow), radial, r, r, level.hoop, level.cane, 16
        )


def handle(level, lift):
    def bow(t, rise=lift):
        return SOCKET * cos(pi * t), HINGE + rise * sin(pi * t), 0

    def up(t):
        return cos(pi * t), sin(pi * t), 0

    yield sweep("bow", "toast", bow, up, 7, 5, level.hoop // 2, level.cane, 12)
    close = level.name == "close"
    yield sweep(
        "wrap",
        "jade" if close else "stripe",
        lambda t: bow(0.37 + t * 0.26),
        lambda t: up(0.37 + t * 0.26),
        8.2,
        6.1,
        level.hoop // 4,
        level.cane,
        3 if close else 1,
        end_scale=0.78,
    )
    for side in (-1, 1):
        name = f"end{side}"
        yield plate(
            name,
            "jade",
            rect(0, 0, 13, 32, 4),
            -9,
            9,
            1.4,
            pos=(side * SOCKET, HINGE - 3, 0),
            steps=level.bevel,
        )
        yield disk(
            name + ".rivet", "honey", (side * (SOCKET + 2), HINGE - 4, 0), -6, 6, 5, 1, "x", level.cane
        )
    if close:
        for j in range(17):
            t = 0.38 + j * 0.015

            # Each binding rides its own station. Only the bow and wrap bend.
            rest = np.array(bow(t, REST_LIFT))

            def cord(q, t=t, rest=rest):
                return rest + np.array(up(t)) * (6.05 * cos(q * tau)) + (0, 0, 8.2 * sin(q * tau))

            loop = sweep(
                f"cord{j}",
                "reed",
                cord,
                lambda q, cord=cord, rest=rest: cord(q) - rest,
                0.75,
                0.75,
                level.cane,
                6,
            )
            yield loop.translated((0, bow(t)[1] - bow(t, REST_LIFT)[1], 0))


def check_fit(model, receipt, narrow):
    parts = dict(geometry(model, receipt))
    whole = tree(np.concatenate(list(parts.values())))
    for x in (-60, -30, 0, 30, 60):
        for y in (130, 144, 158):
            if whole.ray_cast((x, y, -100), (0, 0, 1))[0] is not None:
                raise ValueError(f"Blocked hand opening at ({x}, {y}) mm. Raise the bow.")

    # The carved bow is open at the ends. Check that it enters each socket.
    bow = tree(parts["bow"])
    for side in (-1, 1):
        socket = tree(parts[f"end{side}"])
        for direction in (-1, 1):
            start = (side * SOCKET, HINGE + 3, direction * 40)
            ray = (0, 0, -direction)
            cap = socket.ray_cast(start, ray)[0]
            end = bow.ray_cast(start, ray)[0]
            if cap is None or end is None or not 0 < direction * end.z < direction * cap.z:
                raise ValueError(f"Reseat the bow inside socket {side} at height {HINGE} mm.")

    stakes = [tree(parts[f"stake{k}"]) for k in range(STAKES)]
    gaps = []
    for j in range(1, 9):
        course = tree(parts[f"row{j}"])
        for k, stake in enumerate(stakes):
            centre = np.array(mould(k / STAKES, height(j), narrow))
            out = centre * (1, 0, 1)
            out /= np.linalg.norm(out)
            inner, outer = (stake, course) if (j + k) % 2 == 0 else (course, stake)
            crossing = probe(inner, outer, centre - out * 12, centre + out * 12)
            if crossing is None:
                raise ValueError(f"Missing crossing at row {j}, stake {k}. Check the mould.")
            gap = crossing.gap
            if gap < 0:
                raise ValueError(f"Row {j} crosses stake {k} by {-gap:.3f} mm. Align the course steps.")
            gaps.append(gap)
    print(f"{len(gaps)} crossings, minimum radial gap {min(gaps):.3f} mm")


def draw(folder, lift, narrow):
    mounts = {
        "foot": (0, 0, 0),
        "east": (SOCKET, HINGE, 0),
        "west": (-SOCKET, HINGE, 0),
        "grip": (0, HINGE + lift, 0),
    }
    copies = {}
    for level in LEVELS:
        parts = [*weave(level, narrow), *handle(level, lift)]
        model, receipt = encode(parts, mounts, level.name)
        check_fit(model, receipt, narrow)
        print(level.name, len(parts), "parts", receipt["sha256"])
        copies[level.name] = model, receipt
    write_pack(folder, "rush", copies)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--lift", type=int, choices=(REST_LIFT, 133), default=REST_LIFT)
    parser.add_argument("--narrow", action="store_true", help="pull in the foot and keep the rim fixed")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    draw(args.folder, args.lift, args.narrow)
