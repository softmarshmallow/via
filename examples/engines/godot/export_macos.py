"""Export an already prepared game, relocate it and test without a compiler or network."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
GAME = ROOT / "game"
GODOT = os.environ.get("GODOT", "godot")


def godot(*args):
    result = subprocess.run([GODOT, "--headless", "--path", GAME, *args],
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    if result.returncode or "ERROR:" in result.stdout:
        raise SystemExit(result.stdout)


def export(destination):
    data = GAME / "worlds"
    build = data / (data / "current.txt").read_text().strip()
    subprocess.run([sys.executable, "-IB", "-m", "via", "check", build], check=True)
    manifest = json.loads((build / "manifest.json").read_bytes())
    if manifest["id"] != build.name or any(a["source"] != "primitive" for a in manifest["assets"].values()):
        raise SystemExit("Expected a prepared Alder Crossing build with primitive assets.")
    # Godot ordinarily converts a GLB to an imported scene. The reader requires the original files.
    with tempfile.TemporaryDirectory() as stage:
        app = Path(stage) / "Alder.app"
        godot("--import")
        godot("--export-release", "macOS", app)
        resources = app / "Contents/Resources"
        copied = resources / "worlds" / build.name
        copied.mkdir(parents=True)
        shutil.copyfile(ROOT / "LICENSE", resources / "Via-LICENSE.txt")
        shutil.copyfile(data / "current.txt", copied.parent / "current.txt")
        for name in ["manifest.json", *manifest["files"], *manifest["run"]["reports"]]:
            (copied / name).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(build / name, copied / name)
        subprocess.run([sys.executable, "-IB", "-m", "via", "check", copied], check=True)
        private = [os.fsencode(p) for p in (ROOT, Path.home(), Path(sys.prefix), Path(stage))]
        for path in app.rglob("*"):
            if path.is_file():
                payload = path.read_bytes()
                if path.suffix in {".py", ".pyc", ".toml"} or any(s in payload for s in private):
                    raise SystemExit(f"Unexpected source path or source file in {path.name}")
        print("Exported", build.name, "PCK and", len(manifest["files"]), "verified dependencies")
        shutil.copytree(app, destination / app.name)
    return build.name


def walk(destination, source, expected, display, direct):
    binary, = (destination / "Alder.app/Contents/MacOS").iterdir()
    # Pass paths as parameters, never as sandbox profile code.
    profile = ('(version 1)(allow default)(deny network*)'
               '(deny file-read* (subpath (param "GAME")) (subpath (param "ENV")) (subpath (param "SOURCE")))'
               '(deny process-exec (require-not (literal (param "APP"))))')
    cmd = ["/usr/bin/sandbox-exec", "-D", f"GAME={ROOT}", "-D", f"ENV={sys.prefix}",
           "-D", f"SOURCE={source}", "-D", f"APP={binary}", "-p", profile, binary]
    if not display:
        cmd.append("--headless")
    cmd.extend(["--fixed-fps", "10" if display else "60", "--quit-after", "6500", "--", "--walk"])
    if direct:
        cmd.append("--direct")
    with tempfile.TemporaryDirectory() as home:
        run = subprocess.run(cmd, cwd=destination, env={"PATH": "/nonexistent", "HOME": home},
                             text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    print(run.stdout)
    if run.returncode or "ERROR:" in run.stdout or f"PASS walk {expected}" not in run.stdout:
        raise SystemExit("Offline exported walk failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new offline folder outside the project")
    parser.add_argument("--source", type=Path, default=ROOT, help="also deny access to this source directory")
    parser.add_argument("--display", action="store_true")
    args = parser.parse_args()
    folder = args.destination.resolve()
    if sys.platform != "darwin" or folder.is_relative_to(ROOT) or folder.is_relative_to(args.source.resolve()):
        raise SystemExit("Use macOS and choose a new destination outside the project and source.")
    folder.mkdir(parents=True)
    build = export(folder)
    for direct in (False, True):
        walk(folder, args.source.resolve(), build, args.display, direct)
