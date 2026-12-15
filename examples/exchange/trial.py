"""Check clean builds, original IDs, purposeful failures, restoration and optional binding."""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from via import host

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from draw import GOLD, INK, RUST, SEA, Sheet, layout, page
from inspect_market import PANE, examine

CASES = {
    "direct": {},
    "raise": {},
    "open": {},
    "upper": {},
    "lost": {"missing": ["shop/floor"]},
    "shift": {"arrival": [[2000, 2500]]},
    "refit": {},
    "court": {"strip": "court"},
    "service": {"strip": "service"},
    "flush": {},
    "sign": {"apron": ["vendor/sign"]},
    "buried": {"covered_mm2": 400000},
    "rake": {"covered_mm2": 200000},
    "offset": {},
    "dormer": {"covered_mm2": 0},
    "blind": {"pane": "exempt"},
    "unspecified": {"pane": "review"},
    "broken": {"body": [[2000, 6000]]},
    "empty": {"body": [[0, 1000], [2000, 6000]]},
    "ghost": {"body": [[0, 1000], [2000, 6000]]},
    "hidden": {"visible": [[0, 1000], [2000, 6000]]},
    "wall": {"hand": [[2000, 6000]]},
    "handover": {},
    "join": {"joined": [[2000, 6000]]},
    "lower": {"body": [[2000, 6000]]},
    "separate": {"body": [[2000, 3000]]},
    "shift_join": {"outside_mouth": [[2000, 2500]], "arrival": []},
    "shift_quayside": {
        "outside_mouth": [[2000, 2500]],
        "arrival": [],
        "edge": "review",
    },
    "refit_quayside": {"outside_mouth": [], "intersections": [], "edge": "review"},
    "refit_join": {
        "outside_mouth": [],
        "intersections": [
            ["stair/14", "quay", [2000, -600, 2800, 2500, -300, 2812]],
            ["stair/15", "quay", [2000, -300, 2800, 2500, 0, 3000]],
        ],
    },
    "refit_join_slide": {
        "outside_mouth": [],
        "intersections": [],
        "joined": [[2500, 6000]],
    },
    "quayside": {"edge": "review"},
}
BAD = {
    "lost",
    "shift",
    "sign",
    "buried",
    "rake",
    "broken",
    "empty",
    "ghost",
    "hidden",
    "wall",
    "lower",
    "separate",
    "shift_join",
    "shift_quayside",
    "refit_join",
}


def require(ok, what):
    if not ok:
        raise ValueError(what)


def detail(name, review, stock):
    advisory = review["edge"] == "review"
    edge = Sheet(
        name + " · gallery south / " + review["edge"],
        "E → mm   ? advisory exposure   · deliberately open"
        if advisory
        else "E → mm   × uncovered   — measured   · deliberately open",
        (-200, 0, 6600, 3200),
    )
    for i, role in enumerate(("visible", "hand", "body")):
        y = 2600 - i * 1000
        edge.label((0, y + 100), role)
        for a, b in review["required"][role]:
            edge.line(role, [(a, y), (b, y)], SEA, "none", 6)
        for a, b in review["gaps"][role]:
            colour, mark = (GOLD, "?") if advisory else (RUST, "×")
            edge.line(
                role, [(a, y), (b, y)], colour, "none", 6, "4 4" if advisory else ""
            )
            edge.label((a, y - 300), f"{mark} {a}–{b}", colour)
        a, b = review["mouth"]
        edge.line("stair", [(a, y), (b, y)], GOLD, "none", 4, "4 4")
        for a, b in review["joined"]:
            edge.label((a, y), "quay · level")
    face = Sheet(
        "Tower · exposed face",
        "E →   U ↑   mm · pane and projected overlap only",
        (5900, 3000, 8100, 5600),
    )
    face.box("tower/pane", PANE, INK)
    for key, rect in review["patches"]:
        face.box(key, rect, RUST, "#efb79e")
    face.label((6100, 5300), f"{review['pane']} · {review['covered_mm2']} mm² covered")
    plan = Sheet(
        "Delivered plan · gallery and neighbours",
        "E → N ↑ mm · visual projection, posts and steps omitted",
        (-500, -2100, 10200, 4200),
    )
    for key, part in stock.items():
        if (
            key
            in ("gallery", "quay", "vendor/sign", "tower/pane", "shop/floor", "wall")
            or key.startswith("cooper/")
            or key.endswith("/top")
        ):
            a, b, _, d, e, _ = part["bounds"]
            plan.box(
                key,
                (a, b, d, e),
                GOLD if key.startswith("cooper/") else INK,
                "#edc5a4" if key.startswith("cooper/") else "#deede9",
            )
    for key in ("vendor/sign", "tower/pane", "quay"):
        if key in stock:
            plan.label(stock[key]["bounds"], key)
    cut = Sheet(
        "Through the east rail · E 3200",
        "N →   U ↑   mm · amber outline for collision only",
        (-800, 0, 2800, 5400),
    )
    for key, part in stock.items():
        a, b, c, d, e, f = part["bounds"]
        if a <= 3200 < d and e >= -800 and b <= 2600:
            cut.box(
                key,
                (max(-800, b), c, min(e, 2600), f),
                SEA if part["mesh"] else GOLD,
                "#deede9" if part["mesh"] else "none",
            )
    joint = Sheet(
        "Stair / landing · " + review["support"] + " seat",
        "E → N ↑ mm · thick opening · dashed reservation · × mismatch or shared volume",
        (-100, -900, 3500, 1400),
    )
    for k in ("gallery", "quay", "stair/14", "stair/15"):
        if k in stock:
            a, b, _, r, t, _ = stock[k]["bounds"]
            if a < 3400 and t > -900:
                joint.box(
                    k,
                    (a, max(b, -900), min(r, 3400), min(t, 1250)),
                    INK,
                    "#f3ddb3" if k == "quay" else "#dbe9e5",
                )
    a, b = review["mouth"]
    joint.line("opening", [(a, 0), (b, 0)], SEA, "none", 6)
    joint.line(
        "reserved", [(a, 0), (a, 1200), (b, 1200), (b, 0)], SEA, "none", 2, "4 4"
    )
    joint.label((a, 600), f"{a}–{b}")
    for x, y in review["outside_mouth"]:
        joint.line("outside", [(x, 0), (y, 0)], RUST, "none", 8)
        joint.label((x, 90), f"× {y - x} mm", RUST)
    for key, other, (l, n, _, r, t, _) in review["intersections"]:
        joint.box(key + " / " + other, (l, n, r, t), RUST, "#de9a78")
        joint.label((r + 60, n), f"× {r - l}", RUST)
    return joint, edge, plan, face, cut


def advice(row):
    notes = []
    if row["outside_mouth"]:
        notes.append(f"Market · outside fixed mouth {row['outside_mouth']} mm.")
    if row["intersections"]:
        notes.append(
            "Quay · move the import clear of "
            + ", ".join(k for k, _, _ in row["intersections"])
            + "."
        )
    if row["bad_seats"]:
        notes.append(f"Market · check both channels and bounds of {row['bad_seats']}.")
    if row["arrival"]:
        notes.append(
            f"Market · stock obstructs the landing at E {row['arrival']} mm. Check the approach."
        )
    if row["apron"]:
        notes.append(f"Shop · move {row['apron']} clear of the door approach.")
    if "shop/floor" in row["missing"]:
        notes.append("Shop · restore the selected floor.")
    if row["edge"] == "failed":
        notes.append("Market · restore the marked roles or realign import.quay.")
    if row["edge"] == "review":
        notes.append("Market · unprotected rim shown for review only.")
    if row["pane"] in ("failed", "review", "unknown"):
        notes.append(
            f"Tower · {row['pane']}. Check the pane and {sorted({k for k, _ in row['patches']})} before changing the roof."
        )
    if row["strip"] == "review":
        notes.append("Market · decide what the strip west of the stair serves.")
    return " ".join(notes)


def verify_inventory(jobs, observed):
    require(jobs.keys() == observed.keys(), "Native scene missing or unexpected")
    for key, levels in observed.items():
        require(set(levels) == {"full", "coarse"}, f"{key} missing a detail level")
        for row in levels.values():
            require(
                set(row["probes"])
                == {
                    "lower",
                    "upper",
                    "landing",
                    "500/in",
                    "500/out",
                    "3200/in",
                    "3200/out",
                },
                f"{key} missing a movement probe",
            )
            for probe in row["probes"].values():
                require(
                    type(probe.get("reached")) is bool and probe.get("trace"),
                    f"{key} incomplete trace",
                )


def native(out, jobs, display):
    (out / "jobs.json").write_text(json.dumps(jobs))
    command = [
        os.getenv("GODOT", "godot"),
        *([] if display else ["--headless"]),
        "--path",
        str(ROOT),
        "--fixed-fps",
        "60",
        "--quit-after",
        "80000",
        "--script",
        "walk.gd",
        "--",
        str(out),
    ]
    proc = subprocess.run(
        command,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=480,
    )
    (out / "walk.log").write_text(proc.stdout)
    require(
        proc.returncode == 0
        and "PASS exchange" in proc.stdout
        and "ERROR:" not in proc.stdout,
        proc.stdout[-1200:],
    )
    observed = json.loads((out / "native.json").read_text())
    verify_inventory(jobs, observed)
    for key, levels in observed.items():
        kit = json.loads((out / jobs[key]).read_text())
        for level, row in levels.items():
            stock = kit["stock"]
            expected = {
                k: {c: v["bounds"] for c in ("body", "mesh") if v[c]}
                for k, v in stock.items()
                if not (level == "coarse" and "/post" in k)
            }
            require(expected == row["parts"], f"{key}/{level} binding differs")
            if "candidate" not in jobs:
                height = kit["brief"]["level"] + 15
                for name in ("500/in", "500/out", "3200/in", "3200/out"):
                    require(
                        all(p[2] == height for p in row["probes"][name]["trace"]),
                        f"{key}/{level}/{name} left the horizontal sweep",
                    )
            if "candidate" not in jobs and key in (
                "base",
                "empty",
                "ghost",
                "hidden",
                "broken",
                "wall",
                "handover",
                "undo",
            ):
                for x in (500, 3200):
                    for side in ("out", "in"):
                        free = key in ("empty", "ghost") or (
                            key == "broken" and x == 3200
                        )
                        require(
                            row["probes"][f"{x}/{side}"]["reached"] == free,
                            f"{key}/{x}/{side}",
                        )
            if "candidate" in jobs:
                continue
            require(
                row["probes"]["landing"]["reached"] == (key != "shift"),
                f"{key}/{level} last tread crossing",
            )
            for floor, choice in (("upper", "upper"), ("lower", "open")):
                require(
                    row["probes"][floor]["reached"] == (key == choice),
                    f"{key}/{floor} {row['probes']}",
                )


def run(out, walk, display, changes, select=None):
    out.mkdir(parents=True)
    os.environ["VIA_CONFIG_DIR"] = str(out / "profile")
    subprocess.run(
        [sys.executable, "-IB", "-m", "via", "trust", "world.toml", "--yes"],
        cwd=ROOT,
        check=True,
    )
    jobs, report = {}, {}
    base = None

    def build(name, changes=()):
        t = time.perf_counter()
        b = host.build(
            ROOT / "world.toml",
            out=out / name,
            changes=changes,
            against=base.path if base else None,
            store=os.environ.get("VIA_DEV_STORE", out / "store"),
        )
        elapsed = time.perf_counter() - t
        kit = b.path / b.manifest["exports"]["market"]["folder"] / "kit.json"
        data = json.loads(kit.read_text())
        start = time.perf_counter()
        r = examine(data["brief"], data["stock"])
        report[name] = dict(
            id=b.id, seconds=elapsed, review_seconds=time.perf_counter() - start, **r
        )
        jobs[name] = kit.relative_to(out).as_posix()
        return b, data

    base, original = build("base")
    if changes:
        build("candidate", changes)
    else:
        require(report["base"]["state"] == "clear", "Check the original site")
    for key, want in () if changes else CASES.items():
        change = ["buried", "away"] if key == "offset" else key.split("_")
        _, data = build(key, change)
        result = report[key]
        if key == "direct":
            require(data["stock"] == original["stock"], "direct facade changed")
        if key == "offset":
            require(result["covered_mm2"] == 0, "move the cooper clear")
        if key == "raise":
            require(
                data["stock"]["gallery"]["bounds"][5] == 3400, "gallery did not rise"
            )
        for label, value in want.items():
            require(
                result.get(label, result["gaps"].get(label)) == value,
                f"{key}/{label}: {result}",
            )
        require(
            result["state"] == ("failed" if key in BAD else "clear"), f"{key}: {result}"
        )
    undo, restored = build("undo")
    require(undo.id == base.id and original == restored, "Original build changed")
    (out / "results.json").write_text(json.dumps(report, indent=2, sort_keys=True))
    if walk or display:
        native(out, jobs, display)
    for key, row in report.items():
        data = json.loads((out / jobs[key]).read_text())
        links = [
            ("index.html", "All edits"),
            (jobs[key], "Kit"),
            ("results.json", "Observations"),
        ]
        if walk or display:
            links.append(("native.json", "Binding and movement"))
        if row["state"] == "unknown" and "reason" in row:
            page(out / (key + ".html"), f"{key} / unknown", row["reason"], [], links)
            continue
        page(
            out / (key + ".html"),
            f"{key} / {row['state']}",
            f"{data['brief']['scope']} · world.toml · {advice(row)}"
            + ("" if walk or display else " Binding and movement unknown."),
            [*detail(key, row, data["stock"]), *layout(data["brief"])],
            links,
            [
                (f"{key}-full-{pose}.png", pose.title() + " · eye view")
                for pose in ("street", "rim", "pane")
            ]
            if display
            else (),
        )
    page(
        out / "index.html",
        "Exchange / edit log",
        "Start with base. Compare shift and refit, buried and dormer, empty and handover. Open the clean rim view beside the checks."
        if display
        else "Open a case for drawings. No eye captures requested.",
        [],
        [(k + ".html", k + " · " + v["state"]) for k, v in report.items()],
    )
    print(len(report), "checked builds", out / "index.html")
    if changes:
        print(json.dumps(report["candidate"], indent=2))
        if report["candidate"]["state"] in ("failed", "unknown"):
            raise SystemExit(1)
        if select:
            # Only replace the selection after the checks, native run and undo.
            from tempfile import NamedTemporaryFile

            with NamedTemporaryFile(dir=select.parent, delete=False) as temp:
                temp.write((out / jobs["candidate"]).read_bytes())
            Path(temp.name).replace(select)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--trust", action="store_true", required=True)
    parser.add_argument("--walk", action="store_true")
    parser.add_argument("--display", action="store_true")
    parser.add_argument(
        "--select", type=Path, help="Replace this kit file on acceptance"
    )
    parser.add_argument(
        "--change", action="append", help="Check a candidate instead of the fixed suite"
    )
    args = parser.parse_args()
    if args.select and not args.change:
        parser.error("--select needs an explicit --change")
    run(args.out.resolve(), args.walk, args.display, args.change, args.select)
