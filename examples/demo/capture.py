"""Build and capture example worlds using the user's selected tools."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def fresh_output(out):
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise SystemExit(f"Choose an empty output folder. Found files in {out}.")


def run(command, log):
    with log.open("w") as stream:
        process = subprocess.run(
            list(map(str, command)), cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
            env=dict(os.environ, VIA_LIB=str(ROOT / "lib")),
        )
    # A scene script can report an error and still exit successfully.
    with log.open(errors="replace") as stream:
        if process.returncode or any(line.lstrip().startswith(("ERROR:", "SCRIPT ERROR:")) for line in stream):
            raise SystemExit(f"{command[0]} failed. See {log}.")


def check(path, log):
    run([os.environ.get("VIA", "via"), "check", path], log)


def build(out, world, name, changes=()):
    path = out / "builds" / name
    edits = [part for change in changes for part in ("--change", change)]
    run([os.environ.get("VIA", "via"), "build", f"examples/{world}/world.toml",
         *edits, "--out", path, "--store", out / "store"], path.with_suffix(".log"))
    check(path, path.with_suffix(".check.log"))
    return path


def measure(out, builds, name):
    args = [sys.executable, "examples/demo/measure.py", builds / name, "--run", builds / f"{name}.run.json"]
    args += ["--world", "examples/demo/world.toml"] if name == "base" else ["--base", builds / "base"]
    report = subprocess.check_output(args, cwd=ROOT, text=True)
    (out / "measures" / f"{name}.json").write_text(report)
    return json.loads(report)


def draw(build, file, log, *, size, fov, sun, water=True, orbit=None, eye=None, at=None):
    def coords(values):
        return ",".join(map(str, values))

    if orbit is not None:
        pose = ["--orbit", coords(orbit)]
        frames = [file.with_name(file.name % i) for i in range(orbit[-1])]
    else:
        pose = ["--eye", coords(eye), "--at", coords(at)]
        frames = [file]
    for frame in frames:
        if frame.exists():
            raise SystemExit(f"Refusing to reuse a frame at {frame}.")
    run([os.environ.get("GODOT", "godot"), "--path", "engines/godot", "--rendering-method",
         "forward_plus", "--audio-driver", "Dummy", "res://showcase.tscn", "--",
         "--build", build, "--pack", ROOT, "--fov", fov, "--sun", coords(sun),
         *(["--option", "water=tag:water_level"] if water else []),
         "--size", coords(size), "--out", file, *pose], log)
    for frame in frames:
        if not frame.is_file() or not frame.stat().st_size:
            raise SystemExit(f"Missing or empty frame {frame}. See {log}.")


def source_info():
    godot = subprocess.check_output([os.environ.get("GODOT", "godot"), "--version"], text=True)
    head = None
    if (ROOT / ".git").exists() and shutil.which("git"):
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True).stdout.strip() or None
    return {"head": head, "godot": godot.strip()}


def sequence_digest(out, count):
    """Bind the lettered frames to the capture settings used for this take."""
    signature = hashlib.sha256((out / "timelapse.json").read_bytes())
    for i in range(count):
        frame = out / "lettered" / f"{i:03d}.png"
        if not frame.is_file():
            raise SystemExit(f"Missing frame {frame}.")
        signature.update(hashlib.sha256(frame.read_bytes()).digest())
    return signature.hexdigest()


def seal_timelapse(out, count):
    (out / "lettered.sha256").write_text(sequence_digest(out, count) + "\n")


@lru_cache(maxsize=32)
def font(family, size, bold=False):
    """Use a local font or Pillow's bundled scalable face."""
    from PIL import ImageFont

    if family == "mono":
        names = ("Menlo.ttc", "DejaVuSansMono.ttf", "consola.ttf")
    elif bold:
        names = ("Arial Bold.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf")
    else:
        names = ("Arial.ttf", "DejaVuSans.ttf", "arial.ttf")
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)
