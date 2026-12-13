"""Read packaged RGB bark maps and encode generated RGB atlases."""

import struct
import zlib

SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _paeth(a, b, c):
    p = a + b - c
    da, db, dc = abs(p - a), abs(p - b), abs(p - c)
    return a if da <= db and da <= dc else b if db <= dc else c


def read_rgb(png):
    width, height, depth, fmt, compression, filters, interlace = struct.unpack_from(
        ">IIBBBBB", png, 16
    )
    if (depth, fmt, compression, filters, interlace) != (8, 2, 0, 0, 0):
        raise ValueError("Junction bake requires an 8-bit noninterlaced RGB PNG.")
    chunks = []
    offset = 8
    while offset < len(png):
        size, kind = struct.unpack_from(">I4s", png, offset)
        if kind == b"IDAT":
            chunks.append(png[offset + 8 : offset + 8 + size])
        offset += size + 12
    stride = width * 3
    scanlines = zlib.decompress(b"".join(chunks))
    rows = []
    prior = bytearray(stride)
    for offset in range(0, len(scanlines), stride + 1):
        mode = scanlines[offset]
        row = bytearray(scanlines[offset + 1 : offset + 1 + stride])
        if mode == 1:
            for x in range(3, stride):
                row[x] = (row[x] + row[x - 3]) & 255
        elif mode == 2:
            for x in range(stride):
                row[x] = (row[x] + prior[x]) & 255
        elif mode in (3, 4):
            for x in range(stride):
                a, b, c = (
                    (row[x - 3], prior[x], prior[x - 3]) if x >= 3 else (0, prior[x], 0)
                )
                prediction = (a + b) // 2 if mode == 3 else _paeth(a, b, c)
                row[x] = (row[x] + prediction) & 255
        elif mode != 0:
            raise ValueError("Unexpected bark PNG filter.")
        rows.append(row)
        prior = row
    return width, height, rows


def write_rgb(width, height, pixels):
    def chunk(kind, data):
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data))
        )

    stride = width * 3
    rows = bytearray()
    for offset in range(0, len(pixels), stride):
        row = pixels[offset : offset + stride]
        rows.append(1)
        rows.extend(row[:3])
        rows.extend((value - prior) & 255 for value, prior in zip(row[3:], row))
    return (
        SIGNATURE
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows, level=6))
        + chunk(b"IEND", b"")
    )
