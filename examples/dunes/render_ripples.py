"""Render paired ripple studies from a native sand-sea fields/height.npy."""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image
from ripple_surface import Surface, render


def pair(out, name, surface, pose, width):
    size = (width, round(width * 2 / 3))
    comparison = Image.new("RGB", (2 * width + 4, size[1]), "#211918")
    for index, version in enumerate(("before", "after")):
        frame = render(surface, *pose, size[0] * 2, size[1] * 2, enabled=bool(index))
        image = Image.fromarray(frame).resize(size, Image.Resampling.LANCZOS)
        image.save(out / f"{name}-{version}.png")
        comparison.paste(image, ((width + 4) * index, 0))
    comparison.save(out / f"{name}.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("height", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--width", type=int, default=1440)
    args = parser.parse_args()
    out = args.output
    out.mkdir(exist_ok=True, parents=True)

    flat = Surface(np.zeros((1537, 1537), dtype="f"))
    pose = ((2.6, 0.8, 1.55), 19, 40, 65)
    flat.prepare(0, 0, 8, 8, 0.005, flat=True, nominal=True)
    pair(out, "nominal", flat, pose, args.width)
    flat.prepare(0, 0, 8, 8, 0.005, flat=True)
    pair(out, "patch", flat, pose, args.width)
    pair(out, "fork", flat, ((1.23, 0.14, 1.08), 0, 45, 51), args.width)

    sea = Surface(np.load(args.height))
    sea.prepare(854, 240, 879, 267, 0.01)
    pair(
        out, "close", sea, ((865, 243, sea.base(865, 243) + 1.3), 1, 28, 67), args.width
    )
    sea.prepare(854, 230, 886, 264, 0.015)
    pair(
        out, "flank", sea, ((870, 239, sea.base(870, 239) + 2.5), 0, 41, 75), args.width
    )
    sea.prepare(880, 239, 928, 288, 0.014)
    player = ((883.5, 243, 36.518127), 45, 10, 70)
    pair(out, "player", sea, player, args.width)
    # Even on the steep lee, the ripple pass must not shadow the base twice.
    sea.patch.fill(0)
    if not np.array_equal(
        render(sea, *player, 450, 300, enabled=False),
        render(sea, *player, 450, 300),
    ):
        raise AssertionError("Zero relief must preserve the native slope shading")
    # Keep an active patch beneath the high camera to exercise the far cutoff.
    sea.prepare(1350, 0, 1390, 45, 0.02)
    pair(out, "high", sea, ((1370, 1, 182), 1, 14.5, 54), args.width)
    if (out / "high-before.png").read_bytes() != (out / "high-after.png").read_bytes():
        raise AssertionError("The high view should resolve no ripple detail")


if __name__ == "__main__":
    main()
