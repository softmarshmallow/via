"""Film cumulative edits of the town from a single Godot camera."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from examples.demo import capture

EDITS = ("bend", "city", "forest", "river", "pines")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    capture.fresh_output(out)
    for folder in ("builds", "measures", "frames"):
        (out / folder).mkdir()
    changes = []
    for index, name in enumerate(("base", *EDITS)):
        if index:
            changes.append(f"examples/demo/changes/{name}.toml")
        build = capture.build(out, "demo", name, changes)
        measures = capture.measure(out, out / "builds", name)
        if any(
            measures[key]
            for key in (
                "errors",
                "untrusted",
                "doors_off_street",
                "overlap",
                "overlap_m2",
                "trees_on_plots",
            )
        ):
            raise SystemExit(f"Check measures/{name}.json before filming.")
        draw(build, out / "frames", index)


def draw(build, frames, index):
    capture.draw(
        build,
        frames / f"{index}.png",
        frames / f"{index}.log",
        size=(1920, 1080),
        fov=33,
        sun=(247, 24),
        eye=(227, -100, 170),
        at=(225, 119, 18),
    )


if __name__ == "__main__":
    main()
