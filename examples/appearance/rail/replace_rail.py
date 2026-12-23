"""Export a rail replacement into a fresh directory. Start with --demo, as in ../USAGE.md."""

import argparse
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont, __version__ as pillow_version
import via
from via import host

from model import model
from rail import ART, Drawing, GRID, encode, measure, paint, read_png, select


recovery = via.library("appearance.recovery")
OUTPUTS = ("close", "far", "pair", "scene", "badge")
DEPENDS = {"pair": ("close", "far"), "scene": ("pair",)}
PACK = '[asset.door_rail]\nfile = "close/rail.gltf"\ndetail = ["far/rail.gltf"]\n'
WORLD = """name = "rail"
extent = [0, 0, 16, 16]
resolution = 1
pack = "pack.toml"

[field.height]
role = "surface"
base = 0

[instance.test]
asset = "door_rail"
at = [8, 8]
"""


@dataclass(frozen=True)
class Request:
    source: str
    inputs: dict
    relationship: str
    matches: int
    removed: bool
    geometry: bytes
    end: paint.Image
    finish: paint.PaintedWood


def rail(stock, wood, top, shallow, deep, edit, *, relationship="long_scratch", matches=1, removed=False):
    tile, tile_hash = read_png(ART / (wood+".png"), (168, 168))
    cut, cut_hash = read_png(ART / (wood+"-end.png"), (168, 72))
    end = paint.RightEnd(252, (42, 18), paint.Image((168, 72), cut))
    mesh = model(end)
    mesh["nodes"][0]["name"] = "door_rail"
    geometry = encode(mesh)
    # A source revision names the physical blank as well as the artist's inputs.
    # Separately chosen candidate locations do not create a new blank.
    inputs = dict(stock=stock, part="rail", recipe="rail-replacement-1", edit=edit,
                  geometry=sha256(geometry).hexdigest(), wood=tile_hash, ends=cut_hash,
                  top=top, undercoat=Drawing.undercoat, shallow=sha256(shallow).hexdigest(),
                  deep=sha256(deep).hexdigest(), sampling="nearest", close=GRID.samples,
                  far=(504, 84), via=via.__version__, pillow=pillow_version)
    source = sha256(encode(inputs)).hexdigest()
    surface = measure.Surface(source=stock, revision=source, domain="front", frame="blank XY")
    finish = paint.PaintedWood(surface=surface, grid=GRID, top=top, undercoat=Drawing.undercoat,
                               wood=paint.Image((168, 168), tile), shallow=paint.Mask(surface, GRID, shallow),
                               deep=paint.Mask(surface, GRID, deep))
    return Request(source, inputs, relationship, matches, removed, geometry, end.image, finish)


def original():
    shallow, _ = read_png(ART / "shallow.png", GRID.samples, "L")
    deep, _ = read_png(ART / "deep.png", GRID.samples, "L")
    return rail("A", "walnut", Drawing.top, shallow, deep, "original")


def replacement(*, stock="B", relationship="long_scratch", offsets=(), rect=None, mask=None, remove=False):
    """The new ash blank has its own bare strip. Only the requested mark is in question."""
    if sum((bool(offsets), rect is not None, mask is not None, remove)) > 1:
        raise ValueError("Choose one repair.")
    if stock == "A":
        raise ValueError("The replacement needs a distinct stock identity.")
    width, height = GRID.samples
    blank = bytes(width*height)
    deep = select(blank, [(0, 252)], 0, 7)
    shallow, matches = blank, len(offsets)
    if remove:
        edit = "removed"
    elif mask is not None:
        shallow, registered = read_png(mask, GRID.samples, "L")
        edit, matches = dict(registered_mask=registered), 1
    elif rect is not None:
        x, y = rect
        shallow = select(blank, [x], *y)
        edit, matches = dict(remap_mm=rect), 1
    else:
        old, digest = read_png(ART / "shallow.png", GRID.samples, "L")
        edit = dict(pending=digest, columns=[0, 300])
    if len(offsets) == 1:
        # The left-hand stroke occupies the first 75 mm of the original mask.
        # Translate its selected cells only. Never map the rest of A's damage.
        shift = 4*offsets[0]
        data = bytearray(blank)
        for i, value in enumerate(old):
            if value and i % width < 300:
                if not 0 <= i % width + shift < width:
                    raise ValueError("Place the complete stroke on the replacement.")
                data[i+shift] = value
        shallow = bytes(data)
        edit = dict(original=digest, offset_mm=offsets[0])
    return rail(stock, "ash", "#973F2D", shallow, deep, edit,
                relationship=relationship, matches=matches, removed=remove)


def pixels(data):
    return Image.frombytes("RGB", data.size, data.rgb)


def preview(path, drawing, reason):
    sheet = Image.new("RGB", (1008, 240), "#182831")
    sheet.paste(pixels(drawing.finish.image()), (0, 72))
    pen = ImageDraw.Draw(sheet)
    mark = drawing.relationship.replace("_", " ")
    pen.text((20, 8), f"INCOMPLETE PREVIEW    /    {mark} omitted", font=ImageFont.load_default(size=26),
             fill="#FFE1A4")
    why = "No location" if reason == "missing" else "Several possible locations"
    pen.text((20, 41), f"{why} on the new rail. Choose a location, supply a mask or remove the mark.",
             font=ImageFont.load_default(size=19), fill="#E7F1F5")
    sheet.save(path)


def write_model(folder, drawing, output):
    folder.mkdir()
    face = pixels(drawing.finish.image())
    if output == "far":
        face = face.resize((504, 84), Image.Resampling.NEAREST)
    face.save(folder / "face.png")
    pixels(drawing.finish.wood).save(folder / "wood.png")
    for side in ("left", "end"):
        pixels(drawing.end).save(folder / (side+".png"))
    (folder / "rail.gltf").write_bytes(drawing.geometry)


def check_pack(path):
    subprocess.run([sys.executable, "-IB", "-m", "via", "pack", "check", path],
                   capture_output=True, text=True, check=True)


def stage_output(stage, drawing, output):
    if output in ("close", "far"):
        write_model(stage / output, drawing, output)
        single = stage / (output+".toml")
        single.write_text(f'[asset.door_rail]\nfile = "{output}/rail.gltf"\n', encoding="utf-8", newline="\n")
        check_pack(single)
        return [output]
    if output == "pair":
        (stage / "pack.toml").write_text(PACK, encoding="utf-8", newline="\n")
        check_pack(stage / "pack.toml")
        return ["pack.toml"]
    if output == "scene":
        (stage / "world.toml").write_text(WORLD, encoding="utf-8", newline="\n")
        host.build(stage / "world.toml", out=stage / "build", store=stage / "store")
        return ["world.toml", "build"]
    if output == "badge":
        # A separate small brass inlay, independent of the rail's finish.
        badge = Image.new("RGB", (64, 64), "#273837")
        pen = ImageDraw.Draw(badge)
        pen.regular_polygon((32, 32, 30), 6, fill="#E3B35F")
        pen.ellipse((15, 15, 49, 49), fill="#93602E")
        badge.save(stage / "badge.png")
        with Image.open(stage / "badge.png") as saved:
            if saved.size != badge.size or saved.mode != badge.mode or saved.tobytes() != badge.tobytes():
                raise ValueError("Check the badge encoding.")
        return ["badge.png"]
    raise ValueError(f"Unknown output {output}")


def export(folder, drawing, *, earlier=None, permission=None):
    """Each attempt owns a fresh folder. No file from an earlier result is an input."""
    if earlier is not None and earlier["job"] != "complete":
        raise ValueError("Identify the earlier complete revision, if any.")
    folder.mkdir(parents=True, exist_ok=False)
    files, errors = {}, {}
    with TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp)

        def verify(name):
            try:
                files[name] = stage_output(stage, drawing, name)
            except (OSError, ValueError, subprocess.CalledProcessError) as exc:
                errors[name] = getattr(exc, "stderr", None) or str(exc)
                return False
            return True

        result = recovery.review(source=drawing.source, part="rail", relationship=drawing.relationship,
                                 matches=drawing.matches, removed=drawing.removed,
                                 outputs=OUTPUTS, affected=("close", "far"), depends=DEPENDS,
                                 permission=permission, verify=verify)
        if result.reason:
            preview(folder / "preview.png", drawing, result.reason)
        current = folder / "current"
        current.mkdir()
        for output in result.current:
            for name in files[output]:
                (stage / name).rename(current / name)

    report = asdict(result)
    report.update(job=result.job, earlier=earlier["source"] if earlier else None,
                  inputs=drawing.inputs, errors=errors, matches=drawing.matches,
                  permission=asdict(permission) if permission else None,
                  preview=dict(labelled=bool(result.reason), omitted=[drawing.relationship] if result.reason else []),
                  omissions=[f"{p.source}/{p.relationship}/{p.reason}/{p.output}" for p in result.omissions],
                  outcome="unresolved" if result.held else "resolved",
                  detail=f"{result.reason}_correspondence" if result.reason else None)
    if errors:
        report["remedy"] = "repair_delivery" if not result.reason else "locate_or_remove_and_repair_delivery"
    raw = encode(report)
    (folder / "report.json").write_bytes(raw)
    return json.loads(raw)


def demo(folder):
    """Nine separate requests. Only the named demonstration grants an omission."""
    folder.mkdir(parents=True, exist_ok=False)
    first = export(folder / "original", original())
    new = replacement()
    export(folder / "first", new)
    missing = export(folder / "missing", new, earlier=first)
    export(folder / "retry", new, earlier=first)
    grant = recovery.Omission(missing["source"], "long_scratch", "missing", "far")
    export(folder / "far-only", new, earlier=first, permission=grant)
    export(folder / "ambiguous", replacement(offsets=(32, 128)), earlier=first, permission=grant)
    export(folder / "remap", replacement(offsets=(128,)), earlier=first)
    # A separate full-face PNG with the stroke registered on B, independent of the remap code.
    mask = Image.new("L", GRID.samples)
    with Image.open(ART / "shallow.png") as saved:
        mask.paste(saved.crop((0, 0, 300, 168)), (512, 0))
    path = folder / "registered.png"
    mask.save(path)
    export(folder / "mask", replacement(mask=path), earlier=first)
    export(folder / "removed", replacement(remove=True), earlier=first)
    for path in folder.glob("*/report.json"):
        report = json.loads(path.read_bytes())
        if report["errors"]:
            raise ValueError(f"Delivery failed. See {path}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new folder to create")
    choices = parser.add_mutually_exclusive_group()
    choices.add_argument("--demo", action="store_true", help="run the nine reference requests")
    choices.add_argument("--original", action="store_true", help="export the original walnut rail")
    choices.add_argument("--offset", type=int, action="append", metavar="MM",
                         help="move the stroke horizontally in mm. Repeat for competing locations")
    choices.add_argument("--mask", type=Path, help="register this binary full-face PNG on the new blank")
    choices.add_argument("--remove", action="store_true", help="explicitly remove the old stroke")
    parser.add_argument("--earlier", type=Path, help="report.json of an earlier complete revision")
    parser.add_argument("--omit-far-for", metavar="SHA256",
                        help="allow the missing long scratch to be omitted only on that revision's distant copy")
    args = parser.parse_args()
    try:
        if args.demo:
            if args.earlier or args.omit_far_for:
                parser.error("The demonstration uses its own reports and permission.")
            demo(args.out)
            print("Review the nine individual reports in", args.out)
            return
        earlier = json.loads(args.earlier.read_bytes()) if args.earlier else None
        permission = (recovery.Omission(args.omit_far_for, "long_scratch", "missing", "far")
                      if args.omit_far_for else None)
        request = original() if args.original else replacement(offsets=args.offset or (),
                                                               mask=args.mask, remove=args.remove)
        result = export(args.out, request, earlier=earlier, permission=permission)
        print(result["job"], args.out / "report.json")
        if result["held"]:
            print("Held", ", ".join(result["held"]))
            raise SystemExit(1)
    except FileExistsError:
        parser.error(f"Choose a new output directory. {args.out} already exists.")
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
