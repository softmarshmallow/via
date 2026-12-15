"""Review final Bellport meshes and boxes in the commissioned district only."""

from itertools import product
from math import dist
from pathlib import Path
import json
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spatial import geo, godot, read_faces, floor_faces, triangles, tiles, require

# This bounds the inspection, not the world. Also include all existing court bands.
CROP = [48000, 12000, 1000, 73000, 41000, 20000]


def clearance(volume, rows):
    """Return intruding source triangles by member. No statement about bearing."""
    if not rows:
        return None
    x, y, z, r, t, u = volume
    a, b = (x, (y + t) // 2, z), (r, (y + t) // 2, z)
    if (t - y) % 2:
        raise ValueError("Supply a reservation centred on a millimetre")
    request = geo.Reservation(
        "clear", "separate", a, b, (t - y) // 2, 0, u - z, ("solid",)
    )
    parts = []
    for name, (lo, hi, faces) in rows.items():
        if any(hi[i] <= volume[i] or lo[i] >= volume[i + 3] for i in range(3)):
            continue
        mask = np.any(
            np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]), axis=1
        )
        if not mask.all():
            return None
        parts.append(geo.Part(name, triangles(faces)))
    return {
        h.part: rows[h.part][:2]
        for h in geo.conflicts(request, parts, [], (1, 0))
        if h.part
    }


def grade(part, ends, half):
    """Maximum of the two nearest-corner errors at each end of a square-cut deck."""
    if part is None:
        return None
    a, b = ends
    if (a[0] == b[0]) == (a[1] == b[1]):
        return None
    across = 0 if a[0] == b[0] else 1
    points = np.unique(part[2].reshape(-1, 3), axis=0).tolist()
    if len(points) != 8:
        return None
    errors = []
    for end in ends:
        edge = []
        for side in (-half, half):
            point = list(end)
            point[across] += side
            edge.append(min(dist(point, q) for q in points))
        errors.append(round(max(edge), 3))
    return errors


def perimeter(p, layers, grips):
    """Use axial blocks only. Measure the promised north line independent of stock."""
    if any(not layers.get(k) for k in ("visual", "collider")):
        return None
    west, east, north, z = p["rim"]
    start, end = p["opening"]
    result = {}
    for role in ("visible", "block", "grip"):
        rects = []
        channel = "collider" if role == "block" else "visual"
        for name, (a, b, m) in layers[channel].items():
            if not a[1] <= north <= b[1] or b[0] <= west or a[0] >= east:
                continue
            if role == "grip" and name not in grips:
                continue
            lo, hi = (100, 900) if role == "block" else (1000, 1030)
            if a[2] > z + lo or b[2] <= z + hi:
                continue
            if set(map(tuple, m.reshape(-1, 3).tolist())) != set(product(*zip(a, b))):
                continue
            rects.append([a[0], 0, b[0], 1])
        owed = [(west, start), (end, east)]
        if role == "grip" and p["grip_end"]:
            owed = owed[:1]
        result[role] = [
            [l, r] for x, y in owed for l, _, r, _ in tiles([x, 0], [y, 1], rects)
        ]
    return result


def inspect(p, layers):
    report = {"checks": {}, "review": [], "unknown": [], "failed": [], "exempt": []}

    def check(key, value):
        report["checks"][key] = value
        if value is None:
            report["unknown"].append(key)
        elif value:
            report["failed"].append(key)

    x, y, z, r, t, u = p["turn"]
    floor = dict(
        a=[x, (y + t) // 2, z], b=[r, (y + t) // 2, z], width=t - y, floor=p["floor"]
    )
    for channel in ("visual", "collider"):
        rows = layers.get(channel, {})
        for role in ("under", "turn"):
            check(role + "/" + channel, clearance(p[role], rows))
        for key in ("floor", "link", "rise", "porch"):
            name = p["floor"] if key == "floor" else p["fixtures"][key]
            if key == "rise" and channel == "visual":
                name = p["fixtures"]["top"]
            part = rows.get(name)
            problem = None
            if part is not None:
                if key == "floor":
                    _, problem, _ = floor_faces("waiting", floor, rows, None)
                    report[channel + "_floor"] = part[:2]
                    if part[1][1] != p["rim"][2]:
                        problem.append("rim moved")
                elif key == "porch":
                    a, b = part[:2]
                    problem = (
                        []
                        if b[2] == p["tea"][2]
                        and a[1] == p["tea"][1]
                        and a[0] <= p["opening"][0]
                        and b[0] >= p["opening"][1]
                        else [a, b]
                    )
                elif key == "rise" and channel == "visual":
                    end = p["rise"][1]
                    problem = (
                        []
                        if part[1] == [end[0], end[1] + 1250, end[2]]
                        and part[0][1] == end[1] - 1250
                        else list(part[:2])
                    )
                else:
                    errors = grade(part, p[key], 1250)
                    report[key + "_" + channel + "_mm"] = errors
                    if errors is not None:
                        problem = errors if max(errors) > 0 else []
            check(key + "/" + channel, problem)
    edge = perimeter(p, layers, p["grips"])
    for role in ("visible", "block", "grip"):
        check("rim/" + role, edge[role] if edge else None)
    if p["grip_end"]:
        report["exempt"].append("east grip after the bridge")
    mode = p["light_use"]
    visual = layers.get("visual", {})
    # Preserve the bound drawing evidence independently of its verdict.
    report["cuts"] = {}
    for kind, axis in (("rise", 0), ("link", 1)):
        row = layers.get("collider", {}).get(p["fixtures"][kind])
        if row is not None:
            report["cuts"][kind] = sorted(
                {(x[axis], x[2]) for x in row[2].reshape(-1, 3).tolist()}
            )
    report["front"] = {
        key: [a, b]
        for key, (a, b, _) in visual.items()
        if a[0] < p["light"][3] + 1500
        and b[0] > p["light"][0] - 3200
        and b[2] > p["light"][2] - 1800
        and a[2] < p["light"][5] + 900
        and a[1] < p["shop"][1]
        and b[1] > p["shop"][1] - 1800
    }
    hits = clearance(p["light"], visual)
    report["at_light"] = hits
    if mode == "blank":
        report["exempt"].append("blank panel")
    elif mode == "clear" and p["fixtures"]["pane"] in visual:
        a, b, _ = visual[p["fixtures"]["pane"]]
        rect = [a[0], a[2], b[0], b[2]]
        target = [p["light"][i] for i in (0, 2, 3, 5)]
        check(
            "light",
            hits if rect == target and a[1] <= p["shop"][1] <= b[1] else ["pane moved"],
        )
    else:
        check("light", None)
    if not p["use"]:
        report["review"].append(["perfumer", "yard", "below gallery", p["yard"]])
    report["state"] = (
        "failed" if report["failed"] else "unknown" if report["unknown"] else "clear"
    )
    return report


def check_site(site, folder, plan):
    folder.mkdir(parents=True, exist_ok=True)
    dump = folder / "scene.bin"
    proc = godot(
        site, folder / "measure.log", "--measure", dump, "--crop", json.dumps(CROP)
    )
    require(
        proc.returncode == 0 and "PASS bound " in proc.stdout, "Incomplete readback"
    )
    report = inspect(plan, read_faces(dump))
    report.update(site=site.parent.name, plan=plan, crop=CROP)
    (folder / "review.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n"
    )
    print(
        "Saffron",
        report["state"],
        report["failed"],
        report["unknown"],
        report["review"],
    )
    require(
        report["state"] == "clear", f"Inspect {folder / 'review.json'} before selection"
    )
    return report
