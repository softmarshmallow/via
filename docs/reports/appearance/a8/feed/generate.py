"""A8 two end cuts. Run from the Via root. This is a test fixture, not a file format."""
import csv
import hashlib
import json
import math
from pathlib import Path
import struct
import zlib

out = Path("target/a8-feed")
out.mkdir(exist_ok=True, parents=True)
columns = "density,i,j,x_mm,y_mm,stock_a_x_mm,stock_b_x_mm,stock_y_mm,stock_z_mm,open_fraction,distance_mm".split(",")
cover = [(-20, 24)]
offsets = [-48, -24, 0]

def visibility(x, spans, hole=False):
    if spans is None or hole:
        raise ValueError("Unknown blockers or unsupported opening")
    return sum(w for dx, w in zip(offsets, (1, 2, 1))
               if not any(a <= x + dx <= b for a, b in spans)) / 4

def distance(x, y, closed=True):
    if not closed:
        raise ValueError("No inside for an open line")
    a, b = abs(x) - 50, abs(y) - 30
    return min(max(a, b), 0) + math.hypot(max(a, 0), max(b, 0))

def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

def save(path, width, rows):
    header = struct.pack(">2I5B", width, len(rows), 16, 2, 0, 0, 0)
    raw = b"".join(b"\0" + b"".join(row) for row in reversed(rows))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))

def pixel(*values):
    return struct.pack(">3H", *(round(v * 65535) for v in values))

assert visibility(26, cover) == .5 and visibility(26, []) == 1
assert [distance(x, 0) for x in (0, 50, 53)] == [-30, 0, 3]
for invalid in [lambda: visibility(0, None), lambda: visibility(0, cover, True), lambda: distance(0, 0, False)]:
    try:
        invalid()
    except ValueError:
        continue
    raise AssertionError("Unsupported case escaped")

with (out / "grid.csv").open("w", newline="") as g, (out / "probes.csv").open("w", newline="") as p:
    grid, probes = csv.writer(g), csv.writer(p)
    for writer in [grid, probes]:
        writer.writerow(columns)
    for k in (1, 2):
        folder = out / f"{k}x"
        folder.mkdir(exist_ok=True)
        fields = {n: [] for n in ("end-a", "end-b", "visibility", "distance")}
        for j in range(120 * k):
            for rows in fields.values():
                rows.append([])
            y = (j + .5) / k - 60
            for i in range(160 * k):
                x = (i + .5) / k - 80
                d, v = distance(x, y), visibility(x, cover)
                row = (k, i, j, x, y, 24.5, 27.5, x, y, v, d)
                grid.writerow(row)
                if int(x) in (-64, -49, 0, 26, 53, 75) and int(y) in (-38, 0, 34) and i % k == j % k == 0:
                    probes.writerow(row)
                for key, cut in (("end-a", 24.5), ("end-b", 27.5)):
                    fields[key][-1].append(pixel(cut / 100, (x + 80) / 160, (y + 60) / 120))
                fields["visibility"][-1].append(pixel(v, v, v))
                fields["distance"][-1].append(pixel(*([(d + 40) / 100] * 3)))
        for name, rows in fields.items():
            save(folder / (name + ".png"), 160 * k, rows)
print(json.dumps({str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in sorted(out.rglob("*")) if p.suffix in [".png", ".csv"]}, indent=2))
