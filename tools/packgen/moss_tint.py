"""Bake an sRGB neutral tint tile from Via's prepared Moss 001 colour tile."""

import argparse
from pathlib import Path

from PIL import Image, PngImagePlugin

MATERIALS = Path(__file__).resolve().parents[2] / "lib/packs/vegetation/materials"


def decode_srgb(byte):
    value = byte / 255
    if value <= 0.04045:
        return value / 12.92
    return ((value + 0.055) / 1.055) ** 2.4


def encode_srgb(value):
    if value <= 0.0031308:
        return round(255 * 12.92 * value)
    return round(255 * (1.055 * value ** (1 / 2.4) - 0.055))


def bake(source, output):
    linear = [decode_srgb(byte) for byte in range(256)]
    with Image.open(source) as image:
        rgb = image.convert("RGB")
        values = bytes(
            encode_srgb(
                0.2126 * linear[red] + 0.7152 * linear[green] + 0.0722 * linear[blue]
            )
            for red, green, blue in rgb.getdata()
        )
        gray = Image.frombytes("L", rgb.size, values)
    metadata = PngImagePlugin.PngInfo()
    metadata.add(b"sRGB", b"\x00")
    gray.convert("RGB").save(output, pnginfo=metadata, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", type=Path, default=MATERIALS / "moss001-mat-color.png"
    )
    parser.add_argument(
        "--output", type=Path, default=MATERIALS / "moss001-mat-neutral.png"
    )
    args = parser.parse_args()
    bake(args.source, args.output)


if __name__ == "__main__":
    main()
