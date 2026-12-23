"""Compare required attachment positions in the two Craft packs, using Via's measurements."""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

FILES = ["close.glb", "play.glb", "far.glb"]


def measure(folder, filename, required):
    # Measure the actual file as a main model, so Via follows its scene and node transforms.
    with tempfile.TemporaryDirectory() as scratch:
        probe = Path(scratch) / "probe.toml"
        shutil.copyfile(folder / filename, probe.with_name("copy.glb"))
        probe.write_text('[asset.copy]\nfile="copy.glb"\npivot="origin"\n')
        result = subprocess.run(
            [os.environ.get("VIA_BIN", "via"), "pack", "list", probe],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            raise ValueError(
                f"{filename} measurement failed. Check the model with via pack check. {result.stderr}"
            )
        mounts = json.loads(result.stdout).get("mounts", {})
    points = {}
    for name in required:
        if name not in mounts:
            raise ValueError(f"{filename} mount_{name} position unknown. Export the required empty.")
        m = mounts[name]
        points[name] = tuple(round(x * 1000) for x in (*m["at"], m.get("rise", 0)))
    return points


def check(pack, required):
    if not required:
        raise ValueError("Name the mounts the fitting needs.")
    table = tomllib.loads(pack.read_text())
    assets = table.get("asset", {})
    expected = {"file": FILES[0], "detail": FILES[1:], "pivot": "origin"}
    if set(table) != {"asset"} or list(assets.values()) != [expected]:
        raise ValueError("Use the single Craft asset with origin pivot, default axes and no overrides.")
    reference = measure(pack.parent, FILES[0], required)
    for filename in FILES[1:]:
        for name, point in measure(pack.parent, filename, required).items():
            for axis, value, master in zip(("right", "front", "rise"), point, reference[name]):
                if value != master:
                    raise ValueError(
                        f"{filename} mount_{name} {axis} differs by {value - master:+d} mm. "
                        f"Refit to {master} mm or regenerate all copies."
                    )
    return reference


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path)
    parser.add_argument("required", nargs="+")
    args = parser.parse_args()
    try:
        print("Matched right, front and rise in mm", check(args.pack, args.required))
    except (ValueError, OSError) as error:
        parser.error(str(error))
