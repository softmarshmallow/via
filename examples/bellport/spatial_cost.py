"""Remove the landing recipe in a disposable port. Replay source edits and compare output."""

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

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from review import require
from spatial import audit, prepare
from verify_spatial import (
    CASES,
    Rejected,
    capture,
    compare,
    inventory,
    poses,
    save,
    walk,
)

# Direct cut lists in the comparison only. Heights share a frame just as in the recipe.
CUTS = {
    "mid": (9, 45.825, 6.0, 1.65),
    "mid_east": (9.6, 46.95, 4.8, 0.6),
    "mid_west": (6.3, 46.95, 0.6, 0.6),
    "mid_corner": (6.9, 46.95, 0.6, 0.6),
    "mid_back": (9, 47.545, 6.0, 0.59),
}
WIDER = {
    "mid": (9, 46.025, 6.0, 2.05),
    "mid_east": (9.6, 47.35, 4.8, 0.6),
    "mid_west": (6.3, 47.35, 0.6, 0.6),
    "mid_corner": (6.9, 47.35, 0.6, 0.6),
    "mid_back": (9, 47.745, 6.0, 0.19),
}
DIRECT = """
    z = (MID - STREET + p["lift_mm"] - 180) / 1000
    for id in ("mid","mid_east","mid_west","mid_corner","mid_back"):
        if id=="mid_corner" and p["missing"]:
            continue
        x,y,w,d = p[id]
        f.box(id,"mosaic",(x,y,z),(float(w),float(d),.36),True)
"""
# A kit replacement with a deeper shade on the same fixing. Also try a new merchant.
SWAP = """
    if p.get("projecting"):
        light = s.groups["lamplighter"]["light"]
        light[0] = "nut"
        light[4] -= .38
        light[5:8] = [.33,.33,1.]
    if p.get("new_stall"):
        vendor = s.at("market/guest", -4.65, 26.9, 2)
        vendor.box("counter","oak",(0,0,.49),(1.88,.72,.98),True)
        for side in (-1,1):
            vendor.box("post"+str(side),"timber",(.86*side,0,1.74),(.09,.09,1.52),True)
        vendor.box("shade","cream",(0,0,2.5),(2.12,1.35,.09))
"""


def install(folder, direct):
    world = folder / "world.toml"
    step = folder / "steps/descent.py"
    src = step.read_text() + SWAP
    doc = world.read_text()
    if direct:
        src = src[: src.index("def landing(")] + src[src.index("def flights(") :]
        src = src.replace("    landing(f, plan, p)", DIRECT)
        require("def landing(" not in src and DIRECT in src, "Removal failed")
        for anchor, rows in (("turn_mm = 2200", CUTS), ("turn_mm = 2600", WIDER)):
            doc = doc.replace(
                anchor,
                anchor + "\n" + "\n".join(f"{k} = {list(v)}" for k, v in rows.items()),
            )
    doc = doc.replace(
        "remove_sign = false",
        "remove_sign = false\nprojecting = false\nnew_stall = false",
    )
    doc += "\n[change.swap.step.buildings.params]\nprojecting = true\n[change.guest.step.buildings.params]\nnew_stall = true\n"
    step.write_text(src)
    world.write_text(doc)


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def trial(out, display):
    import tomllib

    start = monotonic()
    base = prepare(trust=True)
    members = inventory(base)
    out.mkdir()
    initial = audit(base, out)
    require(not initial["failed"], "Invalid control")
    result = {
        "base": {
            "id": base.parent.name,
            "setup_s": monotonic() - start,
            "members": digest(members),
        }
    }
    changes = tomllib.loads((ROOT / "world.toml").read_text())["change"]
    tests = {
        **CASES,
        "swap": ("gallery", "link_in", "link"),
        "guest": ("", "north", "north_entry"),
    }
    reference = poses(initial["plan"])

    def run_case(name, expected, shots, route):
        folder = out / name
        folder.mkdir()
        row = result[name] = {"edits": changes[name]["step"]["buildings"]["params"]}
        start = monotonic()

        def evaluate(site):
            row["build_s"] = monotonic() - start
            tick = monotonic()
            report = audit(site, folder)
            row["review_s"] = monotonic() - tick
            row["failed"] = report["failed"]
            row["id"] = site.parent.name
            after = inventory(site)
            row["members"] = digest(after)
            delta = compare(members, after)
            row["changed"] = len(delta)
            save(folder / "members.json", delta)
            if name == "guest":
                require(
                    all(k.startswith("market/guest/") for k in delta)
                    and len(delta) == 4,
                    "Renamed neighbour",
                )
            if name == "swap":
                require(
                    list(delta) == ["lamplighter/light"], "Asset swap escaped its seat"
                )
            if name in ("swap", "guest"):
                require(walk(site, folder, route), "Extra route blocked")
                if display:
                    capture(site, folder, shots, reference)
            require(
                row["failed"] == ([expected] if expected else []),
                f"{name} {row['failed']}",
            )
            if expected:
                raise Rejected()

        try:
            prepare(name, inspect=evaluate)
        except Rejected:
            require(
                (base.parents[1] / "current.txt").read_text().strip()
                == base.parent.name + "/site",
                "Stale pointer",
            )
        tick = monotonic()
        undo = prepare()
        require(undo == base and inventory(undo) == members, "Incomplete restoration")
        row["restore_s"] = monotonic() - tick
        row["undo"] = undo.parent.name
        save(out / "timing.json", result)

    for name, args in tests.items():
        run_case(name, *args)


def compare_trials(out, display, reverse):
    out.mkdir(parents=True)
    order = ("direct", "recipe")
    for mode in reversed(order) if reverse else order:
        with tempfile.TemporaryDirectory() as tmp:
            port = shutil.copytree(
                ROOT,
                Path(tmp) / "port",
                ignore=shutil.ignore_patterns(
                    ".via",
                    ".venv",
                    "builds",
                    ".godot",
                    "addons",
                    "*.uid",
                    "__pycache__",
                ),
            )
            install(port, mode == "direct")
            subprocess.run(
                [
                    sys.executable,
                    "-IB",
                    "-c",
                    (
                        "import sys; from pathlib import Path; sys.path.insert(0,str(Path.cwd())); "
                        "from spatial_cost import trial; trial(Path(sys.argv[1]),sys.argv[2]=='yes')"
                    ),
                    out / mode,
                    "yes" if display else "no",
                ],
                cwd=port,
                check=True,
            )
    a, b = (
        json.loads((out / mode / "timing.json").read_bytes())
        for mode in ("direct", "recipe")
    )
    for name in a:
        require(
            a[name]["members"] == b[name]["members"], "Different assemblies " + name
        )
        # Compare the entire sampled scene and per-use verdicts separately.
        rel = Path(name) if name != "base" else Path()
        for part in ("audit.json", "scene.bin"):
            require(
                (out / "direct" / rel / part).read_bytes()
                == (out / "recipe" / rel / part).read_bytes(),
                "Different measurements " + name,
            )
        if name != "base":
            require(
                a[name]["failed"] == b[name]["failed"], "Different findings " + name
            )
    print("PASS direct and recipe", len(a) - 1, "edits each")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trust", action="store_true", required=True)
    parser.add_argument("--display", action="store_true")
    parser.add_argument("--reverse", action="store_true", help="Run the recipe first")
    args = parser.parse_args()
    out = args.out.resolve()
    require(
        not out.is_relative_to(ROOT), "Choose a fresh directory outside this example"
    )
    if os.environ.get("VIA_DEV_STORE"):
        os.environ["VIA_DEV_STORE"] = str(Path(os.environ["VIA_DEV_STORE"]).resolve())
    compare_trials(out, args.display, args.reverse)
