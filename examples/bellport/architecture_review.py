"""Check named construction interfaces in a prepared site. Units are metres in town.json."""

import json
import sys
from dataclasses import asdict
from math import cos, dist, radians, sin
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import itertools

from review import bounds, geometry, quad, require, surfaces

HOUSE = "plots#copper_1/"
SHOP = "plots#spice_1/shops/"
CASES = {
    "wider": ("linen", "bourse/"),
    "add_floor": ("valley", HOUSE),
    "lose_floor": ("copper", HOUSE),
    "insert": ("counter", SHOP),
    "loge": ("loge", HOUSE + "looms/"),
    "glass": ("needle", "abbey/minster/rose/lights/"),
    "slope": ("bed", "salt/pile/"),
    "storm": ("shutters", HOUSE + "parlour/sash/leaf1/"),
}


def seating(parts, terrain):
    result = {}
    pads = [
        key[:-3]
        for key in parts
        if key.startswith("salt/pile/") and key.endswith("/pad")
    ]
    require(len(pads) == 8, "Check all eight salt house footings")
    for prefix in pads:
        rows = [parts[prefix + k] for k in ("pad", "leg", "cap", "flashing", "seat")]
        x, y = rows[0][2:4]
        i, j = int(y + 120), int(x + 240)
        level = float(terrain[i, j])
        # The pad spans the four unit terrain cells incident to this grid vertex.
        low = float(terrain[i - 1 : i + 2, j - 1 : j + 2].min())
        require(all(row[2:4] == [x, y] for row in rows), "Off-centre bearing " + prefix)
        levels = [bounds(part)[2] for part in rows]
        require(
            abs(low - levels[0][0] - 0.102) < 0.00002
            and abs(level + 0.266 - levels[0][1]) < 0.00002,
            "Footing lost embedment " + prefix,
        )
        for a, b in itertools.pairwise(levels):
            require(abs(a[1] - b[0]) < 0.00002, "Broken stack " + prefix)
        require(abs(levels[-1][1] - 2.034) < 0.00001, "Unlevel pile " + prefix)
        bearing = (
            parts["salt/stern_tie1"]
            if prefix.endswith("stern/")
            else parts["salt/runner" + str(int((46 + x) / -4 + 1))]
        )
        bx, by, bz = bounds(bearing)
        require(
            bx[0] <= x <= bx[1]
            and by[0] <= y <= by[1]
            and abs(bz[0] - levels[-1][1]) < 1e-5,
            "Missing runner " + prefix,
        )
        result[prefix.split("/")[2]] = [level, levels[1][1] - levels[1][0]]
    return result


def owned(parts):
    # These named horizontal faces are the wearing surfaces. A closed box also
    # has an underside, which is outside this particular ownership contract.
    faces = []
    for key, row in parts.items():
        if (
            key.startswith(("salt/plank", "salt/loading/step", "quay/cap0_-46/top/"))
            or key.startswith("abbey/minster/loft")
            and key.endswith("/sill")
            or key.startswith("abbey/campanile/")
            and key.endswith(("/eave", "/drip", "/frieze"))
            and "/axis" in key
            or key.startswith("bourse/stall/")
            and key.endswith("/table")
            or key.startswith("plots#spice_")
            and key.endswith("/case/counter")
            or key.startswith(HOUSE)
            and key.endswith("/gallery/deck")
        ):
            for j, t in enumerate(quad(row, unit=1000000)):
                faces.append(surfaces.Face(key, "top/" + str(j), t, batch="wear"))
    require(len(faces) >= 116, "Missing finished interfaces")
    hit = next(surfaces.overlaps(faces), None)
    require(not hit, f"Competing wearing surfaces {hit}")
    return len(faces)


def corridors(parts, terrain, closed):
    result = {}
    # Use actual terrain samples. Limit the static claim to flat, cardinal strips.
    for name, a, b, width in (
        ("crossing", (51, 29), (51, 38), 1.23),
        ("shade", (38, 14.77), (57, 14.77), 0.32),
        ("jetty", (25, 48.7), (31, 48.7), 0.32),
        ("porch", (-14, 102), (-14, 111.79), 0.62),
    ):
        z = 10 if name == "porch" else 2
        lo = [min(a[j], b[j]) - (width if a[j] == b[j] else 0) for j in range(2)]
        hi = [max(a[j], b[j]) + (width if a[j] == b[j] else 0) for j in range(2)]
        support = terrain[
            int(lo[1] + 120) : int(np.ceil(hi[1] + 120)) + 1,
            int(lo[0] + 240) : int(np.ceil(hi[0] + 240)) + 1,
        ]
        require(np.all(support == z), "Recheck floor " + name)

        def point(x, y, z=z):
            return tuple(round(1000 * v) for v in (x, y, z))

        floor = (point(*lo), point(hi[0], lo[1]), point(*hi), point(lo[0], hi[1]))
        supports = [geometry.Support(name, (floor[:3], floor[2:] + floor[:1]))]
        boxes = []
        for k, r in parts.items():
            if r[0] != "block" or r[8] % 90 or r[9] or r[10]:
                continue
            if any(
                r[axis + 2] < lo[axis] - max(r[5], r[6])
                or r[axis + 2] > hi[axis] + max(r[5], r[6])
                for axis in range(2)
            ):
                continue
            bd = bounds(r)
            if any(
                bd[i][1] < lo[i] - 0.65 or bd[i][0] > hi[i] + 0.65 for i in range(2)
            ):
                continue
            if bd[2][1] < z or bd[2][0] > z + 4:
                continue
            faces = tuple(
                t for axis in range(3) for end in (0, 1) for t in quad(r, axis, end)
            )
            boxes.append(
                geometry.Part(
                    k, () if r[1] == "proxy" else faces, faces if r[-1] else ()
                )
            )
        env = geometry.Envelope(round(width * 1000), 1780, 1200, 1)
        hit = geometry.clearance([point(*a), point(*b)], env, boxes, supports)
        if closed and name == "crossing":
            require(
                hit and hit.part == "bourse/arch/crossing/bar", f"Missing bar {hit}"
            )
        else:
            require(hit is None, f"{name} obstruction {hit}")
        result[name] = {
            "width_mm": 2 * env.half_width_mm,
            "boxes": len(boxes),
            "hit": asdict(hit) if hit else None,
        }
    require(
        bounds(parts[HOUSE + "parlour/gallery/deck"])[1][0] < 48.7,
        "Missing legal overhang",
    )
    return result


def interfaces(parts, params):
    keys = ("west", "linen", "silk", "crossing", "sacks", "canvas")
    centres = [parts["bourse/pier/" + k + "/shaft"][2] for k in keys]
    require((centres[2], centres[3]) == (49.2, 52.8), "Jamb moved")
    require(
        round(1000 * (centres[-1] - centres[0])) == params["exchange_mm"], "Wrong span"
    )
    for k, x, y in zip(keys[1:], centres, centres[1:]):
        if k == "crossing":
            continue
        left, right = bounds(parts["bourse/stall/" + k + "/table"])[0]
        require(
            abs(left - x - 0.304) < 1e-5 and abs(y - right - 0.304) < 1e-5,
            "Wrong stall fit " + k,
        )
    # Each metal valley must meet the two slope intersections at both ends.
    root = HOUSE + "roof/"
    top = parts[root + "west"][4]
    for side in (-1, 1):
        row = parts[root + "valley/flash" + str(side)]
        yaw, roll = radians(row[8]), radians(row[10])
        direction = (cos(yaw) * cos(roll), sin(yaw) * cos(roll), sin(roll))
        for t in (0, 1):
            end = [row[i + 2] + (t - 0.5) * row[5] * direction[i] for i in range(3)]
            goal = (26.95 + side * 1.65 * (1 - t), 49.35 + 3 * t, top + 0.06 + t * 1.65)
            require(dist(end, goal) < 0.00002, "Copper valley lost its seat")
    return centres


def inspect(site):
    manifest = json.loads((site / "manifest.json").read_bytes())
    town_path = site / manifest["exports"]["buildings"]["folder"] / "town.json"
    town = json.loads(town_path.read_bytes())
    terrain = np.load(site / manifest["fields"]["height"]["file"])
    parts = {k + "/" + n: r for k, g in town["groups"].items() for n, r in g.items()}
    require(len(parts) == sum(map(len, town["groups"].values())), "Duplicate member")
    params = town["params"]
    report = {
        "piers": interfaces(parts, params),
        "piles": seating(parts, terrain),
        "top_triangles": owned(parts),
        "passages": corridors(parts, terrain, params["closed"]),
    }
    return report, parts, town, terrain


def compare(base, edited, case):
    _report, old, was, bed = base
    _, new, now, ground = edited
    added, removed = new.keys() - old.keys(), old.keys() - new.keys()
    changed = {k for k in old.keys() & new.keys() if old[k] != new[k]}
    affected = added | removed | changed
    require(
        affected and all(k.startswith(CASES[case][1]) for k in affected),
        f"{case} outside lease {sorted(k for k in affected if not k.startswith(CASES[case][1]))[:4]}",
    )
    require(
        was["positions"] == now["positions"] and was["paths"] == now["paths"],
        "Anchor drift",
    )
    if case != "insert":
        require(
            was["signs"] == now["signs"] and was["lamps"] == now["lamps"],
            "Unrelated fittings moved",
        )
    else:
        require(
            len(now["signs"]) == len(was["signs"]) + 3
            and len(now["lamps"]) == len(was["lamps"]) + 1,
            "Missing sign or lamp",
        )
    for shape in was["profiles"].keys() & now["profiles"].keys():
        require(
            was["profiles"][shape] == now["profiles"][shape],
            "Reused profile changed " + shape,
        )
    diff = np.argwhere(ground != bed)
    if case == "slope":
        require(
            len(diff) > 0
            and np.all(abs(diff[:, 0] - 92) < 4)
            and np.all(abs(diff[:, 1] - 194) < 9),
            "Unexpected grade change",
        )
    else:
        require(not len(diff), "Terrain drift")
    if case == "loge":
        require(
            HOUSE + "looms/light/glass" in removed
            and HOUSE + "looms/gallery/deck" in added,
            "Missing swap",
        )
    if case == "storm":
        require(len(removed) == 3 and len(changed) == 1 and not added, "Wrong slats")
    return {
        "added": sorted(added),
        "retired": sorted(removed),
        "changed": sorted(changed),
        "unchanged": len(old) - len(removed) - len(changed),
        "changed_ground_samples": len(diff),
        "outside": 0,
    }


if __name__ == "__main__":
    builds = Path(__file__).parent / "game/builds"
    print(
        json.dumps(
            inspect(builds / (builds / "current.txt").read_text().strip())[0], indent=2
        )
    )
