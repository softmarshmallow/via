"""Rebuild a clean copy, compare five edits and run sequential native checks."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from importlib import metadata
from pathlib import Path
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from review import CAP, check_cap, compare, read, require

CASES = {
    "fairlead": ("capstone", "quay-edge,towpath"),
    "open": ("passage", "shop,from-dyers,arcade"),
    "balcony": ("balcony", "arcade,roof"),
    "pole": ("poles", "slope-gate,high-road"),
    "bridge": ("timber", "footbridge,towpath"),
}
BASE = "roof,under-gallery,under-arch,high-road,steps,slope-gate,footbridge,towpath,quay-edge,breakwater,shipwright,dyers,arcade,outside,survey,tenants,weaver,porch,exchange,landing,tenants-plain,weaver-plain,porch-plain,exchange-plain,landing-plain"
OVERVIEW = "vault,market,dock,shops,court,link,roof,plan,channel,quay,yard,light,dyers,span,abbey,north,returns,terrace,inn,service,crane,gantry,upper,arrival,map,guild,fountain,customs,waterside,belfry,vineyard,stonework,awning,arcades,fivefoot,cart,weigh,joinery,stairhouse,inspect"
STUDY = "customs,market,fivefoot,stonework,guild,arcades,roof,upper,weigh,joinery,belfry,light,yard,dyers,terrace,inspect"
MATCHED = ",".join(v[0] for v in CASES.values())


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def verify(work, out, display):
    py = [sys.executable, "-IB"]
    engine = os.environ.get("GODOT", "godot")
    env = os.environ.copy()
    env.pop("VIA_DEV_STORE", None)
    report = {
        "python": sys.version,
        "libvia": metadata.version("libvia"),
        "builds": {},
        "seconds": {},
        "edits": {},
        "walks": {},
        "views": {},
        "inventory": {},
        "failures": {},
    }

    def run(tag, command, marker="", negative=False):
        started = monotonic()
        process = subprocess.run(
            command,
            cwd=work,
            env=env,
            text=True,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=180,
        )
        report["seconds"][tag] = round(monotonic() - started, 3)
        log = process.stdout
        (out / (tag + ".log")).write_text(log, encoding="utf-8")
        require(
            process.returncode == (1 if negative else 0)
            and marker in log
            and "ERROR:" not in log,
            f"{tag} failed. See {out}/{tag}.log\n{log[-700:]}",
        )
        return log

    def build(tag, *args):
        line = run("build-" + tag, py + ["prepare.py", *args], "'error': 0")
        path = work / "game/builds"
        site = path / (path / "current.txt").read_text().strip()
        require(site.parent.name in line, "Stale selection")
        report["builds"][tag] = site.parent.name
        if tag in CASES:
            doc = json.loads((site / "changes.json").read_bytes())
            require(
                doc["against"]["id"] == report["builds"]["base"],
                f"Wrong baseline {tag}",
            )
            (out / (tag + "-via.json")).write_text(
                json.dumps(doc, indent=2) + "\n", encoding="utf-8"
            )
        return site

    def walk(tag, names=BASE):
        args = [] if names == BASE else ["--quick", names]
        if tag == "undo":
            args.append("--reload")
        log = run(
            "walk-" + tag,
            [
                engine,
                "--headless",
                "--path",
                "game",
                "--fixed-fps",
                "60",
                "--quit-after",
                "40000",
                "--",
                "--walk",
                *args,
            ],
            "PASS walk",
        )
        if tag == "undo":
            require("PASS reload" in log, "Reload key")
        routes = {}
        for row in log.splitlines():
            if row.startswith("Kit inventory "):
                report["inventory"][tag] = json.loads(
                    row.removeprefix("Kit inventory ")
                )
            if row.startswith("PASS route "):
                _, _, name, values = row.split(" ", 3)
                routes[name] = json.loads(values)
        require(
            tag in report["inventory"]
            and "PASS pick" in log
            and "PASS detail" in log
            and "PASS cap" in log
            and "PASS controls" in log
            and set(routes) == set(names.split(",")),
            f"Missing checks {tag}",
        )
        for name, owner in (
            ("roof", "court/exit"),
            ("footbridge", "footbridge"),
            ("high-road", "viaduct"),
            ("steps", "terrace"),
            ("breakwater", "quay"),
        ):
            if name in routes:
                require(owner in routes[name]["support"], f"Missed {owner}")
        report["walks"][tag] = routes
        print("PASS", tag, len(routes), "walks", flush=True)

    def shots(tag, keys):
        if not display:
            return
        log = run(
            "display-" + tag,
            [
                engine,
                "--path",
                "game",
                "--quit-after",
                "450",
                "--",
                "--views",
                str(out / tag),
                "--shots",
                keys,
                *(["--structure"] if tag == "structure" else []),
            ],
            "PASS views",
        )
        if tag == "base":
            require("market/stall1_2/finish/scales/stem" in log, "Missing trim pick")
        if tag == "structure":
            require(
                "market/stall1_2/finish/scales/stem" not in log, "Hidden part selected"
            )
        report["views"][tag] = {
            key: digest(out / tag / (key + ".png")) for key in keys.split(",")
        }

    report["godot"] = run("version", [engine, "--version"]).strip()
    run("tests", py + ["test_site.py"], "OK")
    site = build("base", "--trust")
    base = read(site)
    walk("base")
    shots("base", MATCHED + "," + OVERVIEW)
    shots("structure", STUDY)
    if display:
        for key, sha in report["views"]["structure"].items():
            require(sha != report["views"]["base"][key], f"No visible trim at {key}")
    for label, (key, routes) in CASES.items():
        result = read(build(label, "--change", label))
        diff = compare(base, result, label)
        report["edits"][label] = diff
        if label == "fairlead":
            rows = {
                k.split("/")[-1]: v
                for k, v in result["parts"].items()
                if k.startswith(CAP + "top/")
            }
            for defect, problem in (
                ("double", "Competing deck faces"),
                ("lift", "Cap not seated"),
                ("gap", "Incomplete lid"),
            ):
                broken = {k: v.copy() for k, v in rows.items()}
                if defect == "double":
                    broken["lid"] = base["parts"][CAP + "top/lid"]
                elif defect == "lift":
                    broken["insert"][4] += 0.001
                else:
                    broken["cut0"][5] -= 0.002
                try:
                    check_cap(broken, True)
                except ValueError as error:
                    require(problem in str(error), f"Unexpected failure {error}")
                    report["failures"][defect] = str(error)[:340]
                    print("PASS caught", defect, problem, flush=True)
                else:
                    raise AssertionError("Missed " + defect)
        print(
            label,
            {k: len(v) if isinstance(v, list) else v for k, v in diff.items()},
            flush=True,
        )
        walk(label, routes)
        shots(label, key)
        if display:
            require(
                report["views"]["base"][key] != report["views"][label][key],
                f"No visual change {key}",
            )
        require(build("undo-" + label) == site, f"Undo failed {label}")
    run("bad-span", py + ["prepare.py", "--change", "bad_span"], "step.spans.fit", True)
    require(
        (work / "game/builds/current.txt").read_text().strip()
        == site.parent.name + "/site",
        "Bad selection",
    )
    report["failures"]["bad_span"] = "step.spans.fit"
    broken = read(build("blocked", "--change", "blocked"))
    compare(base, broken, "blocked")
    log = run(
        "obstruction",
        [
            engine,
            "--headless",
            "--path",
            "game",
            "--quit-after",
            "500",
            "--fixed-fps",
            "60",
            "--",
            "--walk",
            "--quick",
            "roof",
        ],
        "FAIL roof leg 1 blocked",
        True,
    )
    require("gate/fallen" in log, "Wrong obstruction")
    report["failures"]["blocked"] = "gate/fallen"
    require(build("undo") == site, "Failed to restore base")
    read(site)
    walk("undo", "roof,arcade,slope-gate,footbridge,towpath,quay-edge")
    require(
        report["inventory"]["undo"] == report["inventory"]["base"],
        "Inventory changed on undo",
    )
    shots("undo", MATCHED)
    if display:
        report["same_png"] = {
            k: report["views"]["base"][k] == v
            for k, v in report["views"]["undo"].items()
        }
    (out / "summary.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    if display:
        require(
            all(report["same_png"].values()),
            "Review nonidentical undo captures in summary.json",
        )
    print("PASS Bellport", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--trust",
        action="store_true",
        required=True,
        help="Run reviewed Bellport steps in a temporary copy",
    )
    parser.add_argument(
        "--out", type=Path, required=True, help="New report folder outside the example"
    )
    parser.add_argument(
        "--display",
        action="store_true",
        help="Also run Godot with a display and save PNGs",
    )
    args = parser.parse_args()
    output = args.out.resolve()
    require(not output.is_relative_to(HERE), "Choose a folder outside the example")
    output.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="bellport-") as tmp:
        copy = Path(tmp) / "bellport"
        shutil.copytree(
            HERE,
            copy,
            ignore=shutil.ignore_patterns(
                ".via",
                ".venv",
                "builds",
                "addons",
                ".godot",
                "*.uid",
                "__pycache__",
                "*.import",
            ),
        )
        verify(copy, output, args.display)
