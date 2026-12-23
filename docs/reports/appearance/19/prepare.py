"""Build the comparison from an installed wheel and an optional unmodified Kenney model."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import via


def run(*args, expect_failure=None):
    result = subprocess.run([sys.executable, *args], text=True, capture_output=True)
    output = result.stdout + result.stderr
    if expect_failure is None:
        if result.returncode:
            raise RuntimeError(output)
    elif not result.returncode or expect_failure not in output:
        raise RuntimeError(f"Expected {expect_failure}. Got {output}")
    return result.stdout.strip()


def scene(path, asset):
    world = path / "world.toml"
    world.write_text(f'''name = "{asset}"
extent = [0, 0, 16, 16]
resolution = 1
pack = "pack.toml"
[field.height]
role = "surface"
base = 0
[instance.test]
asset = "{asset}"
at = [8, 8]
''', encoding="utf-8")
    run("-IB", "-m", "via", "pack", "check", path / "pack.toml")
    run("-IB", "-m", "via", "build", world, "--out", path / "build", "--store", os.environ["VIA_DEV_STORE"])
    run("-IB", "-m", "via", "check", path / "build")


def external(root, source):
    # Only the ordinary CLI sees the two supplied files. The material drawing is absent.
    dest = root / "outside"
    (dest / "Textures").mkdir(parents=True)
    model = "building-door-window.glb"
    image = "Textures/colormap.png"
    shutil.copyfile(source / model, dest / model)
    pack = dest / "pack.toml"
    pack.write_text(f'[asset.outside]\nfile = "{model}"\n')
    run("-IB", "-m", "via", "pack", "check", pack, expect_failure="missing_file")
    shutil.copyfile(source / image, dest / image)
    scene(dest, "outside")
    for name in [model, image]:
        if (source / name).read_bytes() != (dest / name).read_bytes():
            raise ValueError(f"Changed outside input {name}")
    return dest


def prepare(root, kenney):
    root.mkdir()
    os.environ["VIA_CONFIG_DIR"] = str(root / "profile")
    os.environ.setdefault("VIA_DEV_STORE", str(root / "store"))
    runtime = via.runtime_path()
    cases = {}
    if kenney:
        cases["outside"] = external(root, kenney)
    drawings = shutil.copytree(runtime / "examples/appearance", root / "appearance")
    viewer = root / "viewer"
    shutil.copytree(runtime / "integrations/godot/addons/via_loader", viewer / "addons/via_loader")
    for file in ("inspect.gd", "boards.gd", "project.godot"):
        shutil.copyfile(Path(__file__).with_name(file), viewer / file)
    run("-B", drawings / "studio.py", root / "transfer", "--density", "2", "--margin", "3")
    run("-IB", drawings / "enamel.py", root / "transfer", root / "studio")
    scene(root / "studio", "studio")
    cases["studio"] = root / "studio"

    def rail(*args):
        return Path(run("-B", drawings / "rail/versions.py", root / "saved", *args))

    for tag, options in (("walnut", ["--original"]), ("ash", ["--offset", "128"]),
                         ("restored", ["--original"]), ("repeat", ["--original"])):
        cases[tag] = rail(*options, "--seed", "rail_wear_7")
        if rail("--show") != cases[tag]:
            raise ValueError("Wrong selected pair")
    run("-B", drawings / "rail/versions.py", root / "saved", expect_failure="missing")
    if rail("--show") != cases["repeat"]:
        raise ValueError("Earlier revision lost on unresolved edit")

    landing = ("-B", drawings / "landing/landing.py", root / "site")
    for tag, a, b in (("stock", 0, 0), ("west", 500, 0), ("both", 500, -500),
                      ("middle", 0, -500), ("undo", 0, 0), ("clean", 0, 0), ("spill", 0, 0)):
        options = ["--raised", "--rebuild", "--trust", "--west", str(a), "--middle", str(b)]
        if tag == "clean":
            options.append("--clean-middle")
        path = Path(run(*landing, *options, "--select", "west", "row#middle"))
        if Path(run(*landing, "--west", "400")) != path:
            raise ValueError("A read changed the selection")
        cases[tag] = path
    records = {}
    for tag, path in cases.items():
        run("-IB", "-m", "via", "check", path / "build")
        manifest = json.loads((path / "build/manifest.json").read_bytes())
        record = dict(folder=path.relative_to(root).as_posix(), build=manifest["id"])
        for name in ("artwork.json", "report.json"):
            if (path / name).is_file():
                record["source"] = sha256((path / name).read_bytes()).hexdigest()
        records[tag] = record
        print(tag, record["build"], flush=True)
    (root / "cases.json").write_text(json.dumps(records, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--kenney", type=Path, help="directory containing the GLB and Textures")
    parser.add_argument("--trust-row", action="store_true", required=True,
                        help="allow the reviewed landing generator in a temporary Via profile")
    args = parser.parse_args()
    prepare(args.destination.resolve(), args.kenney)
