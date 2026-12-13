"""Build an original harbour city from the coast, street grid and downtown centre."""

import argparse
import math
import sys
from random import Random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(ROOT / folder)
    for folder in (
        "lib",
        "examples/masonry/garden",
        "examples/sunspire",
        "examples/showreel/short",
    )
]
import garden
import scenery
import architecture
from worlds import VIA, compile_world, run
import avenues
import curb
import midtown
import towers
import causeway
import strand

# Road centres. One 110 m frontage plus the 22 m crossing at the end.
EAST = range(-1122, 1123, 132)
NORTH = range(0, 1321, 132)
CARS = (*avenues.PAINTS, "ink", "silver")
STREET = {"road", "junction", "palm", "light", *CARS}


def make_asset(name):
    mesh = garden.Mesh()
    if name in towers.TOWERS:
        towers.make(name, mesh)
    elif name in midtown.MIDTOWN:
        midtown.make(name, mesh)
    elif name in ("rescue", "parasols"):
        strand.make(name, mesh)
    elif name == "beach_palm":
        avenues.make("palm", mesh)
    elif name == "stop":
        avenues.make("road", mesh)
        curb.dress(mesh)
    elif name in STREET:
        lift = 0.18 if name in ("light", "palm") else 0.03 if name in CARS else 0

        class Raised:
            def face(self, rgb, points):
                mesh.face(rgb, [(x, y, z + lift) for x, y, z in points])

        avenues.make(name, Raised())
    elif name == "bridge":
        local = garden.Mesh()
        causeway.build(local)
        mesh.append(local, offset=(0, 0, -18))
    elif name == "block":
        architecture.Facade(mesh).box((0.42, 0.377, 0.329), 0, 0, 0.005, 110, 110, 0.175)
    elif name == "park":
        architecture.Facade(mesh).box((0.115, 0.225, 0.065), 0, 0, 0.005, 110, 110, 0.175)
    else:
        scenery.make(name, mesh)
    return mesh


def prepare(out):
    lib = out / "lib/boulevard"
    lib.mkdir(parents=True)
    (lib / "kinds.toml").write_bytes((HERE / "kinds.toml").read_bytes())
    kit = """[defaults]
front = "-z"
up = "+y"
pivot = "origin"
solidity = "none"
[material.slate]
colour = [0.23,0.22,0.19]
[material.sand]
colour = [0.71,0.52,0.29]
[material.chaparral]
colour = [0.20,0.205,0.086]
[material.lagoon]
colour = [0.008,0.19,0.24]
[material.tarmac]
colour = [0.066,0.069,0.074]
"""
    for name in sorted(
        {
            *towers.TOWERS,
            *midtown.MIDTOWN,
            *STREET,
            "rescue",
            "parasols",
            "beach_palm",
            "bridge",
            "block",
            "park",
            "stop",
            "pine",
            "skiff",
        }
    ):
        make_asset(name).write(out / f"{name}.glb", double_sided=True)
        kit += f'\n[asset.{name}]\nfile = "{name}.glb"\ncollision = "none"\n'
        if name == "bridge":
            kit += f"footprint = {causeway.footprint()}\n"
    (out / "pack.toml").write_text(kit, encoding="utf-8")


def roads(put, rng, rows):
    # Let Via node the through streets and enumerate the faces within the waterfront.
    for axis, lines in enumerate((EAST, NORTH)):
        for i, coord in enumerate(lines[1:-1]):
            path = (
                [[coord, NORTH[0]], [coord, NORTH[-1]]]
                if not axis
                else [[EAST[0], coord], [EAST[-1], coord]]
            )
            rows.append(f'\n[feature.grid_{axis}_{i}]\nkind = "boulevard"\npath = {path}\n')
    seen = set()
    for x in EAST:
        for y in NORTH:
            put("junction", x, y)
            for i in (0, 1):
                if y == NORTH[-1] if i else x == EAST[-1]:
                    continue
                a, b = x + 66 * (1 - i), y + 66 * i
                # Reuse the same kerbs, lighting and parked traffic in a local frame.
                pattern = rng.randrange(16) if a != 0 else 16
                group = f"avenue_{pattern}"
                rows.append(
                    f'\n[instance.segment_{len(rows)}]\nset = "{group}"\nat = [{a}, {b}]\nface = {-90 * i}\n'
                )
                if group in seen:
                    continue
                seen.add(group)

                def roadside(name, u, v, turn=0, scale=1):
                    put(name, u, v, turn, scale, group=group)

                roadside("stop" if pattern in (0, 3, 5, 9, 12, 15) else "road", 0, 0)
                for side in (-1, 1):
                    for u in (-46, -10, 26):
                        if pattern != 16 or abs(u) > 16:
                            roadside("palm", u, side * 9.3, rng.randrange(360), rng.uniform(0.78, 1.37))
                    for u in (-31, 43):
                        roadside("light", u, side * 9.2, 0 if side > 0 else 180)
                    for u in (-39, -18, 3, 24, 45):
                        if rng.random() < 0.64:
                            roadside(
                                rng.choice(CARS),
                                u + rng.uniform(-5, 5),
                                side * rng.choice((2, 5.8)),
                                180 if side > 0 else 0,
                            )


def blocks(put, rng, centre):
    # Reserve a strip for the upper deck and sight lines at its lower crossings.
    landmarks = {(0, 0): "beacon", (-168, -36): "sail", (168, 96): "shoal"}
    for x in EAST[:-1]:
        for y in NORTH[:-1]:
            cx, cy = x + 66, y + 66
            distance = math.hypot(cx - centre[0], cy - centre[1])
            park = cx == 0 or (distance > 280 and rng.random() < 0.075)
            put("park" if park else "block", cx, cy)
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    a, b = cx + i * 36, cy + j * 36
                    if park:
                        if cx or i:
                            for _ in range(4):
                                put(
                                    "pine",
                                    a + rng.uniform(-12, 12),
                                    b + rng.uniform(-12, 12),
                                    rng.randrange(360),
                                    rng.uniform(1, 2.3),
                                )
                        continue
                    face = -90 * i if i and j == 0 else 180 if j > 0 else 0
                    r = math.hypot(a - centre[0], b - centre[1])
                    lot = (a - centre[0], b - centre[1])
                    if lot in landmarks:
                        put(landmarks[lot], a, b, face)
                    elif r < 380 and rng.random() < 0.63 * (1 - r / 410):
                        tower = rng.choice(("pier", "tide", "bronze", "reefs", "dunes", "quay"))
                        if tower == "bronze" and not (j == 0 and i == 1):
                            tower = ("palms", "quay", "offices", "reefs")[(cx // 132 + cy // 132) % 4]
                        put(tower, a, b, face, rng.uniform(0.77, 0.99))
                    elif (i or j) and rng.random() < 0.91:
                        pool = (
                            ("pearl", "palms", "offices", "terraces", "foundry")
                            if r < 340
                            else (
                                ("casitas", "motorcourt", "arcade", "foundry", "terraces")
                                if r > 720
                                else tuple(midtown.MIDTOWN)
                            )
                        )
                        put(rng.choice(pool), a, b, face, rng.uniform(0.86, 1.08))
                    else:
                        for u in (-9, 8):
                            put("pine", a + u, b + u, rng.randrange(360), rng.uniform(1.1, 2.05))


def layout(centre):
    rows = []

    def put(name, x, y, face=0, scale=1, surface=None, group=None):
        kind = f"set.{group}.item" if group else "instance"
        rows.append(
            f'\n[{kind}.{name}_{len(rows)}]\nasset = "{name}"\nat = [{x:.3f}, {y:.3f}]\nface = {face % 360:.3f}\nscale = {scale:.3f}\n'
        )
        if surface:
            rows[-1] += f'surface = "{surface}"\n'

    roads(put, Random(7), rows)
    blocks(put, Random(19), centre)
    rng = Random(304)
    for x in range(-1120, 1120, 11):
        if abs(x) > 18:
            put("beach_palm", x, -23 + rng.uniform(-4, 4), rng.randrange(360), rng.uniform(0.91, 1.34))
    for _ in range(32):
        x = rng.choice((-1, 1)) * rng.uniform(85, 790)
        put(
            "skiff",
            x,
            rng.uniform(-515 if x > 0 else -375, -164),
            rng.randrange(360),
            rng.uniform(1.2, 3.3),
            "tide.top",
        )
    # Leave the bridge underpass and paths from the watch huts to the water free.
    beach = Random(48)
    for side in (-1, 1):
        for x in range(66, 840, 132):
            put("rescue", side * x, -46, beach.uniform(-9, 9))
            for row, y in enumerate((-39, -57)):
                for dx in (26, 49, 72, 95):
                    if beach.random() < 0.76:
                        put(
                            "parasols",
                            side * (x + dx + row * 4),
                            y + beach.uniform(-1, 1),
                            beach.uniform(-12, 12),
                            beach.uniform(0.84, 1.04),
                        )
    rows.append(f'\n[feature.skyway]\nkind = "expressway"\npath = {causeway.path()}\n')
    put("bridge", 0, 0, surface="skyway.deck")
    causeway.traffic(put, CARS)
    return "".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--downtown",
        type=int,
        default=2,
        choices=[-5, -4, -3, -2, 2, 3, 4, 5],
        help="Block column of the tallest tower",
    )
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    prepare(out)
    source = (HERE / "coast.toml").read_text(encoding="utf-8")
    (out / "world.toml").write_text(source + layout((132 * args.downtown, 462)), encoding="utf-8")
    run(VIA, "pack", "check", out / "pack.toml")
    compile_world(out, "city")


if __name__ == "__main__":
    main()
