"""Measure a prepared --scale copy in fresh displayed Godot processes."""

import argparse
import json
import math
import os
from pathlib import Path
import subprocess


def summarize(rows):
    """Wall-clock process intervals in microseconds. Nearest-rank percentiles."""
    times = sorted(r["interval_us"] for r in rows)
    slowest = max(rows, key=lambda r: r["interval_us"])
    return {
        "n": len(times), "draws": sum(r["draws"] for r in rows), "elapsed_us": sum(times),
        "p95_us": times[math.ceil(len(times) * 0.95) - 1],
        "p99_us": times[math.ceil(len(times) * 0.99) - 1],
        "max_us": times[-1], "over_33_ms": sum(t > 33333 for t in times),
        "unfocused": sum(not r["focused"] for r in rows),
        "chunk_events": sum(bool(r.get("loads") or r.get("unloads")) for r in rows),
        "max_stream_us": max(r.get("stream_us", 0) for r in rows), "worst": slowest,
    }


def measure(options, direct, whole, current, prior):
    stem = ("direct" if direct else "loop") + ("-whole" if whole else "-streamed")
    trace = options.out / (stem + ".json")
    command = [os.environ.get("GODOT", "godot"), "--path", str(options.game)]
    if options.accelerated:
        command += ["--fixed-fps", "10"]
    command += ["--", "--walk", "--trace", str(trace), "--undo", str(prior)]
    if options.accelerated:
        command.append("--lockstep")
    if direct:
        command.append("--direct")
    if whole:
        command.append("--whole")
    print(stem, command, flush=True)
    result = subprocess.run(command, capture_output=True, text=True, timeout=180)
    output = result.stdout + result.stderr
    (options.out / (stem + ".log")).write_text(output, encoding="utf-8")
    if result.returncode or "ERROR:" in output or "FAIL " in output or "PASS walk " + current.name not in output:
        raise RuntimeError(output)
    route, = [json.loads(line[6:]) for line in output.splitlines() if line.startswith("ROUTE ")]
    data = json.loads(trace.read_bytes())
    assert data["whole"] == whole and route["id"] == current.name
    assert len(route["path"]) == (6 if direct else 8) and min(route["deck_by_direction"]) > 0
    assert [r["id"] for r in data["reloads"]] == [prior.name, current.name]
    phases = {}
    for phase in ("warmup", "traversal", "undo", "redo"):
        rows = [r for r in data["samples"] if r["phase"] == phase]
        phases[phase] = summarize(rows)
        print(stem, phase, json.dumps(phases[phase]), flush=True)
    missed = sum(row["draws"] != 1 for row in data["samples"])
    if missed:
        raise RuntimeError(f"{stem}: {missed} intervals without exactly one draw. "
                           "Keep the window visible and repeat in a fresh directory.")
    return {"command": command, "route": route, "scene_load_us": data["scene_load_us"],
            "renderer": data["renderer"], "adapter": data["adapter"],
            "phases": phases, "reloads": data["reloads"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path, help="play/game left by test_play.py --scale --out")
    parser.add_argument("out", type=Path, help="fresh directory for raw traces and summary")
    parser.add_argument("--route", choices=("direct", "loop", "both"), default="both")
    parser.add_argument("--accelerated", action="store_true", help="fixed 10 FPS control only")
    options = parser.parse_args()
    options.game = options.game.resolve()
    options.out = options.out.resolve()
    worlds = options.game / "worlds"
    current = worlds / (worlds / "current.txt").read_text().strip()
    if not (worlds / "bay-edit.run.json").exists() or not (current / "changes.json").exists():
        parser.error("Run test_play.py --scale --out first")
    prior = worlds / json.loads((current / "changes.json").read_bytes())["against"]["id"]
    options.out.mkdir(parents=True)
    summary = {}
    for route in ("direct", "loop"):
        if options.route not in ("both", route):
            continue
        pair = {mode: measure(options, route == "direct", mode == "whole", current, prior)
                for mode in ("whole", "streamed")}
        before, after = (run["route"] for run in pair.values())
        assert after["unloads"] > 0 and before["ticks"] == after["ticks"]
        assert all(math.dist(a, b) <= 0.05 for a, b in zip(before["path"], after["path"], strict=True))
        summary[route] = pair
        (options.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("PASS displayed route comparison")


if __name__ == "__main__":
    main()
