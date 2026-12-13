"""Shared build and glTF export for the two landscape examples."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
VIA = os.environ.get("VIA", "via")


def run(*args):
    subprocess.run(args, env=dict(os.environ, VIA_LIB=str(ROOT / "lib")), check=True)


def compile_world(out, name, change=None):
    # Compare the builds, but isolate their caches. In the first alpha, changing a
    # let referenced by an attribute can reuse the attribute's previous value.
    edits = ["--change", change, "--against", out / "base"] if change else []
    run(VIA, "build", out / "world.toml", *edits, "--store", out / "stores" / name, "--out", out / name)
    run(VIA, "check", out / name)
    glb = out / f"{name}.glb"
    run(sys.executable, ROOT / "engines/gltf/export.py", out / name, "--out", glb)
    print(glb, flush=True)


def build_pair(description, prepare, change):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("output", type=Path, help="New directory for the source, builds and GLBs")
    args = parser.parse_args()
    out = args.output.resolve()
    if out.exists():
        parser.error(f"Choose a new output directory. {out} already exists.")
    out.mkdir(parents=True)
    prepare(out)
    run(VIA, "pack", "check", out / "pack.toml")
    compile_world(out, "base")
    compile_world(out, change, change)
