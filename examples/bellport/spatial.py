"""Check one Bellport candidate before selection. All measurements are world mm."""

import argparse
import json
import os
import struct
import subprocess
import sys
from dataclasses import asdict
from itertools import pairwise, product
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from prepare import prepare
from review import geometry as geo
from review import require


def read_faces(path):
    # Same packed float32 format as the existing native draw review.
    layers = {"visual": {}, "collider": {}}
    with path.open("rb") as f:
        while size := f.read(4):
            key = f.read(int.from_bytes(size, "little")).decode()
            layer, count = struct.unpack("<II", f.read(8))
            raw = np.frombuffer(f.read(count * 12), "<f4").reshape(-1, 3, 3)
            mm = np.rint(
                raw[:, :, [0, 2, 1]].astype(float) * [1000, -1000, 1000]
            ).astype(np.int64)
            group = layers[("visual", "collider")[layer]]
            require(key not in group, "Duplicate readback " + key)
            group[key] = (mm.min((0, 1)).tolist(), mm.max((0, 1)).tolist(), mm)
    require(all(layers.values()), "Missing native readback")
    return layers


def bounds(u):
    a, b = u["a"], u["b"]
    pad = [u["width"] // 2 if i < 2 and a[i] == b[i] else 0 for i in range(3)]
    return (
        [min(x, y) - d for x, y, d in zip(a, b, pad)],
        [max(x, y) + d for x, y, d in zip(a, b, pad)],
    )


def tiles(lo, hi, rects):
    """Subtract a union of verified axial tops exactly on the mm grid."""

    def intervals(axis):
        cuts = {lo[axis], hi[axis]}
        for r in rects:
            cuts.update(x for x in (r[axis], r[axis + 2]) if lo[axis] < x < hi[axis])
        return pairwise(sorted(cuts))

    return [
        [x, y, r, t]
        for (x, r), (y, t) in product(intervals(0), intervals(1))
        if not any(l <= x and b <= y and a >= r and c >= t for l, b, a, c in rects)
    ]


def triangles(array):
    return tuple(tuple(map(tuple, face)) for face in array.tolist())


def floor_faces(key, u, rows, terrain):
    floor = u["floor"]
    lo, hi = bounds(u)
    if floor == "terrain":
        # In these parts of this site both diagonals of every cell are flat.
        x, y = (lo[i] // 1000 for i in (0, 1))
        r, t = (-(-hi[i] // 1000) for i in (0, 1))
        patch = terrain[y + 120 : t + 121, x + 240 : r + 241]
        require(
            patch.shape == (t - y + 1, r - x + 1) and np.all(patch == lo[2] / 1000),
            "Unverified terrain under " + key,
        )
        a, b, c, d = ((i, j, lo[2]) for i, j in product((lo[0], hi[0]), (lo[1], hi[1])))
        return ((a, b, c), (b, d, c)), [], []
    ids = [floor] if key != "turn" else [floor, floor + "_east", floor + "_corner"]
    rects, faces = [], []
    for name in ids:
        if name not in rows:
            continue
        a, b, mesh = rows[name]
        if b[2] != lo[2]:
            continue
        top = mesh[(mesh[:, :, 2] == lo[2]).all(axis=1)]
        corners = set(product((a[0], b[0]), (a[1], b[1])))
        pair = [set(map(tuple, f[:, :2].tolist())) for f in top]
        require(
            len(pair) == 2
            and all(len(f) == 3 for f in pair)
            and set.union(*pair) == corners
            and len({p[0] for p in set.intersection(*pair)}) == 2
            and len({p[1] for p in set.intersection(*pair)}) == 2,
            "Unverified floor triangulation " + name,
        )
        rects.append(a[:2] + b[:2])
        faces.extend(triangles(top))
    return tuple(faces), tiles(lo, hi, rects), ids


def flight(u, rows, layer):
    floor = u["floor"]
    x, y, z = u["b"]
    _, north, top = u["a"]
    w = u["width"] // 2
    if layer == "collider":
        key = floor + "_slope"
        if key not in rows:
            return (), [key], set()
        mesh = rows[key][2]
        # Only the inclined upper face is eligible. Check both ends and both sides.
        targets = {(y, z), (north, top)}
        surface = tuple(f for f in triangles(mesh) if all(p[1:] in targets for p in f))
        ok = len(surface) == 2 and all(
            min(p[0] for f in surface for p in f if p[1:] == t) <= x - w
            and max(p[0] for f in surface for p in f if p[1:] == t) >= x + w
            for t in targets
        )
        return surface, [] if ok else [key], {key}
    issues, stock = [], set()
    # Each top occupies one step. Check continuity on both sides of the walking strip.
    for i in range(24):
        key = f"{floor}_t{i}"
        stock.update((key, f"{floor}_lip{i}"))
        if key not in rows:
            issues.append(key)
            continue
        a, b, m = rows[key]
        targets = sorted(round(y + (north - y) * j / 24) for j in (i, i + 1))
        if (
            a[0] > x - w
            or b[0] < x + w
            or [a[1], b[1]] != targets
            or b[2] != round(z + (top - z) * (i + 1) / 24)
            or (m[:, :, 2] == b[2]).all(axis=1).sum() != 2
        ):
            issues.append(key)
    return (), issues, stock


def inspect_use(key, u, rows, terrain, layer):
    lo, hi = bounds(u)
    slope = lo[2] != hi[2]
    route = [tuple(u["a"]), tuple(u["b"])]
    direction = tuple(b - a for a, b in zip(*route))
    if key in ("turn", "upper"):
        # Project the actual approach and departure onto the inward gate normals.
        y = route[0][1]
        first, last = u["axes"]
        edge = lo[1] if key == "turn" else hi[1]
        path = [
            (first, edge, lo[2]),
            (first, y, lo[2]),
            (last, y, lo[2]),
            (last, edge, lo[2]),
        ]
    else:
        path = route
    entry, leave = (
        sum(a * (b - c) for a, b, c in zip(u[k], p, q)) > 0
        for k, p, q in [("entry", path[1], path[0]), ("leave", path[-1], path[-2])]
    )
    if slope:
        faces, broken, stock = flight(u, rows, layer)
        holes = []
    else:
        faces, holes, ids = floor_faces(key, u, rows, terrain)
        stock = set()
        broken = [k for k in ids if k not in rows]
    supports = [geo.Support(u["floor"], faces)] if faces else []
    line_width = u.get("run_width", u["width"])
    envelope = geo.Envelope(line_width // 2, u["height"], 1200, 0)
    parts = []
    collapsed = {}
    for name, (a, b, mesh) in rows.items():
        if name in stock or any(
            b[i] <= lo[i] or a[i] >= hi[i] + (u["height"] if i == 2 else 0)
            for i in range(3)
        ):
            continue
        # Only positive interior intersections count. Do not invent faces lost to rounding.
        mask = np.any(
            np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]), axis=1
        )
        if not mask.all():
            collapsed[name] = int((~mask).sum())
        tri = triangles(mesh[mask])
        parts.append(
            geo.Part(name, tri) if layer == "visual" else geo.Part(name, (), tri)
        )
    reservation = geo.Reservation(
        key, u["floor"], *route, u["width"] // 2, 0, u["height"], ("solid",)
    )
    contacts = geo.conflicts(reservation, parts, supports, direction[:2])
    blockers = {c.part: rows[c.part][:2] for c in contacts if c.part}
    # A continuous line on an inclined collision ramp has no visual equivalent.
    support = (
        None
        if slope and layer == "visual"
        else geo.clearance(path, envelope, [], supports)
    )
    hits = []
    for walk in (path, path[::-1]):
        hit = geo.clearance(walk, envelope, parts, supports) if faces else None
        hits.append(asdict(hit) if hit else None)
    missing = sum((r - x) * (t - y) for x, y, r, t in holes)
    return {
        "unverified_faces": collapsed,
        "entry": entry,
        "departure": leave,
        "overlaps": blockers,
        "missing_mm2": missing,
        "holes": holes,
        "broken": broken,
        "centre_gap": asdict(support) if support else None,
        "line_tested": bool(faces),
        "forward": hits[0],
        "reverse": hits[1],
        "passed": not (
            collapsed or broken or missing or blockers or support or any(hits)
        )
        and entry
        and leave,
    }


# A review note next to the original clearance records. No compiler diagnostic extension.
def notes(report):
    for key in report["failed"]:
        u = report["plan"]["uses"][key]
        messages = {}
        for kind, check in report["checks"][key].items():
            for owner, box in check["overlaps"].items():
                source = (
                    "steps/palace.py · stall_mm"
                    if owner.startswith("market/stall")
                    else "steps/descent.py · fixtures"
                    if owner.startswith(
                        ("dyer/", "lamplighter/", "garden/", "streetworks/")
                    )
                    else "town.json · groups/" + owner
                )
                if owner.startswith("court/mid"):
                    source = "steps/descent.py · landing · lift_mm"
                messages.setdefault((owner, source, str(box)), []).append(kind)
            if check["unverified_faces"]:
                messages.setdefault(
                    (
                        u["floor"],
                        "game/measure.gd",
                        f"{sum(check['unverified_faces'].values())} degenerate faces unverified at mm precision",
                    ),
                    [],
                ).append(kind)
            if check["missing_mm2"] or check["broken"] or check["centre_gap"]:
                name = ", ".join(check["broken"]) or u["floor"]
                observed = f"{check['missing_mm2']:,} mm² missing at design level"
                if check["holes"]:
                    observed += f" in {check['holes']}"
                if check["centre_gap"]:
                    observed += (
                        f". First centre gap {check['centre_gap']['deficit_mm']} mm"
                    )
                messages.setdefault(
                    (name, "steps/descent.py · landing or flight", observed), []
                ).append(kind)
            if not check["entry"] or not check["departure"]:
                messages.setdefault(
                    (
                        u["floor"],
                        "steps/descent.py · blueprint",
                        "wrong gate direction",
                    ),
                    [],
                ).append(kind)
        for (owner, source, value), kinds in messages.items():
            hint = {
                "turn": (
                    "Raise the dyer plaque to at least 2100 mm above the landing."
                    if owner.startswith("dyer/")
                    else "Fit the missing slab at the designed level."
                ),
                "gallery": "Raise the lamp bottom above the crown.",
                "ribbons": "Move the street post clear of the apron.",
                "stalls": "Return the vendor north of the porter strip.",
                "bypass": "Move the fallen block back into the terminated lane.",
                "arch": "Clear the arch before promising passage again.",
            }.get(key, "Refit this member outside the volume.")
            if source == "game/measure.gd":
                hint = "Review the original mesh before accepting this use."
            yield (
                f"{key} · {u['profile']} on {u['floor']} · steps/descent.py blueprint. "
                f"Required ENU mm {bounds(u)}, width {u['width']}, clear height {u['height']}. "
                f"{'/'.join(kinds)} · {owner} · {source}. Observed {value}. "
                f"{hint} Bound kit faces rounded to mm. Text and spans excluded."
            )


def measure(site, dump):
    data = json.loads((site / "export/buildings/town.json").read_bytes())
    plan = data["descent"]
    layers = read_faces(dump)
    terrain = np.load(site / "fields/height.npy")
    results = {}
    for key, u in plan["uses"].items():
        results[key] = {
            layer: inspect_use(key, u, rows, terrain, layer)
            for layer, rows in layers.items()
        }
    piers = [
        layers["collider"]["bourse/pier/" + name + "/shoe"]
        for name in ("silk", "crossing")
    ]
    axes = [
        round(1000 * data["groups"]["bourse/pier/" + n]["shoe"][2])
        for n in ("silk", "crossing")
    ]
    widths = {"shoe_gap": piers[1][0][0] - piers[0][1][0], "axes": axes[1] - axes[0]}
    report = {
        "plan": plan,
        "checks": results,
        "linen_mm": widths,
        "failed": [
            k
            for k, pair in results.items()
            if not all(m["passed"] for m in pair.values())
        ],
    }

    report["notes"] = list(notes(report))
    return report


def godot(site, out, *args, display=False):
    cmd = [
        os.getenv("GODOT", "godot"),
        *([] if display else ["--headless"]),
        "--path",
        "game",
        "--fixed-fps",
        "60",
        "--quit-after",
        "10000",
        "--",
        "--site",
        str(site),
        *map(str, args),
    ]
    proc = subprocess.run(
        cmd,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=150,
        check=False,
    )
    out.write_text(proc.stdout)
    require(
        "ERROR:" not in proc.stdout and "SCRIPT ERROR" not in proc.stdout,
        proc.stdout[-900:],
    )
    return proc


def audit(site, out):
    dump = out / "scene.bin"
    proc = godot(site, out / "measure.log", "--measure", dump)
    require(
        proc.returncode == 0 and "PASS bound " in proc.stdout, "Incomplete measurement"
    )
    report = measure(site, dump)
    (out / "audit.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def check(site, out):
    result = audit(site, out)
    if result["failed"]:
        for note in result["notes"]:
            print(note)
        raise ValueError(
            f"Fix {result['failed']} before selection. See {out}/audit.json"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--change", default="base")
    parser.add_argument("--trust", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    prepare(args.change, args.trust, inspect=lambda site: check(site, out))
