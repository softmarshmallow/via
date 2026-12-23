"""Give a material artist registered data for one planar face and a centred plate."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image
import via


def write(folder, image, *, margin, size=(160, 120), plate=(100, 60), density=1):
    m = via.library("appearance.measure")
    t = via.library("appearance.transfer")
    raw = image.read_bytes()
    with Image.open(BytesIO(raw), formats=["PNG"]) as original:
        if original.mode != "RGB" or raw[24] != 8 or "transparency" in original.info or original.is_animated:
            raise ValueError("Use one opaque RGB8 PNG.")
        original.load()
    if not all(0 < p < s for p, s in zip(plate, size, strict=True)) or density <= 0:
        raise ValueError("Fit a positive plate inside the face and choose a positive density.")
    w, h = size
    a, b = plate
    drawing = dict(size_mm=size, plate_mm=plate, image=sha256(raw).hexdigest(),
                   density=density, margin_mm=margin, version="studio-panel-1")
    identity = sha256(json.dumps(drawing, sort_keys=True).encode()).hexdigest()
    surface = m.Surface(source="panel", revision=identity, domain="front", frame="face XY")
    grid = t.Grid((-w/2, -h/2), size, (w*density, h*density))
    frame = m.RigidFrame(origin_mm=(w/2, h/2, 0))
    size_error = max(.0015, max(size)/120000)
    panel = t.Section("lower left", frame, [(0, w), (0, h), (-1, 1)], centre_error_mm=size_error)
    # A solid strip centred just right of the plate centre, 500 mm above it.
    cover = m.Cover(m.Rectangle((w/80, 0), (w*11/80, h/2)), 500)
    paths = t.Paths([(-.3*w, 0, 500), (-.15*w, 0, 500), (0, 0, 500)], [1, 2, 1], [cover])
    span = max(w, h)
    t.write(folder, surface, grid, coordinates={"panel": panel}, visibility=paths,
            boundary=m.Rectangle((0, 0), (a/2, b/2)), distance_range_mm=(-span/2, span),
            distance_error_mm=span/80000, margin_mm=margin)
    (folder / "input.png").write_bytes(raw)
    drawing["hashes"] = {item.name: sha256(item.read_bytes()).hexdigest()
                         for item in sorted(folder.iterdir()) if item.is_file()}
    (folder / "drawing.json").write_text(json.dumps(drawing, indent=2, sort_keys=True)+"\n", encoding="utf-8", newline="\n")
    return t.margin_threshold(folder, margin)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--image", type=Path, default=Path(__file__).parent / "rail/art/walnut.png")
    parser.add_argument("--size", nargs=2, type=int, default=(160, 120), metavar=("WIDTH_MM", "HEIGHT_MM"))
    parser.add_argument("--plate", nargs=2, type=int, default=(100, 60), metavar=("WIDTH_MM", "HEIGHT_MM"))
    parser.add_argument("--margin", type=float, default=3, help="minimum protected distance, mm")
    parser.add_argument("--density", type=int, default=1, help="cells per mm")
    args = parser.parse_args()
    try:
        threshold = write(args.out, args.image, margin=args.margin, size=args.size, plate=args.plate,
                          density=args.density)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"{args.out}   Gloss only beyond {threshold!r} mm in the decoded data.")


if __name__ == "__main__":
    main()
