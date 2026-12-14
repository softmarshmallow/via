"""Install this interpreter's Via reader and prepare a checked scene without touching game edits."""

import argparse
from importlib.util import find_spec
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

import via

ROOT = Path(__file__).resolve().parent
GAME = ROOT / "game"
DATA = GAME / "worlds"
LOADER = GAME / "addons/via_loader"
CLI = [sys.executable, "-IB", "-m", "via"]


def install_reader():
    source = via.runtime_path() / "integrations/godot/addons/via_loader"
    if not LOADER.exists():
        shutil.copytree(source, LOADER)
    for path in source.iterdir():
        if not (LOADER / path.name).is_file() or (LOADER / path.name).read_bytes() != path.read_bytes():
            raise SystemExit(f"{LOADER / path.name} differs from this wheel. Save edits and use a fresh copy.")


def build(world, out, store, changes, against):
    start = time.monotonic()
    if find_spec("via.host") is not None:
        from via import host

        result = host.build(world, out=out, store=store, changes=changes, against=against, timeout=90)
        manifest = result.manifest
        diagnostics = result.diagnostics
        print("via.host", diagnostics["counts"])
    else:
        # libvia 1.0.0a1 compatibility. The launcher replaces its parent on POSIX.
        command = [*CLI, "build", world, "--out", out, "--store", store]
        for change in changes:
            command.extend(["--change", change])
        if against:
            command.extend(["--against", against])
        subprocess.run(command, check=True, timeout=90)
        subprocess.run([*CLI, "check", out], check=True, timeout=30)
        manifest = json.loads((out / "manifest.json").read_bytes())
        diagnostics = json.loads((out / "diagnostics.json").read_bytes())
    if not any(lint["step"] == "crossings" and lint["ran"] for lint in diagnostics["lints"]):
        raise SystemExit("Review this wheel's ways and map libraries, then run prepare.py --trust.")
    print(f"Built {manifest['id']} in {time.monotonic() - start:.3f}s", flush=True)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trust", action="store_true", help="trust reviewed steps in this copy only")
    parser.add_argument("--change", choices=("move", "longer", "large"), action="append", default=[])
    parser.add_argument("--cold", action="store_true", help="use a new empty store for this build")
    args = parser.parse_args()
    os.chdir(ROOT)
    for name in ["VIA_LIB", "VIA_ROOT", "VIA_PYTHON", "VIA_WHEEL_PYTHON", "VIA_BIN", "PYTHONHOME", "PYTHONPATH"]:
        os.environ.pop(name, None)
    profile = ROOT / ".via/profile"
    profile.mkdir(parents=True, exist_ok=True)
    os.environ["VIA_CONFIG_DIR"] = str(profile)
    install_reader()
    godot = os.environ.get("GODOT", "godot")
    version = subprocess.check_output([godot, "--version"], text=True)
    if not version.startswith("4.7.2.stable"):
        raise SystemExit(f"Expected Godot 4.7.2.stable, found {version}")
    world = ROOT / "world.toml"
    if args.trust:
        subprocess.run([*CLI, "trust", world, "--yes"], check=True)
    DATA.mkdir(exist_ok=True)
    (DATA / ".gdignore").touch()
    selection = DATA / "current.txt"
    prior = DATA / selection.read_text().strip() if selection.exists() else None
    store = Path(os.environ.get("VIA_DEV_STORE", ROOT / ".via/store"))
    with tempfile.TemporaryDirectory(dir=GAME, prefix=".build-") as scratch:
        out = Path(scratch) / "world"
        if args.cold:
            store = Path(scratch) / "store"
        manifest = build(world, out, store, args.change, prior)
        # Prove that the game's bindings, map and mesh reader accept the new build before selection.
        check = subprocess.run([godot, "--headless", "--path", GAME,
                                "--", "--validate", out],
                               text=True, capture_output=True, timeout=40)
        log = check.stdout + check.stderr
        if check.returncode or f"PASS import {manifest['id']}" not in log or "ERROR:" in log:
            raise SystemExit(log)
        dest = DATA / manifest["id"]
        if not dest.exists():
            out.rename(dest)
        else:
            subprocess.run([*CLI, "check", dest], check=True)
        # Run timings and cache decisions are deliberately outside the checked payload.
        out.with_suffix(".run.json").replace(dest.with_suffix(".run.json"))
        pointer = Path(scratch) / "current.txt"
        pointer.write_text(dest.name + "\n", encoding="ascii")
        pointer.replace(selection)
    print(f"Ready {dest.name}. Open game/project.godot and press F5, or press R to reload.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        raise SystemExit(str(exc)) from exc
