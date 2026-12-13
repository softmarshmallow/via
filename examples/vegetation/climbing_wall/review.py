"""Capture fixed views of the baked variants with the unmodified Via Godot reader."""

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2] / "lib"), str(HERE.parent)]

import demo
from bake import VARIANTS

# Eyes and targets are in the world author's X,Y,Z (up) frame.
OVERALL = ((4.7, -5.0, 2.6), (-0.08, 0.17, 1.53), 33.0)
GRAZING = ((2.0, -2.9, 1.15), (-0.20, 0.12, 1.10), 33.0)
LEAF_DETAIL = ((0.91, -0.82, 0.92), (-0.08, 0.02, 0.76), 32.0)
BLADE_DETAIL = ((0.325, -0.575, 0.775), (-0.27, -0.06, 0.675), 23.0)


def shot(name, setup, offset_x=0):
    eye, target, fov = setup
    return {
        "id": name,
        "eye": (eye[0] + offset_x, *eye[1:]),
        "target": (target[0] + offset_x, *target[1:]),
        "fov": fov,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bake", type=Path)
    parser.add_argument("--variants", nargs="+", choices=VARIANTS, default=VARIANTS)
    parser.add_argument(
        "--views",
        nargs="+",
        choices=("front", "grazing", "bare", "detail", "blade", "reverse"),
        help="Only render these views. Detail, blade and reverse require --variants corner.",
    )
    args = parser.parse_args()
    if (
        args.views
        and set(args.views) & {"detail", "blade", "reverse"}
        and set(args.variants) != {"corner"}
    ):
        parser.error("detail, blade and reverse require --variants corner")
    godot = demo.executable("GODOT", "godot", ("/Applications/Godot.app/Contents/MacOS/Godot",))
    for variant in args.variants:
        folder = args.bake.resolve() / variant
        cameras = [shot("front", OVERALL), shot("grazing", GRAZING), shot("bare", GRAZING, -12)]
        if variant == "corner":
            cameras.append(shot("detail", LEAF_DETAIL))
            cameras.append(shot("blade", BLADE_DETAIL))
            cameras.append(shot("reverse", ((10.0, 6.2, 2.5), (12, 0, 1.45), 35.0)))
        if args.views:
            cameras = [camera for camera in cameras if camera["id"] in args.views]
        views = demo.capture(folder, godot, cameras, folder / "logs", sun="176,43")
        demo.write_json(folder / "views" / "cameras.json", cameras)
        print(f"{variant}: saved {len(views)} views to {folder / 'views'}")


if __name__ == "__main__":
    main()
