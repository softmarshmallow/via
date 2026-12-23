"""A8 V3. Scripted file-selection rehearsal for one drawing, outside Via.

Run from the checkout root with Python 3.9+, NumPy, Pillow 10.1+ and a built
target/release/via. Each run makes a fresh directory in target/a8-recovery.
"""
import io
import json
import platform
import runpy
import struct
import subprocess
import sys
import tempfile
import time
from hashlib import sha256
from pathlib import Path

import numpy as np
import PIL
from PIL import Image, ImageDraw, ImageFont

glb = runpy.run_path("examples/craft/binary.py")["glb"]
VIA = Path("target/release/via").resolve()
BASE = Path("target/a8-recovery").resolve()
LEVELS = ("close", "distant")
GRANT = ("B", "hatch", "former plate", "missing", "distant")
# Revision, source, allowed old seat locations in mm from left, action, expected selection.
# A and B use exactly the same panel mesh and id. B supplies its own painted ground.
CASES = [
    ("first", "B", [], "review", "neither"),
    ("start", "A", [18], "keep", "pair"),
    ("offcut", "A", [18], "crop", "pair"),
    ("edge", "A", [18], "follow", "pair"),
    ("restore", "A", [18], "keep", "pair"),
    ("missing", "B", [], "review", "neither"),
    ("retry", "B", [], "review", "neither"),
    ("permit", "B", [], "grant", "distant"),
    ("ambiguous", "B", [18, 118], "grant", "neither"),
    ("other", "C", [], "grant", "neither"),
    ("remap", "B", [118], "keep", "pair"),
    ("mask", "B", [], "supply", "pair"),
    ("remove", "B", [], "remove", "pair"),
    ("undo", "A", [18], "keep", "pair"),
]


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def fixture(folder):
    """All marks are authored in the drawing. No detection or inferred wear."""
    x, y = np.indices((400, 200))
    grain = ((x * 3 + y * 5) % 7).T.astype("uint8")
    paint = np.array([36, 104, 117], dtype="uint8") + grain[..., None]
    base = Image.fromarray(paint)
    draw = ImageDraw.Draw(base)
    draw.polygon([(108, 70), (117, 74), (233, 173), (205, 156)], "#f5d395")
    draw.line([(43, 48), (103, 35), (124, 35)], fill="#afcebf", width=3)
    base.save(folder / "paint.png")
    seat = Image.new("L", (128, 52))
    pen = ImageDraw.Draw(seat)
    pen.polygon([(8, 0), (119, 0), (127, 8), (127, 43),
                 (119, 51), (8, 51), (0, 43), (0, 8)], fill=255)
    for cx in (16, 111):
        pen.ellipse([cx - 4, 22, cx + 4, 30], fill=0)
    seat.save(folder / "seat.png")
    supplied = Image.new("L", (400, 200))
    supplied.paste(seat, (236, 140))
    supplied.save(folder / "supplied.png")


def paint(folder, height, edge, seat):
    image = Image.open(folder / "paint.png").convert("RGB")
    if seat == "supplied":
        image.paste("#ebc588", (0, 0, 400, 200), Image.open(folder / "supplied.png"))
    elif seat is not None:
        x = 2 * seat
        image.paste("#ebc588", (x, 140, x + 128, 192), Image.open(folder / "seat.png"))
    # The 3 mm wear strip and former plate do not overlap.
    bottom = height * 2 if edge else 200
    ImageDraw.Draw(image).rectangle((0, bottom - 6, 399, bottom - 1), fill="#bd7741")
    return image.crop((0, 0, 400, height * 2))


def model(name, image):
    """Solid panel. Front looks along +Z, UV (0, 0) at upper left."""
    w, h, d = (0.1, 0.1 * image.height / image.width, 0.004)
    corners = [(-w, h, d), (-w, -h, d), (w, -h, d), (w, h, d),
               (-w, h, -d), (-w, -h, -d), (w, -h, -d), (w, h, -d)]
    faces = [[0, 1, 2, 3], [7, 6, 5, 4], [4, 5, 1, 0],
             [3, 2, 6, 7], [4, 0, 3, 7], [1, 5, 6, 2]]
    positions = np.array(corners, "<f4")[faces].reshape(-1, 3)
    uv = np.array([(0, 0), (0, 1), (1, 1), (1, 0)] + [(0, 0)] * 20, "<f4")
    indices = np.array([[0, 1, 2, 0, 2, 3]], "<u2") + 4 * np.arange(6, dtype="<u2")[:, None]
    png = io.BytesIO()
    image.save(png, "PNG")
    data = bytearray()
    views = []
    for field in (positions.tobytes(), uv.tobytes(), indices.tobytes(), png.getvalue()):
        views.append(dict(buffer=0, byteOffset=len(data), byteLength=len(field)))
        data.extend(field)
    return glb(dict(
        bufferViews=views, accessors=[
            dict(bufferView=0, componentType=5126, count=24, type="VEC3",
                 min=positions.min(0).tolist(), max=positions.max(0).tolist()),
            dict(bufferView=1, componentType=5126, count=24, type="VEC2"),
            dict(bufferView=2, componentType=5123, count=36, type="SCALAR")],
        scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)],
        meshes=[dict(primitives=[dict(attributes=dict(POSITION=0, TEXCOORD_0=1),
                                      indices=2, material=0)])],
        images=[dict(bufferView=3, mimeType="image/png")], textures=[dict(source=0)],
        materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),
                                                 metallicFactor=0))]), data)


def read_model(path):
    raw = path.read_bytes()
    magic, version, total, n, tag = struct.unpack_from("<4sIII4s", raw)
    assert (magic, version, total, tag) == (b"glTF", 2, len(raw), b"JSON")
    doc = json.loads(raw[20:20+n])
    mesh = doc["meshes"][doc["nodes"][0]["mesh"]]["primitives"][0]
    material = doc["materials"][mesh["material"]]["pbrMetallicRoughness"]
    texture = doc["textures"][material["baseColorTexture"]["index"]]
    view = doc["bufferViews"][doc["images"][texture["source"]]["bufferView"]]
    i = 28 + n + view["byteOffset"]
    image = Image.open(io.BytesIO(raw[i:i+view["byteLength"]])).convert("RGB")
    return image, sha256(raw[28+n:i]).hexdigest()


def label(draw, point, words, size, colour="#202f3a"):
    draw.text(point, words, fill=colour, font=ImageFont.load_default(size=size))


def batch(root, step):
    """One unattended request. Keep immutable previous directories outside current."""
    name, source, locations, action, _ = CASES[step]
    current = root / "current"
    if step:
        current.rename(root / CASES[step-1][0])
    current.mkdir()
    issue = "missing" if not locations else "ambiguous" if len(locations) > 1 else None
    seat = locations[0] if len(locations) == 1 else None
    if action in ("supply", "remove"):
        issue = None
        seat = "supplied" if action == "supply" else None
    image = paint(root, 68 if action in ("crop", "follow") else 100, action == "follow", seat)
    held, allowed = {}, []
    for level in LEVELS:
        scope = (source, "hatch", "former plate", issue, level)
        if issue and action == "grant" and scope == GRANT:
            allowed.append(level)
        elif issue:
            old = next((prior[0] for prior in reversed(CASES[:step])
                        if (root / prior[0] / (level + ".glb")).exists()), None)
            held[level] = old
            continue
        output = image if level == "close" else image.resize(
            (image.width // 2, image.height // 2), Image.Resampling.BOX)
        (current / (level + ".glb")).write_bytes(model("hatch", output))
    if held:
        preview = Image.new("RGB", (400, 255), "#72331f")
        preview.paste(image, (0, 55))
        label(ImageDraw.Draw(preview), (10, 6), "INCOMPLETE   /   HATCH   /   " + name.upper(), 17, "white")
        label(ImageDraw.Draw(preview), (10, 29), "Former plate omitted. Held " + " + ".join(held), 16, "white")
        preview.save(current / "preview.png")
        save(current / "hold.json", dict(
            revision=name, source=source, part="hatch", mark="former plate",
            relationship=issue + " location on replacement panel", locations_mm=locations,
            preview="preview.png omits the mark", held_outputs_with_previous_revision=held,
            approved_omission=allowed, dependent_pack="held",
            remedy="Choose a matching location, supply a mask or explicitly remove the mark."))
    else:
        (current / "pair.toml").write_text('[asset.hatch]\nfile = "close.glb"\ndetail = ["distant.glb"]\n')
    # This file is deliberately written after the unresolved work and changes on retries.
    badge = Image.new("RGB", (32, 16), (120 + step, 61, 42))
    (current / "badge.glb").write_bytes(model("badge", badge))
    (current / "badge.toml").write_text('[asset.badge]\nfile = "badge.glb"\n')
    if allowed:
        (current / "distant.toml").write_text('[asset.hatch_far]\nfile = "distant.glb"\n')
    return 2 if held else 0


def check(path, expected=0):
    tested = subprocess.run([VIA, "pack", "check", path.name], cwd=path.parent,
                            capture_output=True, text=True)
    message = (tested.stdout + tested.stderr).strip()
    assert tested.returncode == expected, message
    return dict(exit=tested.returncode, message=message)


def changed(a, b):
    assert a.size == b.size
    return int((np.asarray(a) != np.asarray(b)).any(axis=2).sum())


def compare(root):
    def close(rev):
        return read_model(root / rev / "close.glb")[0]

    start, lost, edge, moved = map(close, ("start", "offcut", "edge", "remap"))
    crop = start.crop((0, 0, 400, 136))
    follow = crop.copy()
    follow.paste(start.crop((0, 194, 400, 200)), (0, 130))
    stale = root / "stale-control"
    stale.mkdir()
    # Simulate copying an existing pair when the requested repair is unavailable.
    for item in ("pair.toml", "close.glb", "distant.glb"):
        (stale / item).write_bytes((root / "restore" / item).read_bytes())
    missing = root / "broken-control"
    missing.mkdir()
    (missing / "pair.toml").write_bytes((stale / "pair.toml").read_bytes())
    (missing / "distant.glb").write_bytes((root / "permit" / "distant.glb").read_bytes())
    problem = check(missing / "pair.toml", 1)
    assert "pack.missing_file" in problem["message"]
    # Fill the missing slot with an old close copy, leaving the permitted distant copy alone.
    mixed = root / "mixed-control"
    mixed.mkdir()
    for item in ("pair.toml", "distant.glb"):
        (mixed / item).write_bytes((missing / item).read_bytes())
    (mixed / "close.glb").write_bytes((stale / "close.glb").read_bytes())
    held = Image.open(root / "permit" / "preview.png").crop((0, 55, 400, 255))
    result = dict(
        changed_RGB_pixels=dict(
            fixed_crop=changed(crop, lost), new_edge=changed(follow, edge),
            crop_versus_edge=changed(lost, edge),
            stretch_versus_crop=changed(start.resize(crop.size, Image.Resampling.BILINEAR), lost),
            stale_versus_remap=changed(close("stale-control"), moved),
            omitted_versus_remap=changed(held, moved), omitted_versus_delete=changed(held, close("remove")),
            supplied_mask_versus_remap=changed(close("mask"), moved)),
        stale_pack=check(stale / "pair.toml"), missing_close=problem,
        old_close_with_permitted_distant=check(mixed / "pair.toml"))
    pixels = result["changed_RGB_pixels"]
    assert pixels["fixed_crop"] == pixels["new_edge"] == pixels["omitted_versus_delete"] == 0
    assert pixels["crop_versus_edge"] == 2400 and pixels["stretch_versus_crop"] > 0
    assert pixels["stale_versus_remap"] == 2 * pixels["omitted_versus_remap"] > 0
    for level in LEVELS:
        file = level + ".glb"
        assert digest(root / "remap" / file) == digest(root / "mask" / file)
        assert digest(root / "start" / file) == digest(root / "restore" / file) == digest(root / "current" / file)
    for rev, expected in (("offcut", crop), ("edge", follow)):
        distant = read_model(root / rev / "distant.glb")[0]
        assert not changed(distant, expected.resize((200, 68), Image.Resampling.BOX))
    assert digest(root / "start/pair.toml") == digest(root / "current/pair.toml")
    assert digest(root / "permit" / "distant.glb") == digest(root / "remove" / "distant.glb")
    assert len({read_model(root / r / "close.glb")[1] for r in ("start", "remap", "remove")}) == 1

    sheet = Image.new("RGB", (1320, 696), "#f7f6ef")
    draw = ImageDraw.Draw(sheet)
    label(draw, (32, 19), "What happened to the former plate?", 32)
    label(draw, (32, 66), "Front colour at 2 pixels per mm     /     Cut 32 mm from the bottom or replace the whole panel", 19)
    items = [
        ("Original", start, "Old seat above a 3 mm worn strip."),
        ("Known cut", lost, "The offcut takes the seat and strip."),
        ("Follow the edge", edge, "Only the strip returns."),
        ("Earlier file", close("stale-control"), "Valid pack. Wrong after the remap."),
        ("Replacement", held, "Distant omission allowed. Pair held."),
        ("Declared remap", moved, "One location or a supplied mask."),
    ]
    for i, (title, im, note) in enumerate(items):
        x, y = 32 + (i % 3)*428, 105 + (i // 3)*294
        label(draw, (x, y), title, 23)
        draw.rectangle((x, y+38, x+399, y+237), fill="#e6e4d9")
        sheet.paste(im, (x, y+38))
        if i == 4:
            draw.rectangle((x, y+38, x+399, y+68), fill="#72331f")
            label(draw, (x+8, y+44), "INCOMPLETE PREVIEW   /   CLOSE HELD", 17, "white")
        label(draw, (x, y+250), note, 18)
    sheet.save(root / "comparison.png")
    return result


def run():
    BASE.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="run-", dir=BASE))
    fixture(root)
    inputs = {p.name: digest(p) for p in sorted(root.glob("*.png"))}
    rows, earlier = [], {}
    current = root / "current"
    for i, (name, source, placements, decision, expect) in enumerate(CASES):
        t = time.perf_counter()
        job = subprocess.run([sys.executable, "-B", __file__, root.name, str(i)])
        ms = round((time.perf_counter() - t)*1000, 2)
        expected = {"badge.glb", "badge.toml"}
        expected.update({"pair.toml", "close.glb", "distant.glb"} if expect == "pair" else
                        {"hold.json", "preview.png"})
        if expect == "distant":
            expected.update({"distant.glb", "distant.toml"})
        assert job.returncode == (0 if expect == "pair" else 2)
        assert {p.name for p in current.iterdir()} == expected
        packs = {p.name: check(p) for p in sorted(current.glob("*.toml"))}
        images = {}
        for file in sorted(current.glob("*.glb")):
            image, geometry = read_model(file)
            images[file.name] = dict(bytes=file.stat().st_size, sha256=digest(file),
                                     mesh_sha256=geometry, RGB_size=image.size)
        assert images["badge.glb"]["sha256"] not in [row["images"]["badge.glb"]["sha256"] for row in rows]
        for (rev, filename), old in earlier.items():
            assert digest(root / rev / filename) == old
        for file in current.iterdir():
            earlier[name, file.name] = digest(file)
        report = None
        if expect != "pair":
            report = json.loads((current / "hold.json").read_text())
            assert report["approved_omission"] == (["distant"] if expect == "distant" else [])
            for level, prior in report["held_outputs_with_previous_revision"].items():
                history = [r["revision"] for r in rows if level + ".glb" in r["images"]]
                assert prior == (history[-1] if history else None)
        rows.append(dict(revision=name, source=source, candidate_x_mm=placements, action=decision,
                         expected=expect, exit=job.returncode, subprocess_ms=ms, packs=packs,
                         selected_files=sorted(p.name for p in current.iterdir()),
                         images=images, report=report))
    assert inputs == {p: digest(root / p) for p in inputs}
    comparison = compare(root)
    save(root / "measurements.json", dict(
        via=subprocess.check_output([VIA, "--version"], text=True).strip(),
        via_sha256=digest(VIA), checkout=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        python=platform.python_version(), platform=platform.platform(), numpy=np.__version__, pillow=PIL.__version__,
        script_sha256=digest(Path(__file__)), inputs_sha256=inputs, grant=GRANT,
        checked_retained_files=len(earlier) - len(rows[-1]["selected_files"]),
        checked_retained_GLBs=sum(len(row["images"]) for row in rows[:-1]), cases=rows, controls=comparison))
    print(root, comparison)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        run()
    else:
        directory = BASE / sys.argv[1]
        assert directory.resolve().parent == BASE and directory.name.startswith("run-")
        sys.exit(batch(directory, int(sys.argv[2])))
