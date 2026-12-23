"""Measure pad contents in Godot after the Via load. Run after inspect.gd."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

parent = Path("target/a8-world")
work = parent / (parent / "latest.txt").read_text().strip()
runs = json.loads((work / "runs.json").read_text())
loaded = json.loads((work / "loaded.json").read_text())
states = runs["states"]
names = ["left", "row#middle", "plain"]
result = {}
frames = {}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def count(a, b):
    return [int(np.sum(np.abs(p-q).max(axis=2) > 4))
            for p, q in zip(np.split(a, 3, axis=1), np.split(b, 3, axis=1))]

assert set(loaded) == set((work / "list.txt").read_text().splitlines())
for key, rows in loaded.items():
    _, tag, route = key.split("/")
    d = work / key
    wanted = states[tag] if route != "input" else states["base"]
    ids = wanted[route]["ids"] if route != "input" else ["stock"]*3
    assert rows["texture_resources"] == len(set(ids))
    for k, name in enumerate(names):
        asset, x, y, z, surfaces, vertices = rows[name]
        assert asset == ids[k] and abs(x - (k-1)*2.2) < .00001
        assert [y, z, surfaces, vertices] == [0, 0, 1, 36]
        rgb = Image.open(d / (asset+".png")).convert("RGB")
        assert rgb.size == (768, 480) and sha(rgb.tobytes()) == wanted["rgb"][k]
    frame = np.asarray(Image.open(d/"screen.png").convert("RGB"), dtype=np.int16)
    assert frame.shape == (288, 1200, 3)
    frames[tag, route] = frame
    result[key] = dict(pad_resources=rows["texture_resources"],
                       assigned=ids, screen_sha256=sha(frame.astype(np.uint8).tobytes()))

for tag, rec in states.items():
    scripted = frames[tag,"script"]
    fixed = frames[tag,"slots"]
    diff = count(scripted, frames["base","script"])
    prev = count(scripted, previous) if tag != "base" else [0]*3
    previous = scripted
    assert [bool(z) for z in diff] == [bool(z) for z in rec["changed_from_base"]]
    assert np.array_equal(fixed, scripted)
    result["shared/"+tag+"/script"].update(changed_from_base=diff, changed_from_previous=prev)
    print(tag, diff, prev)
assert np.array_equal(frames["slide","input"], frames["base","script"])
assert np.array_equal(frames["restore","script"], frames["base","script"])
assert np.array_equal(frames["undo","script"], frames["base","script"])
(work/"comparison.json").write_text(json.dumps(result, indent=2)+"\n")

# Present five unscaled captures. All checks above use the full PNGs.
sheet = Image.new("RGB", (1232, 1518), "#111c25")
ink = ImageDraw.Draw(sheet)
def label(x,y,text,size,colour):
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc",size)
    ink.text((x,y),text,font=font,fill=colour)
label(40,18,"One finish, three placements",34,"#fff8e8")
for ix,text in enumerate(("A    Named placement","B    Generated placement","C    Ordinary copy")):
    label(41+ix*400,73,text,21,"#81d0bc")
for i,(tag,caption) in enumerate([
        ("base","01    Shared at the start and after either undo"),
        ("slide","02    Slide A’s cover 520 mm to the right"),
        ("raise","03    Raise A’s cover another 1.25 m"),
        ("erase","04    Keep the cover and remove only A’s old spill"),
        ("generated","05    Restore A, then slide B’s cover 520 mm")]):
    top = 115 + i*279
    label(41,top,caption,21,"#fff8e8")
    frame = Image.fromarray(frames[tag,"script"].astype(np.uint8))
    sheet.paste(frame.crop((0,28,1200,260)), (16,top+33))
sheet.save(work/"placements.webp", quality=93)
