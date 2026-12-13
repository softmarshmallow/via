"""Prepare the Sunspire pack and its tree, rock and building placements."""

import math
import sys
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "lib"), str(ROOT / "examples/masonry/garden")]
sys.path.insert(0, str(ROOT / "examples/showreel/short"))
from worlds import build_pair
import garden
import architecture
import scenery


def arch(mesh):
    """One 10 m bay. The pivot follows the deck, 8 m above water."""
    wall = architecture.Facade(mesh)
    stone = (0.58, 0.41, 0.255)
    cap = (0.93, 0.78, 0.51)

    def arc(t, radius):
        return radius * math.cos(t), -5.55 + radius * math.sin(t)

    for i in range(24):
        a, b = i * math.pi / 24, (i + 1) * math.pi / 24
        left, right = arc(b, 4), arc(a, 4)
        wall.panel(stone, -1.94, [left, right, (right[0], -0.18), (left[0], -0.18)], 3.88)
        for y in (-2.06, 1.93):
            tone = tuple(c * (0.83 + 0.04 * (i % 4)) for c in cap)
            wall.panel(
                tone,
                y,
                [arc(b - 0.005, 4), arc(a + 0.005, 4), arc(a + 0.005, 4.59), arc(b - 0.005, 4.59)],
                0.13,
            )
    for side in (-1, 1):
        wall.box(stone, side * 4.5, 0, -13.4, 1, 3.88, 13.22)
        wall.box(cap, side * 4.45, 0, -5.83, 1.1, 4.25, 0.28)
        wall.box(stone, side * 4.37, 0, -10, 1.26, 4.5, 3.28)
        wall.box(cap, side * 4.32, 0, -6.72, 1.36, 4.68, 0.22)
        y = side * 1.88
        wall.box(stone, 0, y, 0, 10, 0.28, 0.68)
        for x in range(10):
            wall.box(cap, x - 4.5, y, 0.68, 0.98, 0.38, 0.12)
        wall.box(cap, 4.65, y, 0, 0.7, 0.63, 1.05)
    wall.box(cap, 0, 0, -0.19, 10, 4.25, 0.22)


def terrace(mesh):
    """The retaining walls and the straight flight up to the church."""
    f = architecture.Facade(mesh)
    cream = (0.85, 0.70, 0.48)
    for side in (-1, 1):
        f.box(cream, side * 6.45, -9.5, -5.1, 9.9, 1.2, 5.12)
        f.box(cream, side * 11.5, 0, -5.1, 1.1, 19.8, 5.14)
        f.box(cream, side * 6.45, -9.5, 0, 9.9, 0.52, 0.62)
        for i in range(10):
            f.box((0.98, 0.87, 0.63), side * (i + 2), -9.5, 0.62, 0.98, 0.65, 0.18)
    for n in range(25):
        f.box(cream, 0, -9.05 - n * 0.32, -5, 3.05, 0.32, (25 - n) * 0.20)


def landing(mesh):
    """Sea stairs and a low jetty at the foot of the bell tower."""
    f = architecture.Facade(mesh)
    cap = (0.78, 0.64, 0.45)
    f.box(cap, 0, -3.1, -9, 4.5, 6.2, 9.03)
    for side in (-1, 1):
        f.box(cap, 2 * side, -3.12, 0, 0.4, 6, 0.72)
        for n in range(4):
            f.box((0.94, 0.85, 0.63), 2 * side, -0.87 - 1.5 * n, 0.72, 0.52, 1.48, 0.15)
    for i in range(36):
        f.box(
            tuple(v * (1 - 0.04 * (i % 3)) for v in cap),
            0,
            -6.35 - i * 0.30,
            -9,
            3.65,
            0.30,
            8.8 - i * 0.20,
        )
    for i in range(23):
        f.box((0.34, 0.172, 0.072), 0, -17.1 - i * 0.25, -7.41, 3.4, 0.237, 0.19)
    for x in (-1.45, 1.45):
        for y in (-17.6, -19.8, -22):
            f.box((0.176, 0.08, 0.038), x, y, -10, 0.22, 0.22, 3.48)
            f.box(cap, x, y, -6.7, 0.24, 0.24, 0.09)


def placements():
    rows = []

    def place(asset, x, y, face=0, scale=1, port=False, afloat=False):
        group = "set.port.item" if port else "instance"
        rows.append(
            f'\n[{group}.{asset}_{len(rows)}]\nasset = "{asset}"\nat = [{x:.3f}, {y:.3f}]\n'
            f"face = {face % 360}\nscale = {scale:.3f}\n"
        )
        if afloat:
            rows[-1] += 'surface = "tide.top"\n'

    place("terrace", 15, 6)
    place("landing", 15, -11)
    place("church", 15, 6)
    place("bell", 7.6, 1)
    for i, name in enumerate(("ochre", "rose", "cream", "teal")):
        place(name, (-2, 6, 24, 32)[i], (-12, -11, -12, -11)[i], (-9, 4, -6, 8)[i])
        place(name, 32, -3 + 6.7 * i, 90)
    place("cream", -4, 7, -12)
    place("rose", -4, 14, 65)
    for x, y, s in [
        (-6, -6.9, 1.23),
        (-8, 9, 1.1),
        (26, 14, 1.14),
        (35, 1, 1.18),
        (1, 13, 1.28),
        (8, 10, 1.3),
        (23, 11, 1.4),
        (29, -14, 0.85),
        (36, 9, 1.2),
        (11, -13, 1.05),
        (20, -15, 0.89),
    ]:
        place("pine", x, y, int(x * 35), s)
    for x, y, s in [
        (5.5, 7, 1.2),
        (10, -1, 0.8),
        (21, 0, 1.08),
        (23, 1, 1.43),
        (24, 4, 1.24),
        (2, 3, 1.46),
        (-6, -10, 1.06),
        (20, -10, 0.86),
        (35, -6, 1.2),
        (1, -13, 0.93),
        (28, 4, 1.3),
        (3, 14, 1.6),
    ]:
        place("cypress", x, y, int(y * 30), s)
    for x, y in [
        (-4, -15),
        (8, -14),
        (13, -13),
        (18, -12),
        (-4, 0),
        (-5, -7),
        (4, -14),
        (34, -13),
        (21, -13),
        (25, -15),
        (30, -14),
        (-5, 3),
        (9, -5),
        (23, -5),
        (10, 1),
        (22, -2),
    ]:
        place("bougainvillea", x, y)

    for name, x, y, face in [
        ("ochre", -7, -6, -20),
        ("teal", -11, 1, -65),
        ("cream", -5, 8, -16),
        ("pine", -4, -10, 11),
        ("pine", -9, 8, 45),
        ("pine", -12, -5, 20),
        ("cypress", -10, -8, 32),
        ("cypress", -1, -5, 18),
        ("bougainvillea", -11, -3, 17),
        ("cypress", -3, 4, 37),
        ("cypress", -13, -4, 20),
        ("bougainvillea", -7, -9, 14),
    ]:
        place(name, x, y, face, port=True)

    rng = Random(311)
    for x, y in (
        [(-11, i) for i in range(-11, 14, 2) if abs(i) > 8]
        + [(i, -19) for i in range(-4, 34, 2) if abs(i - 15) > 4]
        + [(39, i) for i in range(-11, 14, 2)]
    ):
        place(
            "rock",
            x + rng.uniform(-1, 1),
            y + rng.uniform(-1, 1),
            rng.randrange(360),
            rng.uniform(0.8, 1.6),
        )
    for x, y in [(-7, -17), (-10, -14), (36, -15), (38, -14), (35, -17), (32, -19), (8, -19)]:
        place("rock", x, y, rng.randrange(360), 1.8)
    for i in range(13):
        t = math.pi / 2 + i * math.pi / 12
        place("rock", 18 * math.cos(t), 18 * math.sin(t), rng.randrange(360), 1.5, True)
    # A lower run of broken rock marks the waterline below the cliffs.
    for x, y in [
        (-14, -10),
        (-10, -17),
        (-6, -20),
        (2, -21),
        (10, -21.6),
        (23, -22),
        (35, -18),
        (39, -13),
        (42, 7),
        (-13, 12),
    ]:
        for scale in (1.0, 0.46, 0.27):
            place(
                "rock",
                x + rng.uniform(-3, 3),
                y - rng.uniform(0, 2),
                rng.randrange(360),
                scale,
                afloat=True,
            )
    return "".join(rows)


def prepare(out):
    kit = """[defaults]
front = "-z"
up = "+y"
pivot = "origin"
solidity = "none"

[material.turquoise]
colour = [0.015, 0.34, 0.41]
[material.grass]
colour = [0.24, 0.41, 0.105]
[material.limestone]
colour = [0.56, 0.423, 0.291]
[material.paving]
colour = [0.79, 0.655, 0.46]
"""
    models = {"arch": arch, "terrace": terrace, "landing": landing}
    for name in (
        "ochre",
        "teal",
        "cream",
        "rose",
        "bell",
        "church",
        "pine",
        "cypress",
        "bougainvillea",
        "rock",
        "skiff",
        *models,
    ):
        mesh = garden.Mesh()
        if name in models:
            models[name](mesh)
        elif name in ("pine", "cypress", "bougainvillea", "rock", "skiff"):
            scenery.make(name, mesh)
        else:
            architecture.make(name, mesh)
        mesh.write(out / f"{name}.glb", double_sided=True)
        kit += f'\n[asset.{name}]\nfile = "{name}.glb"\ncollision = "none"\n'
    (out / "pack.toml").write_text(kit, encoding="utf-8")
    lagoon = out / "lib/lagoon"
    lagoon.mkdir(parents=True)
    (lagoon / "kinds.toml").write_text(
        '[kind.sea]\nrequires = ["level"]\n\n[kind.sea.surface.top]\n'
        'base = "= level"\nmaterial = "turquoise"\n',
        encoding="utf-8",
    )
    source = Path(__file__).with_name("islands.toml").read_text(encoding="utf-8")
    (out / "world.toml").write_text(source + placements(), encoding="utf-8")


if __name__ == "__main__":
    build_pair(__doc__, prepare, "wide")
