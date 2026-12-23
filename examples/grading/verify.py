"""Replay a site lift, optionally the village and both town junctions. Run from this checkout."""

import argparse
import json
from pathlib import Path
import subprocess
import time

from measure import review

EXAMPLES = Path(__file__).resolve().parents[1]


def build(via, root, world, stage, changes=(), against=None, reject=False):
    source = EXAMPLES / world / "world.toml"
    out = root / stage / world
    out.parent.mkdir(parents=True, exist_ok=True)
    store = root / ("fresh" if stage == "clean" else "store") / world
    args = [via, "build", source, "--out", out, "--store", store, "--json",
            "--threads", "1" if stage == "clean" else "4"]
    if against:
        args.extend(["--against", root / against / world])
    for change in changes:
        args.extend(["--change", change])
    start = time.perf_counter()
    run = subprocess.run(args, capture_output=True, text=True)
    elapsed = time.perf_counter() - start
    out.with_suffix(".json").write_text(run.stdout, encoding="utf-8")
    out.with_suffix(".stderr").write_text(run.stderr, encoding="utf-8")
    if run.returncode != int(reject):
        raise RuntimeError(f"{world}/{stage} exited {run.returncode}\n{run.stderr}")
    report = json.loads(run.stdout)
    if reject:
        assert any(d["code"] == "step.sections.profile" and d["subject"] == "feature.service"
                   for d in report["diagnostics"]), report
        return
    subprocess.run([via, "check", out], check=True)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    print(world, stage, manifest["id"], f"{elapsed:.3f} s", report["counts"], flush=True)
    return manifest


def replay(via, root, world):
    changes = ["raise_site" if world == "grading" else "grade"]
    base = build(via, root, world, "before")
    edit = build(via, root, world, "after", changes, "before")
    clean = build(via, root, world, "clean", changes)
    assert edit["id"] != base["id"] and edit["id"] == clean["id"], world
    if world == "grading":
        build(via, root, world, "bad", ["intrude"], "after", reject=True)
    if world == "example":
        move = EXAMPLES / world / "changes/move_beck.toml"
        build(via, root, world, "bank", [move], "before")
        build(via, root, world, "moved", [move, *changes], "after")
    back = build(via, root, world, "back", against="after")
    assert back["id"] == base["id"], world


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--via", default="via")
    parser.add_argument("--out", type=Path, required=True, help="a new directory")
    parser.add_argument("--towns", action="store_true", help="also replay the larger examples")
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    replay(args.via, args.out, "grading")
    if args.towns:
        build(args.via, args.out, "ford", "before")
        for world in ("example", "quay", "townland"):
            replay(args.via, args.out, world)
    review(args.out, args.towns)


if __name__ == "__main__":
    main()
