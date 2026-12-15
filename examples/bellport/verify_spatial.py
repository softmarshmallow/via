"""Run the spatial edit matrix from a clean, disposable copy."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from time import monotonic

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from via import host

from review import require
from spatial import audit, godot, inspect_use, measure, prepare, read_faces

TURN = "down_in,down_at,down_out,up_in,up_at,up_out,sign,floor"
SQUARE = "east,north,south,stall"
LINK = "link_in,link_at,link_out,back_in,back_at,back_out"
SHOP = "door,front"
GARDEN = "ruin,bypass,return_lane"
# Expected static failure, camera bookmarks, runtime route(s)
CASES = {
    "hang": ("turn", TURN, "ascent,descent"),
    "bare": ("", TURN, "descent"),
    "hole": ("turn", TURN, "ascent,descent"),
    "widen": ("", TURN, "ascent,descent"),
    "lift": ("turn", TURN, "ascent"),
    "post": ("ribbons", SHOP, "ribbons"),
    "boarded": ("", SHOP, "street"),
    "crowd": ("stalls", SQUARE, "ascent"),
    "retreat": ("", SQUARE, "link"),
    "low": ("gallery", LINK, "link"),
    "spill": ("bypass", GARDEN, "garden"),
    "reopen": ("arch", GARDEN, "arch"),
}
ALL = f"{TURN},{SQUARE},{LINK},{SHOP},{GARDEN},exchange,upper,upper_back,neck"


def poses(plan):
    # Same poses across revisions. Coordinates measured from the base design.
    turn = plan["uses"]["turn"]
    y = turn["a"][1] / 1000
    z = turn["a"][2] / 1000 - 2
    east, west = (x / 1000 for x in turn["axes"])
    deck = plan["uses"]["gallery"]
    link_y = deck["a"][1] / 1000
    link_z = deck["a"][2] / 1000 - 2
    shots = {}

    def eye(key, x, n, h, a, b, c, fov=73):
        shots[key] = [x, n, h + 1.62, a, b, c, fov]

    for way, x, r, d in (("down", east, west, 1), ("up", west, east, -1)):
        eye(way + "_in", x, 43.45, z + d * 0.814, x, 46.4, z + 0.85)
        eye(way + "_at", x, y, z, r, y + 0.35, z + 1.03)
        eye(way + "_out", r, y, z, r, 42.5, z + 1.2 - d * 1.4)
    eye("floor", east, y, z, 6.95, 46.92, z - 0.12, 62)
    eye("sign", east, y, z, 6.95, 46.92, z + 1.96, 59)
    eye("upper", east, 35, 12.6, west, 36, 13.8)
    eye("upper_back", west, 35, 12.6, east, 36, 13.8)
    for name, side in (("link", -1), ("back", 1)):
        for suffix, station in (("in", -3.36), ("at", -1.1), ("out", 2.65)):
            x = 15.55 + side * station
            eye(
                name + "_" + suffix,
                x,
                link_y,
                link_z,
                x + side * 3,
                link_y,
                link_z + 1.66,
            )
    eye("door", 38.059, 12.78, 0, 38.059, 16, 1.37)
    eye("front", 35.8, 13, 0, 39.8, 16, 1.51)
    eye("east", 8.7, 25.1, 0, 0, 25.1, 1.34)
    eye("north", 0, 31, 0, 2.8, 24.6, 1.35)
    eye("south", 0, 19, 0, 2.4, 26.6, 1.4)
    eye("stall", 1.7, 25.1, 0, 6.3, 25.1, 1.04)
    eye("neck", 8.7, 28.15, 1.29, 7.1, 24.5, 0.82)
    eye("ruin", 15.1, 40.86, 0, 16.2, 44, 1.08)
    eye("bypass", 14, 41, 0, 14.8, 44, 1)
    eye("return_lane", 14, 47, 0, 14.5, 43, 0.92)
    eye("exchange", 51, 29, 0, 51, 32.3, 1.48)
    return shots


def save(path, doc):
    path.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")


def inventory(site):
    doc = json.loads((site / "export/buildings/town.json").read_bytes())
    return {
        g + "/" + k: r for g, group in doc["groups"].items() for k, r in group.items()
    }


def compare(base, after):
    return {
        k: [base.get(k), after.get(k)]
        for k in sorted(base.keys() | after.keys())
        if base.get(k) != after.get(k)
    }


def probe_shoes(site, folder, report):
    """Separate nominal pitch from the limiting faces in this symmetric bay."""
    require(
        report["linen_mm"] == {"axes": 3600, "shoe_gap": 2710}, "Pier spacing changed"
    )
    use = report["plan"]["uses"]["linen"]
    terrain = np.load(site / "fields/height.npy")
    probes = {}
    for layer, rows in read_faces(folder / "scene.bin").items():
        for width in (2710, 2712):
            check = inspect_use("linen", {**use, "width": width}, rows, terrain, layer)
            hit = check["forward"]
            if width == 2710:
                require(check["passed"], "Unexpected projection between the shoes")
            else:
                require(
                    hit and hit["part"].endswith("/shoe") and hit["deficit_mm"] == 1,
                    "Expected a millimetre of interference on each side",
                )
            probes[f"{layer} {width} mm"] = check
    save(folder / "shoes.json", probes)


def capture(site, folder, shots, reference):
    save(folder / "poses.json", {k: reference[k] for k in shots.split(",")})
    proc = godot(
        site,
        folder / "render.log",
        "--measure",
        folder / "draw.bin",
        "--views",
        folder,
        "--poses",
        folder / "poses.json",
        "--small",
        display=True,
    )
    require(not proc.returncode and "PASS views" in proc.stdout, "Missing views")
    report = measure(site, folder / "draw.bin")
    save(folder / "display.json", report)
    return {
        k: hashlib.sha256((folder / (k + ".png")).read_bytes()).hexdigest()
        for k in shots.split(",")
    }


def walk(site, folder, names, *, failure="blocked"):
    proc = godot(
        site, folder / (names.split(",")[0] + ".log"), "--walk", "--itinerary", names
    )
    ok = not proc.returncode and "PASS itinerary" in proc.stdout
    require(
        ok
        or (
            proc.returncode == 1
            and any(
                line.startswith("FAIL " + names + " leg ") and f" {failure} at " in line
                for line in proc.stdout.splitlines()
            )
        ),
        proc.stdout[-750:],
    )
    if ok:
        require(
            all("PASS route " + name + " " in proc.stdout for name in names.split(",")),
            "Missing route",
        )
    return ok


class Rejected(Exception):
    pass


def execute(out, display):
    base = prepare(trust=True)
    members = inventory(base)
    selection = base.parents[1] / "current.txt"
    old = selection.read_bytes()
    records = {}
    ref = {}

    def run_case(key, expected, shots, names):
        print("Measuring", key, flush=True)
        folder = out / key
        folder.mkdir()
        start = monotonic()
        state = records[key] = {}

        def evaluate(site):
            state["id"] = site.parent.name
            state["build_s"] = round(monotonic() - start, 3)
            tick = monotonic()
            report = audit(site, folder)
            state["measure_s"] = round(monotonic() - tick, 3)
            state["failed"] = report["failed"]
            require(
                report["failed"] == ([expected] if expected else []),
                f"{key} {report['failed']}",
            )
            if key == "base":
                ref.update(poses(report["plan"]))
                probe_shoes(site, folder, report)
            if display:
                state["png"] = capture(site, folder, shots, ref)
                native = json.loads((folder / "display.json").read_bytes())
                require(
                    native["checks"] == json.loads(json.dumps(report["checks"])),
                    "Display drift " + key,
                )
            delta = compare(members, inventory(site))
            save(folder / "members.json", delta)
            state["changed"] = len(delta)
            if key in ("crowd", "retreat"):
                require(
                    delta and all(k.startswith("market/stall1_3/") for k in delta),
                    "Neighbour changed",
                )
            travel = names or ",".join(report["plan"]["walks"])
            state["walk"] = walk(site, folder, travel)
            state["routes"] = travel
            if key == "spill":
                require(walk(site, folder, "other"), "Alternate route also blocked")
            if key == "crowd":
                require(walk(site, folder, "north_entry,south_entry"), "Street blocked")
            if key == "lift":
                require(
                    not walk(site, folder, "descent", failure="wrong level"),
                    "Raised landing missed on descent",
                )
                state["descent"] = "wrong level"
            if key in ("post", "crowd", "spill", "reopen", "lift"):
                require(not state["walk"], "Expected blocked walk " + key)
            else:
                require(state["walk"], "Unexpected block " + key)
            if expected:
                raise Rejected()

        try:
            prepare(key, inspect=evaluate)
        except Rejected:
            require(
                expected and selection.read_bytes() == old, "Rejected build selected"
            )
        state["selected"] = not expected
        if key != "base":
            undo = prepare()
            require(
                undo == base
                and inventory(undo) == members
                and selection.read_bytes() == old,
                "Bad undo",
            )
            state["undo"] = undo.parent.name
            if display:
                restored = folder / "undo"
                restored.mkdir()
                again = capture(undo, restored, shots, ref)
                state["matched"] = {
                    k: v == records["base"]["png"][k] for k, v in again.items()
                }
                state["visible"] = [
                    k for k in again if state["png"][k] != records["base"]["png"][k]
                ]
        state["seconds"] = round(monotonic() - start, 3)
        save(out / "summary.json", records)

    for name, args in {"base": ("", ALL, ""), **CASES}.items():
        run_case(name, *args)
    try:
        prepare("impossible")
    except host.CommandError as exc:
        require(
            selection.read_bytes() == old and "court/mid" in str(exc.diagnostics),
            "Wrong rejection",
        )
        save(out / "impossible.json", exc.diagnostics)
    else:
        raise ValueError("Selected impossible turn")
    print("PASS spatial", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trust", action="store_true", required=True)
    parser.add_argument("--display", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    require(not out.is_relative_to(ROOT), "Choose a new directory outside Bellport")
    out.mkdir(parents=True)
    if os.environ.get("VIA_DEV_STORE"):
        os.environ["VIA_DEV_STORE"] = str(Path(os.environ["VIA_DEV_STORE"]).resolve())
    with tempfile.TemporaryDirectory() as tmp:
        dest = shutil.copytree(
            ROOT,
            Path(tmp) / "port",
            ignore=shutil.ignore_patterns(
                ".via", ".venv", ".godot", "addons", "builds", "*.uid", "__pycache__"
            ),
        )
        subprocess.run(
            [
                sys.executable,
                "-IB",
                "-c",
                (
                    "import sys; from pathlib import Path; sys.path.insert(0,str(Path.cwd())); "
                    "from verify_spatial import execute; execute(Path(sys.argv[1]), sys.argv[2]=='yes')"
                ),
                out,
                "yes" if args.display else "no",
            ],
            cwd=dest,
            check=True,
        )
