"""Bellport-specific checks on delivered data. Lengths in metres except at review APIs."""

import json
from itertools import pairwise
from math import hypot
from pathlib import Path

import numpy as np
import via

geometry = via.library("review.geometry")
surfaces = via.library("review.surfaces")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def bounds(part):
    shape, _, x, y, z, w, d, h, turn, pitch, roll, _ = part
    require(
        shape == "block" and not (pitch or roll or turn % 90),
        f"Expected square-cut stock {part}",
    )
    if turn % 180:
        d, w = w, d
    return (x - w / 2, x + w / 2), (y - d / 2, y + d / 2), (z - h / 2, z + h / 2)


def quad(part, side=2, end=1, unit=1000):
    edges = bounds(part)
    points = []
    for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
        point = [0] * 3
        for i, k in enumerate((end, a, b)):
            axis = (side + i) % 3
            point[axis] = round(edges[axis][k] * unit)
        points.append(tuple(point))
    return tuple(points[:3]), (points[0], points[2], points[3])


def check_shop(parts, opened):
    # A horizontal section along the flat middle of the cloth shop. The threshold is
    # a separate step in the native walk. Include the silk, which has no collider.
    selected = []
    for name, part in parts.items():
        if (
            not name.startswith("plots#loggia_2/")
            or part[0] != "block"
            or part[9]
            or part[10]
        ):
            continue
        # A folded leaf can be oblique. Discard only if its entire radius
        # misses the section. Reject unsupported cuts that reach the path.
        if part[8] % 90:
            r = hypot(part[5], part[6]) / 2
            if (
                abs(part[3] - 22.5) > r + 0.31
                or part[2] - r >= -16.40
                or part[4] - part[7] * 0.5 > 3.78
            ):
                continue
        x, y, z = bounds(part)
        if x[0] >= -16.40 or x[1] <= -24 or z[1] <= 2 or y[0] >= 22.81 or y[1] <= 22.19:
            continue
        faces = tuple(
            t for axis in range(3) for end in (0, 1) for t in quad(part, axis, end)
        )
        selected.append(geometry.Part(name, faces, faces if part[11] else ()))
    terrain = (
        (-24000, 21500, 2000),
        (-16400, 21500, 2000),
        (-16400, 23500, 2000),
        (-24000, 23500, 2000),
    )
    floor = geometry.Support("flat dock", (terrain[:3], terrain[2:] + terrain[:1]))
    issue = geometry.clearance(
        [(-16400, 22500, 2000), (-24000, 22500, 2000)],
        geometry.Envelope(310, 1780, 1200, 1),
        selected,
        [floor],
    )
    require(
        bool(selected)
        and (issue is None if opened else issue and issue.part.endswith("/silk")),
        f"Cloth section {issue}",
    )
    return "clear" if not issue else issue.part


def tops(rows):
    faces = [
        surfaces.Face(name, str(i), triangle, material=part[1])
        for name, part in rows.items()
        for i, triangle in enumerate(quad(part, unit=1_000_000))
    ]
    hits = list(surfaces.overlaps(faces))
    require(not hits, f"Competing deck faces {hits[:2]}")
    return len(faces)


CAP = "quay/cap0_-6/"


def check_cap(rows, inserted):
    # Review the delivered mesh inputs, independently of the host cut list.
    faces = tops(rows)
    require(len(rows) == (5 if inserted else 1), "Wrong number of lid sections")
    area = 0
    for name, part in rows.items():
        x, y, z = [tuple(round(v * 1_000_000) for v in pair) for pair in bounds(part)]
        require(z == (2165000, 2225000), "Cap not seated")
        require(
            -6992000 <= x[0] < x[1] <= -5008000
            and -24350000 <= y[0] < y[1] <= -23450000,
            "Cap overhang",
        )
        if name == "insert":
            require(
                inserted
                and part[1] == "iron"
                and x == (-6585000, -5415000)
                and y == (-24201000, -23599000),
                "Wrong rebate",
            )
        else:
            require(part[1] == "cut", "Wrong stone")
        area += (x[1] - x[0]) * (y[1] - y[0])
    require(
        ("insert" in rows) == inserted and area == 1984000 * 900000, "Incomplete lid"
    )
    return faces


def check_decks(groups, seats, height):
    court = groups["court"]
    walk = {key: court[key] for key in ("landing", "gallery", "turn", "link", "stoop")}
    skin = tops(walk)
    for a, b, axis in (
        ("stoop", "link", 0),
        ("link", "turn", 0),
        ("turn", "gallery", 1),
        ("gallery", "landing", 0),
    ):
        left, right = bounds(walk[a]), bounds(walk[b])
        require(
            abs(left[axis][1] - right[axis][0]) < 0.00001
            and abs(left[2][1] - right[2][1]) < 0.00001,
            f"Broken gallery join {a} to {b}",
        )
    bridge = groups["footbridge"]
    boards = {k: v for k, v in bridge.items() if k.startswith("plank")}
    require(boards, "Missing deck")
    skin += tops(boards)
    deck = bounds(bridge["walk"])
    require(
        deck[0] == (seats["west_bank"][0], seats["east_bank"][0]), "Wrong abutments"
    )
    edges = sorted(bounds(p) for p in boards.values())
    for a, b in pairwise(edges):
        require(
            abs(b[0][0] - a[0][1] - 0.008) < 0.00002
            and abs(a[2][1] - deck[2][1]) < 0.00001,
            "Timber spacing or collision mismatch",
        )
    for side in (-1, 1):
        girder = bounds(bridge[f"girder{side}"])
        require(abs(girder[2][1] - edges[0][2][0]) < 0.00001, "Missing plank bearing")
        for i in range(4):
            bent = groups[f"footbridge/bent{side}_{i}"]
            x, y, z = bounds(bent["post"])
            require(
                abs(bounds(bent["cap"])[2][1] - girder[2][0]) < 0.00001
                and abs(z[1] - girder[2][0]) < 0.00001,
                "Girder seat",
            )
            for u in x:
                for v in y:
                    require(
                        z[0] <= height(u, v) <= z[0] + 0.15, f"Unsupported post {u, v}"
                    )
    return skin


def check_spans(spans, seats):
    require(spans["gaps"] == ["opening"], "Gate filled")
    members = spans["members"]
    require(
        set(members) == {"lower", "upper", "feed", "across", "returnline"},
        "Missing span",
    )
    for name, row in members.items():
        targets = []
        for k in ("from", "to"):
            source, socket = row[k].split(".")
            x, y, z, _ = seats[source]
            targets.append([x, y, z + (6 if socket == "tip" else 1.1)])
        if row["kind"] == "stock":
            transform = np.array(row["transform"]).reshape(3, 4)
            ends = [transform @ [u, 0, 0.06, 1] for u in (0.25, 2.75)]
        else:
            a, m, b = row["points"]
            ends = [a, b]
            sag = {"feed": 0.62, "across": 0.46, "returnline": 0.55}[name]
            require(abs((a[2] + b[2]) / 2 - m[2] - sag) <= 0.001, f"Wrong sag {name}")
        require(np.allclose(ends, targets, rtol=0, atol=0.001), f"Lost socket {name}")


def read(site):
    site = Path(site)
    manifest = json.loads((site / "manifest.json").read_bytes())

    def export(name, file):
        return json.loads(
            (site / manifest["exports"][name]["folder"] / file).read_bytes()
        )

    town = export("buildings", "town.json")
    spans = export("spans", "spans.json")
    field = np.load(site / manifest["fields"]["height"]["file"])

    def ground(x, y):
        a, b = x + 240, y + 120
        i, j = int(a), int(b)
        return sum(
            float(field[j + v, i + u]) * (1 - abs(a - i - u)) * (1 - abs(b - j - v))
            for v in (0, 1)
            for u in (0, 1)
        )

    seats = town["positions"]
    require(
        field.shape == (361, 481) and len(seats) == 73,
        "World extent or anchor count changed",
    )
    for key, (x, y, z, _) in seats.items():
        require(abs(ground(x, y) - z) <= 0.001, f"Ground mismatch {key}")
        if key.startswith("plots#"):
            foot = town["groups"][key]["footing"]
            require(abs(bounds(foot)[2][1] - z) < 0.00001, f"Wrong foundation {key}")
    require(all(ground(x, 22.5) == 2 for x in range(-24, -15)), "Shop floor changed")
    parts = {k + "/" + n: v for k, g in town["groups"].items() for n, v in g.items()}
    require(len(parts) == sum(map(len, town["groups"].values())), "Part ID collision")
    require(
        not any(p[-1] for key, p in parts.items() if "/finish/" in key),
        "Trim owns collision",
    )
    check_spans(spans, seats)
    skins = check_decks(town["groups"], seats, ground)
    skins += check_cap(town["groups"][CAP + "top"], bool(town["params"]["fairlead"]))
    shop = check_shop(parts, town["params"]["open_shop"])
    print(
        site.parent.name,
        len(parts),
        "members",
        len(seats),
        "anchors",
        skins,
        "deck triangles, shop",
        shop,
        "terrain",
        round(float(field.min()), 3),
        round(float(field.max()), 3),
    )
    return {
        "parts": parts,
        "seats": seats,
        "spans": spans["members"],
        "field": field,
        "paths": town["paths"],
    }


def compare(base, now, edit):
    prefixes = {
        "open": "plots#loggia_2/shop/",
        "balcony": "plots#loggia_3/upper0/balcony/",
        "pole": ("corner/", "fence0/"),
        "bridge": "footbridge/",
        "blocked": "gate/",
        "fairlead": CAP,
    }
    require(np.array_equal(base["field"], now["field"]), "Unexpected terrain change")
    for key, allowed in (
        ("seats", {"pole": {"corner"}, "bridge": {"east_bank"}}),
        ("spans", {"pole": {"feed", "across", "lower"}}),
        ("paths", {"open": {"passage"}}),
    ):
        a, b = base[key], now[key]
        changed = {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
        require(changed == allowed.get(edit, set()), f"{edit} moved {key} {changed}")
    a, b = base["parts"], now["parts"]
    diff = {
        "removed": sorted(a.keys() - b.keys()),
        "added": sorted(b.keys() - a.keys()),
        "updated": sorted(k for k in a.keys() & b.keys() if a[k] != b[k]),
    }
    touched = [k for values in diff.values() for k in values]
    require(
        touched and all(k.startswith(prefixes[edit]) for k in touched),
        f"{edit} leaked {touched[:10]}",
    )
    if edit == "fairlead":
        require(
            diff["removed"] == [CAP + "top/lid"]
            and not diff["updated"]
            and all(
                k.startswith((CAP + "top/", CAP + "fitting/")) for k in diff["added"]
            )
            and CAP + "fitting/body" in diff["added"],
            "Changed the support or missed the ironwork",
        )
    if edit == "open":
        require(
            set(diff["removed"])
            == {prefixes[edit] + n for n in ("rear", "counter", "edge")}
            and len(diff["updated"]) == 5
            and len(diff["added"]) == 3,
            "Shop demolition",
        )
    if edit == "balcony":
        require(
            not diff["removed"] and not diff["updated"],
            "Insertion disturbed existing parts",
        )
    diff["unchanged"] = len(a) - len(diff["removed"]) - len(diff["updated"])
    return diff
