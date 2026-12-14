"""Build independent edits and restore each from the installed wheel. See ARCHITECTURE.md."""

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
import architecture_review as study
from review import require

WALKS = "tenants,weaver,porch,exchange,landing,tenants-plain,weaver-plain,porch-plain,exchange-plain,landing-plain"
VIEWS = "spice,counter,tenants,copper,hinge,valley,minster,rose,precinct,linen,pier,bourse,salt,sluice,piles,shutters,parlour,screen,needle,pass,work,joint,silk,loge,bed,outlet,loom,hall"


def measure(work, out, display):
    py = [sys.executable, "-IB"]
    engine = os.getenv("GODOT", "godot")
    env = os.environ.copy()
    env.pop("VIA_DEV_STORE", None)
    report = {
        "builds": {},
        "seconds": {},
        "trial": {},
        "restored": {},
        "walks": {},
        "faults": {},
    }
    builds = work / "game/builds"

    def record():
        (out / "summary.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n"
        )

    def run(name, command, expect="", negative=False):
        start = monotonic()
        t = subprocess.run(
            command,
            check=False,
            env=env,
            cwd=work,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=180,
        )
        report["seconds"][name] = round(monotonic() - start, 4)
        (out / (name + ".log")).write_text(t.stdout)
        require(
            (t.returncode != 0) == negative
            and expect in t.stdout
            and "SCRIPT ERROR" not in t.stdout
            and "ERROR:" not in t.stdout,
            f"{name} failed, check its log. {t.stdout[-540:]}",
        )
        return t.stdout

    def site():
        return builds / (builds / "current.txt").read_text().strip()

    def build(key, args=()):
        log = run("build-" + key, py + ["prepare.py", *args], "'error': 0")
        path = site()
        identity = path.parent.name
        require(identity in log, "Stale pointer")
        report["builds"][key] = identity
        if key in study.CASES:
            doc = json.loads((path / "changes.json").read_bytes())
            require(doc["against"]["id"] == report["builds"]["base"], "Stale changes")
            (out / (key + "-via.json")).write_text(json.dumps(doc, indent=2) + "\n")
        start = monotonic()
        check = study.inspect(path)
        report["seconds"]["inspect-" + key] = round(monotonic() - start, 4)
        return check

    def walk(key, names=WALKS, blocked=False):
        cmd = [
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
        ]
        if names:
            cmd += ["--quick", names]
        if key == "restore":
            cmd += ["--reload"]
        log = run(
            "walk-" + key, cmd, "FAIL exchange leg" if blocked else "PASS walk", blocked
        )
        if blocked:
            require("bourse/arch/crossing/bar" in log, "Wrong obstruction")
            return
        routes = {
            line.split(" ", 3)[2]: json.loads(line.split(" ", 3)[3])
            for line in log.splitlines()
            if line.startswith("PASS route ")
        }
        require(
            set((names or WALKS).split(",")) <= routes.keys() and "PASS detail" in log,
            "Skipped approach",
        )
        if not names:
            require("survey" in routes and "PASS controls" in log, "Missing survey")
        if key == "restore":
            require("PASS reload" in log, "Reload was not tested")
        report["walks"][key] = routes

    def view(key, shots):
        if display:
            run(
                "view-" + key,
                [
                    engine,
                    "--path",
                    "game",
                    "--",
                    "--views",
                    str(out / key),
                    "--shots",
                    shots,
                ],
                "PASS views",
            )
            return {
                k: hashlib.sha256((out / key / (k + ".png")).read_bytes()).hexdigest()
                for k in shots.split(",")
            }
        return {}

    run("tests", py + ["test_architecture.py"], "OK")
    base = build("base", ["--trust"])
    report["base"] = base[0]
    walk("base", None)
    view("base", VIEWS)
    # A duplicate surface is a failure even when both records would be in one batch.
    bad = base[1].copy()
    bad["salt/plank_error"] = bad["salt/plank0"]
    try:
        study.owned(bad)
    except ValueError as e:
        require("Competing wearing" in str(e), "Unexpected rejection")
        report["faults"]["duplicate"] = str(e)
    else:
        raise ValueError("Double plank accepted")
    record()
    for key, (shot, _) in study.CASES.items():
        print("Checking", key, flush=True)
        # Compare the very same first frame after startup in all three processes.
        reference = view("prior-" + key, shot)
        after = build(key, ["--change", key])
        delta = study.compare(base, after, key)
        (out / (key + "-members.json")).write_text(json.dumps(delta, indent=2) + "\n")
        row = {k: len(v) if isinstance(v, list) else v for k, v in delta.items()}
        report["trial"][key] = {**row, "checks": after[0], "view": shot}
        walk(key)
        proof = view(key, shot)
        if display:
            require(proof[shot] != reference[shot], f"No visible edit at {shot}")
        restored = build("undo-" + key)
        require(
            restored[:3] == base[:3]
            and study.np.array_equal(restored[3], base[3])
            and report["builds"]["undo-" + key] == report["builds"]["base"],
            "Incomplete undo " + key,
        )
        restored_png = view("undo-" + key, shot)
        if display and restored_png[shot] != reference[shot]:
            print("REVIEW rendered difference after restoration", key, flush=True)
        report["restored"][key] = {
            "build": True,
            "members": True,
            "ground": True,
            "png": restored_png == reference if display else None,
        }
        record()
    run("reject", py + ["prepare.py", "--change", "narrow"], "Exchange span", True)
    require(
        site().parent.name == report["builds"]["base"], "Rejected input was selected"
    )
    report["faults"]["narrow"] = "rejected before selection"
    report["faults"]["bar"] = build("shut", ["--change", "shut"])[0]["passages"][
        "crossing"
    ]
    walk("shut", "exchange", True)
    require(
        build("restore")[:3] == base[:3]
        and report["builds"]["restore"] == report["builds"]["base"],
        "Restore failed",
    )
    walk("restore", None)
    record()
    print("PASS builds and walks", out)
    if any(row["png"] is False for row in report["restored"].values()):
        raise SystemExit("Review rendered undo differences in summary.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trust", action="store_true", required=True)
    parser.add_argument("--display", action="store_true")
    args = parser.parse_args()
    target = args.out.resolve()
    require(
        not target.is_relative_to(ROOT), "Choose an output directory outside Bellport"
    )
    target.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        dest = Path(tmp) / "port"
        shutil.copytree(
            ROOT,
            dest,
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
        measure(dest, target, args.display)
