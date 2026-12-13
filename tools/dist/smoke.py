"""Run an unpacked Via archive as a new user, outside the source checkout."""

import argparse
import json
import os
import platform
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WINDOWS = os.name == "nt"

PYTHON_CHECK = """\
import sys
from pathlib import Path
import numpy

runtime = Path(sys.argv[1]).resolve()
assert sys.version_info[:2] == (3, 12), sys.version
assert Path(sys.prefix).resolve() == runtime, sys.prefix
assert Path(numpy.__file__).resolve().is_relative_to(runtime), numpy.__file__
assert numpy.arange(4).sum() == 6
print("Python", sys.version.split()[0], "NumPy", numpy.__version__)
"""

GODOT_CHECK = """\
extends SceneTree

func _initialize() -> void:
	var loader := preload("res://addons/via_loader/loader.gd").new()
	var world := loader.load_build(OS.get_cmdline_user_args()[0], {"features": true})
	if world == null or loader.diags.errors() > 0:
		quit(1)
		return
	var ok := world.has_node("features/ford") and world.has_node("c_0_0/ground_body")
	if ok:
		print("Loaded Ford ", world.get_meta("id"))
	world.free()
	quit(0 if ok else 1)
"""


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def read(path):
    return json.loads(path.read_bytes())


def extract(archive, scratch):
    unpack = scratch / "unpack"
    options = {} if archive.suffix == ".zip" else {"filter": "data"}
    shutil.unpack_archive(archive, unpack, **options)
    with (ROOT / "Cargo.toml").open("rb") as manifest:
        version = tomllib.load(manifest)["workspace"]["package"]["version"]
    system = {"Darwin": "macos", "Windows": "windows", "Linux": "linux"}[platform.system()]
    machine = platform.machine().lower()
    arch = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}[machine]
    name = f"via-v{version}-{system}-{arch}"
    require(list(unpack.iterdir()) == [unpack / name], f"Expected one archive root named {name}")
    bundle = (unpack / name).rename(scratch / "Via \u03c0")
    marker = read(bundle / "via-distribution.json")
    expected = {"format": "via-distribution-1", "version": version, "os": system, "arch": arch}
    require(expected.items() <= marker.items(), f"Expected distribution metadata {expected}")
    return bundle, version


def isolated_env(home):
    home.mkdir()
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "TMPDIR": str(home)}
    if WINDOWS:
        system = Path(os.environ["SystemRoot"])
        env.update(
            SYSTEMROOT=str(system), WINDIR=str(system), PATH=str(system / "System32"),
            COMSPEC=str(system / "System32/cmd.exe"), TEMP=str(home), TMP=str(home),
            USERPROFILE=str(home), APPDATA=str(home / "Roaming"), LOCALAPPDATA=str(home / "Local"),
        )
    return env


def smoke(bundle, version, work, godot):
    env = isolated_env(work / "home")
    via = bundle / "bin" / ("via.exe" if WINDOWS else "via")

    def run(*args):
        result = subprocess.run(
            args, cwd=work, env=env, check=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=180, encoding="utf-8", errors="replace",
        )
        require(result.returncode == 0, f"{args} exited {result.returncode}\n{result.stdout}")
        return result.stdout.strip()

    def build(world, out, *args):
        run(via, "build", world, "--out", out, *args)
        run(via, "check", out)
        return read(out / "diagnostics.json")

    def trusted(case, lint):
        source = ROOT / "spec/cases" / case / "world.toml"
        folder = work / source.parent.name
        first = not folder.exists()
        if first:
            folder.mkdir()
        else:
            # Only the test project's outputs are removed. Trust lives in the user profile.
            shutil.rmtree(folder / ".via")
            shutil.rmtree(folder / "build")
        world = shutil.copyfile(source, folder / "world.toml")
        if first:
            run(via, "trust", world, "--yes")
        out = folder / "build"
        doc = build(world, out)
        require(any(r["step"] == lint and r["ran"] for r in doc["lints"]), f"{case}: {doc}")
        return out, doc["diagnostics"]

    actual = run(via, "--version")
    require(actual == f"via {version}", f"Unexpected CLI version {actual!r}")
    runtime = bundle / "runtime/python"
    python = runtime / ("python.exe" if WINDOWS else "bin/python3.12")
    print(actual, run(python, "-I", "-B", "-c", PYTHON_CHECK, runtime), flush=True)
    cavern = bundle / "bin" / ("via-cavern.cmd" if WINDOWS else "via-cavern")
    require("--packgen" in run(cavern, "--help"), "Missing via-cavern help")

    ford = shutil.copytree(bundle / "examples/ford", work / "ford")
    run(via, "pack", "check", ford / "packs/primitive_large.toml")
    base, moved = work / "base", work / "moved"
    doc = build(ford / "world.toml", base)
    require(any(r["step"] == "checks" and not r["ran"] for r in doc["lints"]),
            f"Expected the optional Ford lint to be skipped: {doc}")
    require(any(r["code"] == "protocol.untrusted_skipped" and r["severity"] == "warning"
                for r in doc["diagnostics"]), f"Missing optional lint warning: {doc}")
    build(ford / "world.toml", moved, "--change", "downstream", "--against", base)
    changes = read(moved / "changes.json")
    baseline = read(base / "manifest.json")["id"]
    require(changes["against"] and changes["against"]["id"] == baseline, "Wrong Ford baseline")
    require(any(e["name"] == "ford" and "moved" in e["what"] for e in changes["entries"]),
            "Ford did not move downstream")

    _, reach = trusted("surfaces/reach_cut", "reach")
    walked = {"held": 3, "pairs": 3, "pieces": 3, "surfaces": 1}
    require(any(r["code"] == "step.reach.walked" and walked.items() <= r["data"].items()
                for r in reach), f"Unexpected reach result: {reach}")
    terrain, facts = trusted("derived/terrain_holds", "facts")
    report = read(terrain.with_suffix(".run.json"))
    ran = {n["id"] for n in report["nodes"] if n["status"] == "ran"}
    require({"step:terrain", "step:facts"} <= ran, "Terrain workers did not run")
    features = read(terrain / "features.json")["features"]
    course = next((f for f in features if f["name"] == "terrain#river_course"), {})
    require(course.get("kind") == "terrain_course"
            and course["attrs"]["ends"] == "sea", f"Unexpected course: {course}")
    require(not any(r["code"].startswith("step.facts.") for r in facts), f"Terrain facts: {facts}")

    # Changing the installation path must not reset trust or bind a project to
    # the old location. Force a new worker process and cold rebuild at each path.
    original = bundle
    terrain_id = read(terrain / "manifest.json")["id"]
    for location in (work / "alternate", original):
        bundle = bundle.rename(location)
        via = bundle / "bin" / via.name
        rebuilt, _ = trusted("derived/terrain_holds", "facts")
        require(read(rebuilt / "manifest.json")["id"] == terrain_id, "Relocation changed the build")

    if godot:
        project = work / "game"
        addon = Path("addons/via_loader")
        shutil.copytree(bundle / "integrations/godot" / addon, project / addon)
        (project / "project.godot").write_text("config_version=5\n", encoding="utf-8")
        (project / "smoke.gd").write_text(GODOT_CHECK, encoding="utf-8")
        output = run(godot.resolve(), "--headless", "--path", project, "--script",
                     "res://smoke.gd", "--", moved)
        expected = "Loaded Ford " + read(moved / "manifest.json")["id"]
        require(expected in output.splitlines() and "ERROR:" not in output, f"Godot: {output}")
        print(expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--godot", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="via-") as tmp:
        scratch = Path(tmp).resolve()
        require(not scratch.is_relative_to(ROOT), "Choose a temporary folder outside the checkout")
        bundle, version = extract(args.archive, scratch)
        smoke(bundle, version, scratch, args.godot)
    print(f"PASS {args.archive.name}")


if __name__ == "__main__":
    main()
