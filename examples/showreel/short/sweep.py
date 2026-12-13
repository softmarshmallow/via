"""Rebuild the valley with a sequence of water levels for the README loop."""

import argparse
from pathlib import Path
import subprocess

from worlds import compile_world


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("valley", type=Path, help="Directory produced by highwater/build.py")
    parser.add_argument("frames", type=Path)
    parser.add_argument("--blender", default="blender")
    args = parser.parse_args()
    root = args.valley.resolve()
    if not all((root / f"{name}.glb").is_file() for name in ("base", "flood")):
        parser.error("Build Highwater first.")
    frames = args.frames.resolve()
    frames.mkdir(parents=True, exist_ok=False)
    for index in range(25):
        if index in (0, 24):
            name = "base" if index == 0 else "flood"
        else:
            name = f"stage_{index:02}"
            edit = root / f"{name}.toml"
            edit.write_text(f"[let]\nlevel = {index / 4}\n", encoding="utf-8")
            compile_world(root, name, edit)
        subprocess.run(
            [
                args.blender,
                "-b",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "-P",
                str(Path(__file__).with_name("landscape.py")),
                "--",
                root / name,
                frames,
                "--valley",
                "--still",
                "--width",
                "1440",
                "--samples",
                "12",
            ],
            check=True,
        )
        (frames / "0000.png").rename(frames / f"view{index:02}.png")


if __name__ == "__main__":
    main()
