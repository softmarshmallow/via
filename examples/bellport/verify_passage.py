"""Independent acceptance values. Run from a fresh Bellport copy with libvia installed."""

import argparse
import json
import sys
from pathlib import Path
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare import prepare, OUT
from passage import CROP, inspect, read_faces, require, godot
from passage_plan import render

RIM = ["rim/block", "rim/grip", "rim/visible"]
EXPECT = {
    "saffron": [],
    "stranded": ["link/visual", "link/collider"],
    "courtyard": [],
    "queue": ["turn/visual", "turn/collider"],
    "void": RIM,
    "nick": RIM,
    "brick": ["rim/grip"],
    "handoff": [],
    "canopy": ["light"],
    "panel": [],
    "recess": [],
    "restore": [],
}
SHOTS = {
    "base": "town,district,street,gate,profile,east,north,court,arch,stair,glimpse",
    "courtyard": "north,turn,profile,stair,tea,bridge",
    "stranded": "profile,bridge",
    "queue": "turn",
    "nick": "turn",
    "void": "turn",
    "brick": "turn",
    "handoff": "turn",
    "canopy": "glimpse",
    "panel": "glimpse",
    "restore": "bridge",
}
WALKS = "silk,market,blend,tea,return_tea,diagonal,cloth"


def read(p):
    return json.loads(p.read_bytes())


def save(p, d):
    p.write_text(json.dumps(d, sort_keys=True, indent=2) + "\n")


def inventory(data):
    return {
        group + "/" + key: row
        for group, parts in data["groups"].items()
        for key, row in parts.items()
    }


def captured(site, folder, name, plan, report, plain=False):
    label = "plain" if plain else "finished"
    output = folder / label
    output.mkdir()
    shots = "turn,bridge,atelier,arch,profile" if plain else SHOTS.get(name)
    args = [
        "--views",
        output,
        "--poses",
        HERE / "passage_eyes.json",
        "--crop",
        json.dumps(CROP),
    ]
    if shots:
        args.extend(["--shots", shots])
    if plain:
        args.append("--structure")
    if report:
        args.extend(["--measure", output / "scene.bin"])
    run = godot(site, output / "capture.log", *args, display=True)
    require(run.returncode == 0 and "PASS views" in run.stdout, "Render failed")
    if report:
        layers = read_faces(output / "scene.bin")
        check = inspect(plan, layers)
        save(output / "checks.json", check)
        require(
            check["failed"] == report["failed"] and not check["unknown"],
            "Display differs",
        )
        return {k: len(v) for k, v in layers.items()}


def travel(site, folder, names, plain=False, extra=()):
    mode = "plain" if plain else "finished"
    log = folder / (mode + ".log")
    trace = folder / (mode + ".json")
    run = godot(
        site,
        log,
        "--walk",
        "--itinerary",
        names,
        "--trace",
        trace,
        *extra,
        *(["--structure"] if plain else []),
    )
    require(run.returncode == 0 and "PASS itinerary" in run.stdout, str(log))
    rows = read(trace)
    require(all(rows.get(k) for k in names.split(",")), "Missing trace")


def stops(site, folder, n):
    probes = {
        f"{x}/{side}": [x, n + side * 620, 6210, 0, -side * 1240, 0]
        for x in (64800, 69200)
        for side in (-1, 1)
    }
    path = folder / "probes.json"
    save(path, probes)
    proc = godot(site, folder / "probe.log", "--walk", "--sweep", path)
    hits = {}
    for line in proc.stdout.splitlines():
        if line.startswith("PROBE "):
            _, key, row = line.split(" ", 2)
            hits[key] = json.loads(row)
    require(hits.keys() == probes.keys(), "Missing sweep")
    return hits


def run(out, display):
    out.mkdir(parents=True)
    start = prepare(trust=True)
    town = read(start / "export/buildings/town.json")
    origin = inventory(town)
    result = {"base": {"site": start.parent.name, "stock": len(origin)}}
    base = out / "base"
    base.mkdir()
    render(start, base / "plan.html", 10000)
    render(start, base / "short.html", 9000)
    if display:
        captured(start, base, "base", None, None)
    routes = {
        "diagonal": [[65375, 39000, 2000], [70625, 25000, 2000]],
        "cloth": [[51000, 28000, 2000], [51000, 39000, 2000]],
    }
    save(base / "routes.json", routes)
    travel(start, base, "diagonal,cloth", extra=("--routes", base / "routes.json"))
    cloth = read(base / "finished.json")["cloth"]
    pointer = OUT / "current.txt"
    for key, want in EXPECT.items():
        folder = out / key
        before = pointer.read_bytes()
        t = monotonic()
        try:
            site = prepare("saffron" if key == "restore" else key, review_dir=folder)
        except ValueError:
            if not want or not (folder / "review.json").exists():
                raise
            require(pointer.read_bytes() == before, key + " changed the selection")
            site = OUT / read(folder / "review.json")["site"] / "site"
        else:
            require(not want, key + " wrongly selected")
            require(OUT / pointer.read_text().strip() == site, key + " not selected")
        report = read(folder / "review.json")
        require(
            not report["unknown"] and sorted(report["failed"]) == sorted(want),
            str(report),
        )
        p = report["plan"]
        data = read(site / "export/buildings/town.json")
        stock = inventory(data)
        if key == "saffron":
            first = stock
            initial = site
        if key == "restore":
            require(site == initial and first == stock, "Restoration")
        reference = origin if key == "saffron" else first
        diff = sorted(
            k
            for k in stock.keys() | reference.keys()
            if stock.get(k) != reference.get(k)
        )
        require(
            not any(
                k.startswith(
                    (
                        "bourse/",
                        "court/",
                        "plots#spice_0/",
                        "plots#spice_1/",
                        "plots#spice_2/",
                    )
                )
                for k in diff
            ),
            "Unrelated edit",
        )
        if key == "courtyard":
            require(
                not any(k.startswith(("plots#spice_3/", "tea/")) for k in diff),
                "Moved a fixed lease",
            )
        if key == "stranded":
            require(report["link_collider_mm"] == [1000, 0], "Missing metre")
        if key in ("void", "nick"):
            # Each perpendicular return still contributes half its width at
            # either corner. The 80 mm top and the 100 mm proxy differ.
            for role, inset in zip(RIM, (50, 0, 40)):
                gaps = (
                    [[64000 + inset, 65750], [68250, 70000 - inset]]
                    if key == "void"
                    else [[65749, 65750]]
                )
                require(report["checks"][role] == gaps, "Wrong interval for " + role)
        if key == "queue":
            require(
                all("attar/bollard" in report["checks"][k] for k in want), "Wrong turn"
            )
        if key == "canopy":
            require("resin/roof" in report["at_light"], "Wrong roof")
        if key == "recess":
            require(len(report["review"]) == 1, "Missing yard question")
        result[key] = row = dict(
            site=site.parent.name,
            stock=len(stock),
            changed=len(diff),
            failed=report["failed"],
            seconds=monotonic() - t,
        )
        save(folder / "changes.json", diff)
        if key in (
            "saffron",
            "courtyard",
            "restore",
            "queue",
            "nick",
            "void",
            "brick",
            "handoff",
        ):
            n = 29500 if key == "courtyard" else 30500
            row["sweeps"] = stops(site, folder, n)
            require(
                all(bool(v[0]) == (key != "void") for v in row["sweeps"].values()),
                str(row),
            )
        if key in ("saffron", "courtyard", "restore"):
            travel(site, folder, WALKS)
            require(
                read(folder / "finished.json")["cloth"] == cloth, "Cloth walk moved"
            )
            if key != "restore":
                travel(site, folder, WALKS, True)
        elif key in ("queue", "nick", "canopy", "brick", "void"):
            travel(site, folder, "blend,tea")
        elif key == "stranded":
            proc = godot(
                site,
                folder / "failed.log",
                "--walk",
                "--itinerary",
                "tea",
                "--trace",
                folder / "failed.json",
            )
            require(
                proc.returncode != 0 and "FAIL tea" in proc.stdout,
                "Missing travel rejection",
            )
        if display and (key in SHOTS or key == "saffron"):
            row["finished"] = captured(site, folder, key, p, report)
            if key in ("saffron", "courtyard"):
                row["plain"] = captured(site, folder, key, p, report, True)
        save(out / "sequence.json", result)
    require(prepare() == start, "Original town")
    require(OUT / pointer.read_text().strip() == start, "Original selection")
    print("PASS district")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--trust", action="store_true", required=True)
    cli.add_argument("--display", action="store_true")
    flags = cli.parse_args()
    run(flags.out.resolve(), flags.display)
