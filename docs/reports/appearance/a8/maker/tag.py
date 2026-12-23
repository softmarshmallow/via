"""Independent A8 drawing. From the Via root run python3 -B docs/reports/appearance/a8/maker/tag.py."""
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

import numpy as np
import PIL
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WORK = Path("target/a8-maker").resolve()
WORK.mkdir(exist_ok=True, parents=True)
WOOD = Path("examples/craft/finishes/walnut.png")
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
P = 8  # pixels per mm
N = 42 * P
TEAL, RED, CREAM = (36, 97, 92), (160, 60, 40), (229, 201, 150)
FONT = "/System/Library/Fonts/Helvetica.ttc"
# Retain the original blank for undo. The length is the +X cutting plane in mm.
STATES = [
    ("base", 168, 0, TEAL, 0),
    ("tint", 168, 0, RED, 0),
    ("cut1", 150, 0, RED, 0),
    ("cut2", 130, 0, RED, 0),
    ("cut3", 112, 0, RED, 0),
    ("turn", 112, -90, RED, 0),
    ("swap", 112, -90, RED, 1),
    ("undo", 168, 0, TEAL, 0),
]


def source_tiles():
    # PNG rows follow grain. Rotate the source axis to run along stock X.
    walnut = Image.open(WOOD).convert("RGB").transpose(Image.Transpose.TRANSPOSE)
    # A second, studio-drawn pale wood tile from periodic bands in the same frame.
    v, u = np.mgrid[:N, :N] * (2 * np.pi / N)
    p = v + 0.07 * np.sin(u + np.sin(2 * v)) + 0.024 * np.sin(3 * u + v)
    tone = 0.92 + 0.06 * np.sin(7 * p) + 0.045 * np.cos(38 * p) - 0.12 * np.cos(13 * p)**12
    Image.fromarray((tone[..., None] * [218, 165, 104]).astype("uint8")).save(WORK / "ash.png")
    return [np.tile(np.asarray(t), (2, 4, 1)) for t in
            (walnut.resize((N, N), Image.Resampling.LANCZOS), Image.open(WORK / "ash.png"))]


def placements():
    a = Image.new("L", (4*N, 2*N))
    d = ImageDraw.Draw(a)
    def poly(points, k):
        d.polygon([(x * P, (42-y)*P) for x, y in points], fill=k)
    # 0 paint, 1 cream, 2 wood. The broad strip and number are deliberate decoration.
    d.rectangle((0, 70*P, 4*N, 84*P), 2)
    d.rectangle((0, 66*P, 4*N, 67*P), 1)
    d.text((56*P, 20*P), "07", font=ImageFont.truetype(FONT, 31*P, index=1), anchor="mm", fill=1)
    poly([(35,-9),(45,-6),(61,-4),(58,-5),(77,-3),(58,-7),(43,-8)], 1)
    poly([(69,-18),(74,-10),(82,-11),(87,-8),(97,-12),(95,-16),(101,-19),
          (88,-19),(86,-22),(79,-21),(76,-23)], 1)
    poly([(71,-17),(75,-12),(82,-13),(88,-10),(95,-13),(92,-16),
          (97,-18),(84,-18),(84,-20),(78,-19),(77,-21)], 2)
    poly([(139,15),(158,19),(163,19),(154,16),(141,14)], 1)
    return np.asarray(a)


def finish(wood, colour):
    panel = np.empty_like(wood)
    panel[:] = colour
    panel[MASK == 1] = CREAM
    panel[MASK == 2] = wood[MASK == 2]
    return panel


def end_image(x):
    # An independent, invented section source. No interior is inferred from walnut.png.
    z, y = np.mgrid[:16*P, :84*P]
    y, z = (y + 0.5)/P - 42, 8 - (z + 0.5)/P
    radius = np.hypot(y + 6 - 0.085*x, z + 17 + 0.03*x)
    phase = 2*np.pi * (radius / 3.82 + 0.06*np.sin(y*0.63 + x*0.06))
    tone = 0.92 - 0.24*((1 + np.cos(phase))/2)**8 + 0.065*np.sin(phase)
    return (tone[..., None]*[187, 111, 67]).astype("uint8")


def timed(fn):
    times = []
    for _ in range(5):
        start = time.perf_counter()
        value = fn()
        times.append((time.perf_counter() - start)*1000)
    return value, round(statistics.median(times), 3)


def changed(a, b):
    return int(np.any(a != b, axis=2).sum())


def ordinary(name, flat, colour, wood):
    # This control has only an opaque unlit face. Two exact palette keys suffice here.
    if name == "tint":
        flat = flat.copy()
        flat[np.all(flat == TEAL, axis=2)] = colour
    if name == "swap":
        flat = flat.copy()
        exposed = ~np.all(flat == RED, axis=2) & ~np.all(flat == CREAM, axis=2)
        flat[exposed] = wood[exposed]
    if name == "undo":
        return ORIGINAL
    return flat


TILES = source_tiles()
MASK = placements()
ORIGINAL = finish(TILES[0], TEAL)
Image.fromarray(ORIGINAL).save(WORK / "supplied.png")
# Independent baseline uses a saved, unlayered PNG plus four prepared ends.
flat = np.array(Image.open(WORK / "supplied.png"))
ends, prep = {}, {}
for length in (168, 150, 130, 112):
    tile, prep[length] = timed(lambda: end_image(length))
    path = WORK / f"end{length}.png"
    Image.fromarray(tile).save(path)
    ends[length] = np.array(Image.open(path))
observations = {}
for name, length, degrees, colour, source in STATES:
    flat, f_ms = timed(lambda: ordinary(name, flat, colour, TILES[source]))
    (layered, section), r_ms = timed(lambda: (finish(TILES[source], colour), end_image(length)))
    assert np.array_equal(flat, layered) and np.array_equal(section, ends[length])
    assert np.array_equal(layered[71*P:, :N], layered[71*P:, N:2*N])
    assert tuple(layered[48*P, 54*P]) == CREAM
    assert (layered[57*P, 83*P] == TILES[source][57*P, 83*P]).all()
    if name.startswith("cut"):
        assert np.array_equal(layered[:, :length*P], previous[:, :length*P])
    observations[name] = dict(length_mm=length, turn_deg=degrees, flat_ms=f_ms, recipe_ms=r_ms,
                              witness_cream_px=int(np.sum(MASK[:30*P, 138*P:length*P] == 1)),
                              stale_end_changed_px=changed(section, ends[168]),
                              atlas_crop_delta_px=changed(layered[:, :length*P], previous[:, :length*P])
                              if name not in ("base", "undo") else None)
    previous = layered
    for route, face, end in (("plain", flat, ends[length]), ("recipe", layered, section)):
        key = WORK / (name + route)
        Image.fromarray(face).save(str(key)+"-top.png")
        Image.fromarray(end).save(str(key)+"-end.png")
    if name.startswith("cut"):
        Image.fromarray(flat).save(WORK/f"{name}stale-top.png")
        Image.fromarray(ends[168]).save(WORK/f"{name}stale-end.png")
assert np.array_equal(previous, ORIGINAL)
assert observations["cut1"]["witness_cream_px"] < observations["base"]["witness_cream_px"]
assert observations["cut2"]["witness_cream_px"] == 0
(WORK / "states.json").write_text(json.dumps(STATES))
subprocess.run([BLENDER, "-b", "--factory-startup", "-t", "4", "--python-exit-code", "1",
                    "-P", str(HERE / "mesh.py")], check=True,
                   env=dict(os.environ, TMPDIR=str(WORK), PYTHONDONTWRITEBYTECODE="1"))

geometry = json.loads((WORK / "geometry.json").read_text())
views = {}
for name, *_ in STATES:
    a, b = (Image.open(WORK/f"{name}{route}.png").convert("RGB") for route in ("plain", "recipe"))
    play = [p.resize((140,100), Image.Resampling.LANCZOS) for p in (a,b)]
    views[name] = [a,b,*play]
    diffs = [np.abs(np.asarray(p, dtype=int) - np.asarray(q, dtype=int))
             for p, q in ((a,b), play)]
    observations[name].update(close_play_changed_px=[int(np.any(d,axis=2).sum()) for d in diffs],
                              close_play_max_rgb=[int(d.max()) for d in diffs])
    assert max(d.max() for d in diffs) <= 2
    if name.startswith("cut"):
        stale = Image.open(WORK/f"{name}stale.png").convert("RGB")
        old_diff = [changed(np.asarray(a), np.asarray(stale)),
                    changed(np.asarray(play[0]), np.asarray(stale.resize((140,100), Image.Resampling.LANCZOS)))]
        assert min(old_diff) > 0
        observations[name]["stale_close_play_changed_px"] = old_diff
for a,b in zip(views["base"], views["undo"]):
    assert np.array_equal(a, b)
assert geometry["undo"] == geometry["base"]
ambiguous = TILES[0].copy()
ambiguous[72*P:74*P, 48*P:50*P] = TEAL
miscoloured = changed(ordinary("tint", finish(ambiguous, TEAL), RED, ambiguous), finish(ambiguous, RED))
assert miscoloured == 256
# Color probes measured in the surviving atlas, away from chamfers and the hole.
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

report = dict(
    versions=dict(blender=geometry.pop("blender"), python=sys.version.split()[0], pillow=PIL.__version__, numpy=np.__version__),
    source_sha256={p.name:digest(p) for p in (WOOD, WORK/"ash.png", WORK/"supplied.png")},
    end_preparation_ms=prep, observations=observations, geometry=geometry,
    all_rgb_inputs_identical_across_paths=True, both_undo_renders_identical=True,
    colour_key_collision_changed_px=miscoloured,
    fresh_end_changes=3, hand_repaints=0,
    note="Median of 5 warm CPU calls per edit. Excludes encoding, file reads, Blender and artist time. See README."
)
(WORK/"measurements.json").write_text(json.dumps(report, indent=2)+"\n")

paper = Image.new("RGB", (1304, 1690), "#F8F7F3")
draw = ImageDraw.Draw(paper)
def label(x, y, line, size=18, heavy=False, colour="#273234"):
    draw.text((x,y), line, fill=colour, font=ImageFont.truetype(FONT,size,index=int(heavy)),anchor="lt")

label(32,30,"07    /    The luggage tag",34,True)
label(32,83,"The scratch and chip stay put. A small mark near the right end goes with the offcut.",22)
for x,s in [(32,"Stock"),(190,"Fixed UV  ·  fresh end image"),(598,"Saved masks  ·  local coordinates"),
            (1006,"UV at play"),(1148,"Local at play")]:
    label(x,140,s,18,True)
for i,(name, title, caption) in enumerate([
    ("base", "168 mm", "Walnut"),
    ("cut1", "150 mm", "Retinted"),
    ("cut3", "112 mm", "Third cut"),
    ("turn", "Quarter turn", "Clockwise"),
    ("swap", "New image", "Long face"),
]):
    y = 174+i*274
    draw.line((32, y-9, 1272, y-9), fill="#C5CBC8")
    label(32,y+84,title,22,True)
    label(32,y+122,caption,18)
    for j,img in enumerate(views[name]):
        if j < 2:
            img = img.crop((42,30,532,390)).resize((355,261), Image.Resampling.LANCZOS)
            paper.paste(img,(190+j*408,y))
        else:
            paper.paste(img,(998+(j-2)*144,y+80))
label(32,1560,"Four end images at the same scale",19,True)
label(32,1594,"The cut position selects a section of",17)
label(32,1618,"a separate, invented ring pattern.",17)
for i,x in enumerate((168,150,130,112)):
    x0 = 417 + 218*i
    label(x0,1560,f"{x} mm",18,True)
    paper.paste(Image.fromarray(ends[x]).resize((200,38), Image.Resampling.LANCZOS),(x0,1600))
paper.save(WORK/"tag.webp", quality=93)
print(json.dumps(report, indent=2))
