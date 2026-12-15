"""Exercise a clean copy against one installed libvia. No checkout imports."""

import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
GODOT = os.environ.get("GODOT", "godot")
SETUP = [sys.executable, "-IB", "prepare.py"]


def run(args, cwd, marker, *, fails=False, store=None):
    proc = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          env=None if store is None else dict(os.environ, VIA_DEV_STORE=store),
                          text=True, timeout=150)
    print(proc.stdout, end="", flush=True)
    if ((proc.returncode != 0) != fails or marker not in proc.stdout
            or "SCRIPT ERROR:" in proc.stdout or "ERROR:" in proc.stdout):
        raise RuntimeError(f"expected {marker!r} from {args}, got {proc.returncode}")
    return proc.stdout


def read(path):
    return json.loads(path.read_bytes())


def selected(work):
    data = work / "game/worlds"
    return data / (data / "current.txt").read_text().strip()


def inspect(folder, *, moved=False, longer=False):
    import numpy as np

    m = read(folder / "manifest.json")
    assert folder.name == m["id"]
    names = (folder / m["instances"]["names"]).read_text().splitlines()
    columns = [np.load(folder / m["instances"][k]) for k in ("x", "y", "z", "face")]
    positions = {n: (x / 1000, y / 1000, float(z), bearing / 1000)
                 for n, x, y, z, bearing in zip(names, *columns, strict=True)}
    assert len(positions) == len(names) == m["instances"]["count"]
    bays = {n: p for n, p in positions.items() if n.startswith("bays#")}
    assert bays == {f"bays#r{i}": (17.5 + i * 3, 34, 3, 0) for i in range(4 if moved or longer else 3)}
    y = 36 if moved else 28
    assert positions["bracket"] == (64, y + 2, 3.5, 0)
    assert all(positions[f"{side}#r{i}"] == (55 + i * 2, y + offset, 3.5, 90)
               for side, offset in (("north", 2.25), ("south", -2.25)) for i in range(10))
    f = {item["name"]: item for item in read(folder / m["features"])["features"]}
    assert f["west"]["points"][-1] == f["bridge"]["points"][0] == [54, y, 3.5]
    assert f["east"]["points"][0] == f["bridge"]["points"][-1] == [74, y, 3.5]
    assert f["crossing"]["at"] == [64, y, 3.5]
    x, turn = (230, 218) if m["frame"]["extent"][2] == 256 else (108, 100)
    assert f["overlook"]["at"][:2] == [x, 28]
    assert positions["homeward"] == (x + 2, 28, f["overlook"]["at"][2], 90)
    assert len(f["east"]["points"]) == 2
    back = f["return_lane"]["points"]
    assert back[0] == f["overlook"]["at"] == f["east"]["points"][-1]
    assert back[-1] == f["bridge"]["points"][-1]
    assert [p[:2] for p in back[1:-1]] == [[turn, 15], [86, 15]]
    assert {meet["a"]: (meet["b"], meet["gap"]) for meet in read(folder / m["meets"])["meets"]} == {
        "west.end": ("bridge.start", 0), "east.start": ("bridge.end", 0),
        "east.end": ("overlook", 0), "return_lane.start": ("overlook", 0),
        "return_lane.end": ("bridge.end", 0)}

    # Check the labels and vectors the player sees, and the raster under each segment.
    atlas = folder / m["exports"]["map"]["folder"]
    labels = read(atlas / "labels.json")["labels"]
    assert {label["key"]: (label["text"], label["at"]) for label in labels} == {
        k: (f[k]["attrs"]["label"], f[k]["at"][:2])
        for k in ("workshop", "crossing", "overlook", "return_turn")}
    assert f["return_turn"]["attrs"]["label"] == "Return path"
    tx, ty = f["return_turn"]["at"][:2]
    assert 86 < tx < turn and ty == 15
    ways = {way["name"]: way for way in read(atlas / "vectors.json")["ways"]}
    meta = read(atlas / "map.json")
    assert meta["transform"]["affine"] == [[1, 0, 0], [0, 1, 0]]
    classes = {c["name"]: c["id"] for c in meta["classes"]}
    ground = np.load(atlas / "ground.npy")
    trees = np.array([p[:2] for name, p in positions.items() if name.startswith("grove#")])
    for name in ("west", "bridge", "east", "return_lane"):
        kind = "bridge" if name == "bridge" else "lane"
        points = np.array(f[name]["points"])[:, :2]
        assert ways[name]["class"] == kind and ways[name]["points"] == points.tolist()
        for a, b in zip(points, points[1:]):
            col, row = ((a + b) / 2).astype(int)
            assert ground[row, col] == classes["way:" + kind]
            # Measure the actual tree origins against every lane segment after realignment.
            if kind == "lane":
                d = b - a
                t = np.clip((trees - a) @ d / (d @ d), 0, 1)
                assert np.linalg.norm(trees - a - t[:, None] * d, axis=1).min() >= 4.99
    return positions


def routes(log):
    return [json.loads(line[6:]) for line in log.splitlines() if line.startswith("ROUTE ")]


def check_walk(row, folder, direct):
    features = read(folder / read(folder / "manifest.json")["features"])["features"]
    f = {item["name"]: item for item in features}
    a, b = f["bridge"]["points"]
    back = [b] if direct else f["return_lane"]["points"][1:]
    stops = [a, b, f["overlook"]["at"], *back, a, f["workshop"]["at"]]
    assert row["id"] == folder.name and min(row["deck_by_direction"]) > 0
    assert row["return"] == ("direct" if direct else "return_lane")
    for (x, _, z), (east, north, _) in zip(row["path"], stops, strict=True):
        assert (x - east)**2 + (z + north)**2 < 0.16**2


def edit_work(folder, manifest, changed):
    report = folder.with_suffix(".run.json")
    shutil.copyfile(report, folder.parent / "bay-edit.run.json")
    data = read(report)
    assert data["format"] == "via-run-0" and data["build"]["id"] == folder.name
    windows = {(i, j, right + 1, top + 1): chunk["at"] for chunk in manifest["chunks"]
               for i, j, right, top in [chunk["posts"]]}
    fields = Counter()
    unchanged = Counter()
    for node in data["nodes"]:
        if node["family"] == "field":
            window = tuple(map(int, node["id"].split("/w:")[-1].split(".")))
            fields[node["status"]] += 1
            if windows[window] not in changed:
                unchanged[node["status"]] += 1
    print("Compiler totals", data["totals"], "field nodes", dict(fields),
          "field nodes on unchanged chunks", dict(unchanged))


def compare_stops(whole, streamed):
    # The centimetre display can round sub-millimetre differences in either direction.
    assert len(whole["stops"]) == len(whole["path"]) == len(streamed["path"])
    for i, (a, b) in enumerate(zip(whole["stops"], streamed["stops"], strict=True)):
        assert len(a) == len(b) == 4 and a[3] == b[3], (i, a, b)
        assert math.dist(a[:3], b[:3]) <= 0.001, (i, a, b)


def scale(work, godot, store):
    print("Scale", platform.system(), platform.machine(), flush=True)
    large = [*SETUP, "--change", "large"]
    run([*large, "--cold"], work, "Ready")
    base = selected(work)
    before = inspect(base)
    run(large, work, "Ready", store=store)
    assert selected(work) == base
    run(large, work, "Ready", store=store)
    assert selected(work) == base
    edit = [*large, "--change", "longer"]
    run(edit, work, "Ready", store=store)
    moved = selected(work)
    after = inspect(moved, longer=True)
    assert before.items() <= after.items() and after.keys() - before.keys() == {"bays#r3"}
    old, new = [read(b / "manifest.json") for b in (base, moved)]
    changed = [c["at"] for c, p in zip(old["chunks"], new["chunks"], strict=True) if c["digest"] != p["digest"]]
    print("Scale edit", old["frame"]["extent"], len(before), "->", len(after),
          "placements, added bays#r3, changed chunks", changed, "of", len(new["chunks"]))
    assert 0 < len(changed) < len(new["chunks"])
    edit_work(moved, new, changed)
    run([*edit, "--cold"], work, "Ready")
    assert selected(work) == moved
    walks = [run([*godot, *flags], work, "PASS walk")
             for flags in (["--whole"], [], ["--reload-bays", base])]
    results = [routes(log)[0] for log in walks]
    for result in results:
        check_walk(result, moved, False)
    assert results[1]["unloads"] > 0
    for result in results[1:]:
        compare_stops(results[0], result)
    reloads = [json.loads(line.removeprefix("Reloaded chunks ")) for line in walks[-1].splitlines()
               if line.startswith("Reloaded chunks ")]
    assert len(reloads) == 2
    for report in reloads:
        assert sorted(report["made"]) == sorted(changed)
        assert len(report["kept"]) + len(report["made"]) == len(new["chunks"]) and not report["dropped"]
    # Retain the original 420 m route as a separate whole/streamed comparison.
    direct = [routes(run([*godot, "--direct", *flags], work, "PASS walk"))[0]
              for flags in (["--whole"], [])]
    for result in direct:
        check_walk(result, moved, True)
    compare_stops(*direct)


def exercise(work, options):
    shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(
        ".via", ".godot", ".venv", "__pycache__", "addons", "worlds", "*.uid"))
    godot = [GODOT, "--path", "game", "--fixed-fps", "10" if options.display else "60",
             "--quit-after", "6500"]
    if not options.display:
        godot.append("--headless")
    godot.extend(["--", "--walk"])

    def review_sills(label):
        if options.surfaces:
            command = [sys.executable, "-IB", "review_surfaces.py", "--out", work.parent / label]
            if options.display:
                command.append("--display")
            run(command, work, "PASS final workshop surfaces")

    run([*SETUP, "--trust"], work, "Ready")
    base = selected(work)
    before = inspect(base)
    review_sills("base-sills")
    run([*SETUP, "--change", "move"], work, "Ready")
    moved = selected(work)
    after = inspect(moved, moved=True)
    review_sills("moved-sills")
    assert before["lantern"] != after["lantern"]
    assert read(moved / "changes.json")["against"]["id"] == base.name
    assert read(base / "manifest.json")["files"] != read(moved / "manifest.json")["files"]
    # Exercise compiler refusal against the actual active copy, then correct and restore it.
    world = work / "world.toml"
    source = world.read_bytes()
    world.write_bytes(source.replace(b'deck_z = 3.5', b'deck_z = ]'))
    run(SETUP, work, "world.toml:44:10", fails=True)
    assert selected(work) == moved
    # This second source compiles and passes via check but would break the player spawn.
    world.write_bytes(source.replace(b"[feature.workshop]", b"[feature.shop]"))
    run(SETUP, work, "restore the point [feature.workshop]", fails=True)
    assert selected(work) == moved
    run(godot, work, "PASS walk " + moved.name)
    world.write_bytes(source)
    run(SETUP, work, "Ready")
    assert selected(work) == base and inspect(base) == before
    review_sills("undo-sills")
    if options.surfaces:
        for file in ("faces.json", "findings.json"):
            assert read(work.parent / "base-sills" / file) == read(work.parent / "undo-sills" / file)
    views = []
    if options.display:
        folder = work.parent / "views"
        folder.mkdir()
        views = ["--views", folder]
    for direct in (False, True):
        flags = ["--direct"] if direct else views
        replay = run([*godot, "--replay", moved, *flags], work, "PASS walk")
        rows = routes(replay)
        for row, expected in zip(rows, (base, moved, base), strict=True):
            check_walk(row, expected, direct)
        assert rows[0]["path"] == rows[2]["path"]
    if options.display:
        for view in ("approach", "on_bridge", "entrance", "look_back", "homeward", "map"):
            hashes = [hashlib.sha256((folder / f"{label}-{view}.png").read_bytes()).hexdigest()
                      for label in ("base", "moved", "restored")]
            print(view, *hashes)
            assert hashes[0] != hashes[1] and hashes[0] == hashes[2]
    else:
        run([*godot, "--obstruction"], work, "blocked by bracket", fails=True)
        run([*godot, "--visual-only"], work, "PASS walk")
    if options.scale:
        # Repeating the benchmark must not warm the measured edit before this trial.
        parent = Path(os.environ.get("VIA_DEV_STORE", work / ".via"))
        parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent, prefix="scale-") as store:
            scale(work, godot, store)
    print("PASS Alder Crossing")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--display", action="store_true")
    parser.add_argument("--scale", action="store_true")
    parser.add_argument("--surfaces", action="store_true", help="review the bound sills with the new wheel")
    parser.add_argument("--out", type=Path, help="keep the clean copy, builds and views in a new directory")
    opts = parser.parse_args()
    if opts.out:
        if opts.out.resolve().is_relative_to(ROOT):
            parser.error("--out must be outside the example directory copied for the test")
        opts.out.mkdir(parents=True)
        exercise(opts.out.absolute() / "play", opts)
    else:
        with tempfile.TemporaryDirectory(prefix="Alder test ") as scratch:
            exercise(Path(scratch) / "play", opts)
