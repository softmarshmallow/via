"""Bake Via's original, neutral blade tissue. No source images are needed."""

import argparse
import struct
import zlib
from pathlib import Path

WIDTH, HEIGHT = 64, 256
MATERIALS = Path(__file__).resolve().parents[2] / "lib/packs/vegetation/materials"


def value(x, y):
    # Work in half texels on either side of the central vein. The lateral
    # veins broaden slightly toward the root. Both margins have equal value.
    d = abs(2 * x + 1 - WIDTH)
    rib = max(0, 8 - d) ** 2 * (72 + y // 8) // 256
    margin = max(0, d - 54) ** 2 // 9
    tissue = 231 + rib + margin
    for centre, strength in ((13, 8), (25, 11), (39, 7), (51, 9)):
        distance = abs((d - centre) * 64 + 128 - y)
        tissue -= strength * max(0, 320 - distance) ** 2 // (320 * 320)
    return tissue


def chunk(tag, data):
    body = tag + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))


def bake():
    rows = bytearray()
    for y in range(HEIGHT):
        rows.append(0)  # PNG filter None
        for x in range(WIDTH):
            rows.extend([value(x, y)] * 3)
    header = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"sRGB", b"\0")
        + chunk(b"IDAT", zlib.compress(rows, 9))
        + chunk(b"IEND", b"")
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=MATERIALS / "meadow-blade.png")
    parser.parse_args().output.write_bytes(bake())
