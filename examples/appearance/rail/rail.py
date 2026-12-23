"""Finish one standalone wooden rail. Run with a fresh output directory."""

import argparse
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, __version__ as pillow_version
import via

from model import model


ART = Path(__file__).resolve().parent / "art"
paint = via.library("appearance.painted_wood")
measure = via.library("appearance.measure")
GRID = paint.Grid((0, 0), (252, 42), (1008, 168))
TURN = ((0, -1, 0), (1, 0, 0), (0, 0, 1))
MARKS = ((98, 99), (101, 102), (106, 108))


@dataclass(frozen=True)
class Drawing:
    top: str = "#24615C"
    undercoat: str = "#E5C996"
    wood: Path = ART / "walnut.png"
    shallow: Path = ART / "shallow.png"
    deep: Path = ART / "deep.png"
    end: Path = ART / "walnut-end.png"
    left: Path = ART / "walnut-end.png"
    trim_to: int = 252
    strip: int = 0
    fitting: int | None = None
    former_seat: int | None = None
    marks: bool = False
    dark: bool = False
    saw: tuple[int, int] | None = None
    turn: bool = False
    join: bool = False


def select(data, ranges, bottom, top):
    """Record rectangles in the uncut face, using half-open intervals in mm."""
    if not 0 <= bottom < top <= 42:
        raise ValueError("The saved mark must fit on the original blank.")
    cells = bytearray(data)
    for lo, hi in ranges:
        if not 0 <= lo < hi <= 252:
            raise ValueError("The saved mark must fit on the original blank.")
        for row in range(168 - 4*top, 168 - 4*bottom):
            start = row*1008 + 4*lo
            cells[start:start + 4*(hi-lo)] = b"\xff" * (4*(hi-lo))
    return bytes(cells)


def place(drawing, finish):
    """A strip, if requested, is active before any cut."""
    part = paint.Piece(finish, right_strip_mm=drawing.strip).trim(drawing.trim_to)
    if drawing.join and (drawing.turn or not drawing.saw):
        raise ValueError("Close the gap with two unturned pieces from a saw cut.")
    if drawing.saw:
        left, right = part.saw(*drawing.saw)
        if drawing.turn:
            # Allow a 10 mm gap beside the 42 mm wide upright piece.
            right = replace(right, placement=measure.RigidFrame(TURN, (left.stop_mm+52, 0, 0)))
        elif drawing.join:
            right = replace(right, placement=measure.RigidFrame(origin_mm=(left.stop_mm, 0, 0)))
        return left, right
    if drawing.turn:
        part = replace(part, placement=measure.RigidFrame(TURN, (300, -50, 12)))
    return (part,)


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")


def read_png(path, size, mode="RGB"):
    raw = path.read_bytes()
    with Image.open(BytesIO(raw), formats=["PNG"]) as image:
        # Pillow can expose 16-bit RGB as RGB8. Check the original IHDR.
        if (image.size != size or image.mode != mode or raw[24] != 8
                or "transparency" in image.info or image.is_animated):
            raise ValueError(f"{path} needs a single opaque {size[0]} x {size[1]} {mode}8 PNG.")
        return image.tobytes(), sha256(raw).hexdigest()


def build(out, drawing):
    sources = {}

    def read(key, size, mode="RGB"):
        path = getattr(drawing, key)
        pixels, digest = read_png(path, size, mode)
        sources[key] = dict(file=path.name, sha256=digest)
        return pixels

    def colour(key, size):
        return paint.Image(size, read(key, size))

    end = paint.RightEnd(252, (42, 18), colour("end", (168, 72)))
    # The drawing binds masks to this specific original blank. Changing an
    # ingredient leaves the stock and its frame unchanged.
    surface = measure.Surface(source="rail", revision=sha256(encode(model(end))).hexdigest(),
                              domain="front", frame="blank XY")

    def mask(key):
        data = read(key, GRID.samples, "L")
        if key == "shallow" and drawing.marks:
            data = select(data, MARKS, 20, 21)
        return paint.Mask(surface, GRID, data)

    wood = colour("wood", (168, 168))
    if drawing.dark:
        wood = replace(wood, rgb=wood.rgb.translate(bytes(i*3//4 for i in range(256))))
    finish = paint.PaintedWood(surface=surface, grid=GRID, wood=wood,
                               top=Drawing.top, undercoat=drawing.undercoat,
                               shallow=mask("shallow"), deep=mask("deep"))
    # Only an explicit prior seat protects the original colour during retint.
    seat = None
    if drawing.former_seat is not None:
        x = drawing.former_seat
        data = select(bytes(1008*168), [(x-3, x+3)], 12, 32)
        seat = paint.Mask(surface, GRID, data)
    pieces = place(drawing, finish.retint(drawing.top, protect=seat))
    geometry = encode(model(end, pieces=pieces, fitting_x_mm=drawing.fitting))
    images = dict(wood=wood, end=end.image, left=colour("left", (168, 72)))
    bindings = []
    for part in pieces:
        name = "face" if len(pieces) == 1 else part.name+"-face"
        images[name] = part.image()
        bindings.append(dict(piece=part.name, image=name+".png", source_columns=part.columns,
                             face_px=images[name].size, phase_mm=int(part.start_mm % 42),
                             right_strip_mm=int(part.right_strip_mm),
                             blank_x_mm=[int(part.start_mm), int(part.stop_mm)],
                             rotation=[list(map(int, row)) for row in part.placement.rotation],
                             origin_mm=list(map(int, part.placement.origin_mm))))
    record = dict(recipe="painted-rail-1", via=via.__version__, pillow=pillow_version,
                  geometry_sha256=sha256(geometry).hexdigest(),
                  top=drawing.top, undercoat=finish.undercoat, sources=sources,
                  colour="opaque sRGB8", masks="binary 0/255, original full front, top row first",
                  face_mm=[252, 42], face_axes=["+X", "+Y"], face_px=GRID.samples,
                  repeat_mm=42, phase_mm=0, sampling="nearest",
                  right_end_origin_mm=list(map(int, end.origin_mm)), right_end_axes=end.axes)
    if (record["geometry_sha256"] != surface.revision or drawing.marks or drawing.dark
            or drawing.strip or seat is not None):
        record.update(recipe="painted-rail-edits-1", pieces=bindings,
                      original_geometry_sha256=surface.revision, fitting_x_mm=drawing.fitting,
                      protected_seat_x_mm=drawing.former_seat, protected_colour=Drawing.top if seat else None,
                      wood_scale="floor(3*code/4)" if drawing.dark else "identity",
                      scratch_x_mm=MARKS if drawing.marks else (), saw_mm=drawing.saw)
        record["blank_mm"] = record.pop("face_mm")
        record["blank_px"] = record.pop("face_px")
        record["blank_right_end_origin_mm"] = record.pop("right_end_origin_mm")
    out.mkdir(parents=True, exist_ok=False)
    for name, image in images.items():
        Image.frombytes("RGB", image.size, image.rgb).save(out / f"{name}.png")
    (out / "rail.gltf").write_bytes(geometry)
    (out / "pack.toml").write_bytes(b'[asset.rail]\nfile = "rail.gltf"\n')
    (out / "drawing.json").write_bytes(encode(record))
    print(out / "rail.gltf")


def compare(folder):
    """Each step changes one ingredient group from the previous drawing."""
    start = Drawing()
    repainted = replace(start, top="#973F2D")
    ash = replace(repainted, wood=ART / "ash.png")
    damage = replace(ash, shallow=ART / "alternate-shallow.png", deep=ART / "alternate-deep.png")
    end = replace(damage, end=ART / "ash-end.png")
    folder.mkdir(parents=True, exist_ok=False)
    for name, drawing in [("start", start), ("paint", repainted), ("wood", ash),
                          ("damage", damage), ("end", end)]:
        build(folder / name, drawing)


def edits(folder):
    """Undo restores drawing inputs. Every state is built again from its sources."""
    folder.mkdir(parents=True, exist_ok=False)
    history = [Drawing()]

    def change(name, **values):
        history.append(replace(history[-1], **values))
        build(folder / name, history[-1])

    def undo(name, count):
        del history[-count:]
        build(folder / name, history[-1])

    build(folder / "start", history[-1])
    change("paint", top="#973F2D")
    build(folder / "trim", replace(history[-1], trim_to=210))
    change("edge", strip=3)
    change("worn", trim_to=210)
    build(folder / "turn", replace(history[-1], turn=True))
    change("dark", dark=True)
    undo("edge-undo", 2)
    undo("undo", 2)

    seated = replace(history[-1], fitting=211)
    build(folder / "seated", seated)
    moved = replace(seated, fitting=80, top="#973F2D")
    build(folder / "moved", replace(moved, trim_to=210))
    former = replace(moved, former_seat=seated.fitting)
    build(folder / "former", former)
    build(folder / "saved", replace(former, trim_to=210))

    change("marked", marks=True)
    change("sawn", saw=(100, 103))
    change("turned", turn=True)
    change("joined", turn=False, join=True)
    undo("restored", 3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new folder to create")
    series = parser.add_mutually_exclusive_group()
    series.add_argument("--compare", action="store_true", help="write the five ingredient comparisons")
    series.add_argument("--edits", action="store_true", help="write the cut, turn, history and undo comparisons")
    parser.add_argument("--trim-to", type=int, metavar="MM", help="keep the left part up to this X")
    parser.add_argument("--strip", type=int, metavar="MM", help="enable right-edge wear before cutting")
    parser.add_argument("--saw", type=int, nargs=2, metavar=("LO", "HI"), help="remove this X interval in mm")
    parser.add_argument("--fitting", type=int, metavar="X", help="place the brass plate at this X in mm")
    parser.add_argument("--former-seat", type=int, metavar="X", help="keep original teal here during retint")
    parser.add_argument("--turn", action="store_true", help="turn the rail or the right piece 90 degrees")
    parser.add_argument("--join", action="store_true", help="close the saw gap with the left piece fixed")
    parser.add_argument("--marks", action="store_true", help="add the three saved scratch marks")
    for name in ("top", "undercoat"):
        parser.add_argument("--" + name, help="opaque sRGB '#RRGGBB'")
    parser.add_argument("--wood", type=Path, help="168 x 168 horizontal RGB wood tile")
    for name in ("shallow", "deep"):
        parser.add_argument("--" + name, type=Path, help="bind a 1008 x 168 binary mask to the full original front")
    parser.add_argument("--end", type=Path, help="right cut, 168 x 72 RGB")
    parser.add_argument("--left", type=Path, help="left end, 168 x 72 RGB")
    args = parser.parse_args()
    changes = {k: v for k, v in vars(args).items()
               if k not in ("out", "compare", "edits") and v is not None and v is not False}
    if "saw" in changes:
        changes["saw"] = tuple(changes["saw"])
    if (args.compare or args.edits) and changes:
        parser.error("Use one output folder per custom drawing. The comparisons use the supplied drawings.")
    try:
        if args.compare:
            compare(args.out)
        elif args.edits:
            edits(args.out)
        else:
            build(args.out, Drawing(**changes))
    except FileExistsError:
        parser.error(f"Choose a new output directory. {args.out} already exists.")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
