"""Flat mapping control for A8, independent of the tag files. Run at Via root."""
from pathlib import Path
from time import perf_counter_ns
from statistics import median
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw

out = Path("target/a8-rail")
out.mkdir(parents=True, exist_ok=True)
source = Path("examples/craft/finishes/walnut.png")
teal = [36, 97, 92]
cream = [229, 201, 150]
red = [151, 63, 45]
# Door rail, 4 pixels per mm, +X right, +Y up, face looking down +Z toward blank.
art = Image.new("L", (1008, 168))
pen = ImageDraw.Draw(art)
pen.polygon([(36, 44), (55, 47), (236, 97), (108, 69)], fill=1)
pen.polygon([(491, 9), (556, 8), (549, 19), (584, 37), (487, 73), (457, 45)], fill=1)
pen.polygon([(510, 18), (537, 13), (565, 33), (505, 59), (471, 44)], fill=2)
pen.line([(932, 105), (983, 100)], fill=1, width=5)
pen.rectangle((0, 140, 1007, 167), fill=2)
mask = np.array(art)
wood = np.array(Image.open(source).convert("RGB").transpose(Image.Transpose.TRANSPOSE).resize((168, 168)))
alternate = np.uint8(wood * [0.8, 0.78, 0.72])
def layer(width, tint, material):
    indices = mask[:, :width, None]
    return np.uint8(np.where(indices == 0, tint, np.where(indices == 1, cream, np.tile(material, (1,6,1))[:, :width])))

def differs(a, b):
    return int(np.any(a != b, axis=2).sum())

base = layer(1008, teal, wood)
tinted = base.copy()
tinted[mask == 0] = red
trimmed = tinted[:, :840]
swapped = trimmed.copy()
swapped[mask[:, :840] == 2] = np.tile(alternate, (1,5,1))[mask[:, :840] == 2]
assert np.array_equal(trimmed, layer(840, red, wood))
assert np.array_equal(np.rot90(swapped), np.rot90(layer(840, red, alternate)))
assert np.array_equal(layer(1008, teal, wood), base)
assert np.array_equal(trimmed[-28:, :168], trimmed[-28:, 168:336])
# A supplied bare end for this drawing. A single reused image is intentional.
z, u = np.indices((72, 168))
bands = 1 + .2*np.sin(.54*np.hypot(z+75, u-40))
end = np.uint8(bands[:,:,None] * [157,97,62])
Image.fromarray(end).save(out/"bare.png")
stretch = np.array(Image.fromarray(tinted).resize((840,168)))
def elapsed(f):
    values = []
    for _ in range(20):
        t = perf_counter_ns()
        f()
        values.append(perf_counter_ns()-t)
    return round(median(values)/1e6, 4)
sheet = Image.new("RGB", (1120, 600), "#fffdf5")
for k, image in enumerate((base, trimmed, swapped)):
    sheet.paste(Image.fromarray(image), (12, 12+200*k))
    sheet.paste(Image.fromarray(np.rot90(end)), (1036, 12+200*k))
sheet.save(out/"rail.webp", quality=94)
measure = {"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
           "start_and_undo":hashlib.sha256(base.tobytes()).hexdigest(),
           "end_rgb":hashlib.sha256(end.tobytes()).hexdigest(),
           "trim_vs_recipe":differs(trimmed, layer(840, red, wood)),
           "turned_swap_vs_recipe":differs(np.rot90(swapped), np.rot90(layer(840, red, alternate))),
           "trim_vs_resized":differs(trimmed, stretch),
           "lost_scratch_texels":int((mask[:,840:]==1).sum()),
           "median_ms":{"crop_copy":elapsed(lambda: tinted[:, :840].copy()),
                        "resample_layers":elapsed(lambda: layer(840, red, wood))}}
(out/"measurements.json").write_text(json.dumps(measure, indent=2)+"\n")
print(measure)
