"""Build independent places, check the assembled bridge, retain every child report."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict
from itertools import product
from pathlib import Path

import via
from via import host

g = via.library("review.geometry")


def mm(value):
    return round(1000 * value)


def faces(box):
    a, b = box
    points = list(product(*zip(a, b)))
    return tuple(
        tuple(points[f[i]] for i in idx)
        for f in (
            (1, 5, 7, 3),
            (0, 2, 6, 4),
            (0, 4, 5, 1),
            (4, 6, 7, 5),
            (6, 2, 3, 7),
            (2, 0, 1, 3),
        )
        for idx in ((0, 1, 2), (2, 3, 0))
    )


def scene(build):
    features = {
        x["name"]: x
        for x in json.loads((build.path / "features.json").read_bytes())["features"]
    }
    assert features["west.porch"]["at"] == features["west.house.sill"]["at"]
    if "bridge" not in features:
        assert (
            features["west_stop"]["kind"] == features["east_stop"]["kind"] == "ending"
        )
        return {"end": "Both lofts end at the facade. No crossing offered."}
    bridge = features["bridge"]
    z = mm(bridge["attrs"]["level"])
    half = mm(bridge["attrs"]["width"]) // 2
    boxes = {}
    supports = []
    parts = []

    def stock(key, a, b, *, floor=False, solid=True):
        assert key not in boxes and all(x < y for x, y in zip(a, b))
        boxes[key] = {"bounds": [a, b], "solid": solid}
        mesh = faces((a, b))
        if floor:
            supports.append(g.Support(key, mesh[:2]))
        parts.append(g.Part(key, mesh, mesh if solid else ()))

    def path(f):
        return [tuple(map(mm, p[:2])) for p in f["points"]]

    (x, y), (r, t) = path(bridge)
    assert y == t and x < r, "This kit only spans east. Refit a non-axial crossing."
    stock("bridge", (x, y - half - 200, z - 280), (r, y + half + 200, z), floor=True)
    for side in (-1, 1):
        edge = y + side * (half + 120)
        stock(f"rail{side}", (x, edge - 65, z), (r, edge + 65, z + 1050))
    ends = {}
    walk = []

    def loft(prefix, gate, direction):
        sill = features[prefix + ".sill"]
        height = mm(sill["attrs"]["level"])
        (i, j), (a, b) = path(features[prefix + ".approach"])
        assert (a, b) == (gate, y) == tuple(map(mm, sill["at"][:2]))
        normal = ((a - i) // 3000, (b - j) // 3000)
        ends[prefix] = {
            "gap_mm": height - z,
            "normal": normal,
            "facing": normal == (direction, 0),
        }
        walk.append((i, j, z))

        def local(id, left, near, low, right, far, high, **kwargs):
            corners = [
                (a - normal[0] * d - normal[1] * w, b - normal[1] * d + normal[0] * w)
                for w, d in product((left, right), (near, far))
            ]
            xx, yy = zip(*corners)
            stock(
                prefix + "." + id,
                (min(xx), min(yy), height + low),
                (max(xx), max(yy), height + high),
                **kwargs,
            )

        local("floor", -2250, 0, -350, 2250, 4400, 0, floor=True)
        local("lintel", -2200, 0, 2450, 2200, 360, 3300)
        local("roof", -2300, -100, 3300, 2300, 4500, 3600)
        local("rear", -2200, 4100, 0, 2200, 4400, 3300)
        for side in (-1, 1):
            l, h = sorted((side * 1050, side * 2200))
            local("jamb" + str(side), l, 0, 0, h, 360, 2450)
            local(
                "wall" + str(side),
                side * 2070 - 130,
                360,
                0,
                side * 2070 + 130,
                4100,
                3300,
            )

    loft("west.house", x, 1)
    loft("east", r, -1)
    u, v = map(mm, features["sign"]["at"][:2])
    stock("sign", (u - 80, v - 540, 4380), (u + 80, v + 540, 5220), solid=False)
    stock("sign.arm", (u - 45, v - 620, 5220), (u + 45, v + 620, 5310), solid=False)
    envelope = g.Envelope(half, 2100, 1200, 0)
    trip = [walk[0], (x, y, z), (r, y, z), walk[1]]
    # The direct end and the nested one have independent gate normals.
    checks = {}
    for layer in ("visual", "collider", "support"):
        members = (
            [g.Part(m.id, m.triangles) for m in parts]
            if layer == "visual"
            else [g.Part(m.id, (), m.colliders) for m in parts]
            if layer == "collider"
            else []
        )
        checks[layer] = []
        for route in (trip, trip[::-1]):
            hit = g.clearance(route, envelope, members, supports)
            checks[layer].append(asdict(hit) if hit else None)
    return {
        "ends": ends,
        "boxes": boxes,
        "walk": trip,
        "checks": checks,
        "width_mm": half * 2,
        "passed": all(e["facing"] and not e["gap_mm"] for e in ends.values())
        and not any(hit for pair in checks.values() for hit in pair),
    }


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n")


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    os.environ["VIA_CONFIG_DIR"] = str(out / "config")
    store = os.environ.get("VIA_DEV_STORE", out / "store")

    def build(key, source="world", change=(), against=None):
        return host.build(
            source + ".toml",
            out=out / key,
            store=store,
            changes=change,
            against=against,
            timeout=60,
        )

    report = {}
    for key in ("dyer", "printer", "raised", "ward"):
        source = "dyer" if key == "raised" else key
        if key in ("dyer", "printer"):
            subprocess.run(
                [
                    sys.executable,
                    "-IB",
                    "-m",
                    "via",
                    "trust",
                    source + ".toml",
                    "--yes",
                ],
                check=True,
            )
        child = build(key, source, "raise" if key == "raised" else ())
        if key != "ward":
            assert any(
                d["ran"] and d["step"] == "local" for d in child.diagnostics["lints"]
            )
            (meeting,) = json.loads((child.path / "meets.json").read_bytes())["meets"]
            assert meeting["gap"] == 0 and meeting["b"] == "sill"
        report[key] = {"id": child.id, "lints": child.diagnostics["lints"]}
    base = build("base")
    assert not base.diagnostics["lints"]
    original = scene(base)
    assert original["passed"]
    report["base"] = dict(id=base.id, **original)
    for key, expected in (
        ("forgotten", "import.exit_unanswered"),
        ("mismatch", "import.exit_mismatch"),
    ):
        try:
            build(key, change=key + ".toml")
        except host.CommandError as exc:
            assert (
                sum(d["code"] == expected for d in exc.diagnostics["diagnostics"]) == 2
            )
            report[key] = exc.diagnostics
        else:
            raise AssertionError(key)
    for key in ("end", "turn", "lift", "block", "away"):
        edit = build(key, change="end.toml" if key == "end" else key, against=base.path)
        after = scene(edit)
        if key != "end":
            assert after["passed"] == (key == "away")
            if key == "block":
                assert after["checks"]["visual"][0]["part"] == "sign" and not any(
                    after["checks"]["collider"]
                )
            if key == "lift":
                assert after["ends"]["west.house"]["gap_mm"] == 450
            if key == "turn":
                assert not after["ends"]["east"]["facing"]
            before, now = original["boxes"], after["boxes"]
            after["changed"] = {
                n: [before.get(n), now.get(n)]
                for n in sorted(before.keys() | now.keys())
                if before.get(n) != now.get(n)
            }
        undo = build("undo-" + key)
        assert undo.id == base.id and scene(undo) == original
        report[key] = dict(id=edit.id, undo=undo.id, **after)
    save(out / "summary.json", report)
    print(
        "PASS independent lint, direct and nested answers, edits and restoration",
        base.id,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--trust", required=True, action="store_true")
    parser.add_argument("--display", action="store_true")
    parser.add_argument("--walk", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        dest = shutil.copytree(
            Path(__file__).resolve().parent,
            Path(tmp) / "lofts",
            ignore=shutil.ignore_patterns(".godot", ".via", "__pycache__", ".venv"),
        )
        out = args.out.resolve()
        os.chdir(dest)
        run(out)
        if args.display or args.walk:
            cmd = [
                os.environ.get("GODOT", "godot"),
                *([] if args.display else ["--headless"]),
                "--fixed-fps",
                "60",
                "--quit-after",
                "18000",
                "--script",
                "crossing.gd",
                "--",
                str(out),
            ]
            proc = subprocess.run(
                cmd,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=100,
                check=False,
            )
            (out / "walk.log").write_text(proc.stdout)
            assert (
                not proc.returncode
                and "PASS bridge" in proc.stdout
                and "ERROR:" not in proc.stdout
            ), proc.stdout[-900:]
            print("PASS bridge")
