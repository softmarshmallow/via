"""Read the nine rail requests from disk. Requires Pillow, no Via installation."""

from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image, ImageChops


# The same six surfaces, triangles, UVs and texture bindings as the standalone rail.
READER = run_path(str(Path(__file__).resolve().parents[1] / "09/check.py"))
JOBS = ("original", "first", "missing", "retry", "far-only", "ambiguous",
        "remap", "mask", "removed")
COMPLETE = {"original", "remap", "mask", "removed"}
OUTPUTS = ["close", "far", "pair", "scene", "badge"]
ART = Path(__file__).resolve().parents[4] / "examples/appearance/rail/art"


def availability(folder, report):
    """Check each request against both its report and the actual export directory."""
    name = folder.name
    complete = name in COMPLETE
    expected = OUTPUTS if complete else ["badge"]
    if name == "far-only":
        expected = ["far", "badge"]
    assert report["job"] == ("complete" if complete else "incomplete"), name
    assert report["current"] == expected, name
    assert report["held"] == [item for item in OUTPUTS if item not in expected], name
    assert report["preview"]["labelled"] == (not complete), name
    current = folder / "current"
    assert (folder / "preview.png").is_file() == (not complete), name
    for item in expected:
        status = "authorised_omission" if name == "far-only" and item == "far" else "verified"
        assert report["status"][item] == status, (name, item)
    if not complete:
        allowed = {"badge.png", "far"} if name == "far-only" else {"badge.png"}
        assert {p.name for p in current.iterdir()} == allowed, (name, "held output leaked")
    return [level for level in ("close", "far") if level in expected]


def scene(current):
    """A single instance must actually use the pair, in close then distant order."""
    pack = "".join((current / "pack.toml").read_text().split())
    assert pack == '[asset.door_rail]file="close/rail.gltf"detail=["far/rail.gltf"]'
    assert 'pack="pack.toml"' in "".join((current / "world.toml").read_text().split())
    doc = json.loads((current / "build/manifest.json").read_bytes())
    (name, asset), = doc["assets"].items()
    assert name == "door_rail" and asset["source"] == "model" and not asset["stand_in"]
    assert [f["path"] for f in asset["files"]] == ["close/rail.gltf", "far/rail.gltf"]
    assert doc["instances"]["count"] == 1
    assert [c["instances"][name] for c in doc["chunks"] if name in c["instances"]] == [[0, 1]]


def model(folder, original, timber):
    """The PNGs must be those reached through the six faces of this glTF."""
    assert {p.name for p in folder.iterdir()} == {
        "rail.gltf", "face.png", "wood.png", "left.png", "end.png"
    }, folder
    assert (folder / "rail.gltf").read_bytes() == original, (folder, "geometry or bindings changed")
    for slot in ("wood", "left", "end"):
        art = timber + (".png" if slot == "wood" else "-end.png")
        size = (168, 168) if slot == "wood" else (168, 72)
        expected = READER["png"](ART / art, size)
        assert READER["png"](folder / (slot + ".png"), size) == expected, (folder, slot)
    return READER["png"](folder / "face.png", (1008, 168) if folder.name == "close" else (504, 84))


def front(name):
    """Reconstruct from the artist's inputs, including the 128 mm move."""
    first = name == "original"
    image = Image.new("RGB", (1008, 168), "#24615C" if first else "#973F2D")
    shallow = READER["png"](ART / "shallow.png", image.size, "L")
    if first:
        image.paste("#E5C996", mask=shallow)
    elif name in ("remap", "mask"):
        image.paste("#E5C996", (512, 0, 812, 168), shallow.crop((0, 0, 300, 168)))
    grain = Image.new("RGB", image.size)
    with Image.open(ART / ("walnut.png" if first else "ash.png")) as tile:
        for x in range(0, image.width, 168):
            grain.paste(tile, (x, 0))
    if first:
        image.paste(grain, mask=READER["png"](ART / "deep.png", image.size, "L"))
    else:
        image.paste(grain.crop((0, 140, 1008, 168)), (0, 140))
    return image


def check(root):
    reports = {name: json.loads((root / name / "report.json").read_bytes()) for name in JOBS}
    earlier = reports["original"]["source"]
    replacement = reports["first"]["source"]
    assert earlier != replacement
    original = READER["check_model"](root / "original/current/close/rail.gltf")
    assert json.loads(original)["nodes"] == [{"mesh": 0, "name": "door_rail"}]
    mask = root / "registered.png"
    registered = reports["mask"]["inputs"]["edit"]["registered_mask"]
    assert registered == sha256(mask.read_bytes()).hexdigest()
    assert reports["remap"]["inputs"]["edit"]["offset_mm"] == 128
    assert reports["removed"]["inputs"]["edit"] == "removed"
    grant = dict(source=replacement, relationship="long_scratch", reason="missing",
                 output="far", action="omit")
    faces, previews, badges = {}, {}, set()
    omission = f"{replacement}/long_scratch/missing/far"
    for name, report in reports.items():
        folder = root / name
        current = folder / "current"
        levels = availability(folder, report)
        inputs = report["inputs"]
        encoded = (json.dumps(inputs, sort_keys=True, indent=2) + "\n").encode()
        assert report["source"] == sha256(encoded).hexdigest(), name
        assert inputs["stock"] == ("A" if name == "original" else "B"), name
        assert inputs["geometry"] == sha256(original).hexdigest(), name
        assert report["permission"] == (grant if name in ("far-only", "ambiguous") else None), name
        assert report["earlier"] == (None if name in ("original", "first") else earlier), name
        assert report["omissions"] == ([omission] if name == "far-only" else []), name
        badge = READER["png"](current / "badge.png", (64, 64))
        assert len(badge.getcolors()) == 3, name
        badges.add(badge.tobytes())
        if name in COMPLETE:
            assert report["reason"] is None and report["preview"]["omitted"] == [], name
            scene(current)
        else:
            assert report["source"] == replacement, name
            assert report["relationship"] == "long_scratch", name
            assert report["reason"] == ("ambiguous" if name == "ambiguous" else "missing"), name
            assert report["part"] == "rail" and report["remedy"] == "locate_or_remove", name
            assert report["affected"] == OUTPUTS[:-1], name
            assert report["preview"] == {"labelled": True, "omitted": ["long_scratch"]}, name
            preview = READER["png"](folder / "preview.png", (1008, 240))
            assert preview.crop((0, 72, 1008, 240)) == front("removed"), name
            for y0, y1 in ((0, 40), (40, 72)):
                line = preview.crop((0, y0, 1008, y1))
                assert line.getcolors(1) is None, (name, "blank preview label")
            previews[name] = preview
        for level in levels:
            face = model(current / level, original, "walnut" if name == "original" else "ash")
            expected = front(name).resize(face.size, Image.Resampling.NEAREST)
            assert face == expected, (name, level, ImageChops.difference(face, expected).getbbox())
            faces[name, level] = face

    assert len(badges) == 1
    assert previews["first"] == previews["missing"] == previews["retry"] == previews["far-only"]
    assert previews["ambiguous"] != previews["missing"]
    assert faces["far-only", "far"] == faces["removed", "far"]
    marked = faces["removed", "close"].copy()
    marked.paste("#E5C996", mask=READER["png"](mask, marked.size, "L"))
    assert marked == faces["mask", "close"]
    changed = {}
    for level in ("close", "far"):
        moved = faces["remap", level]
        assert moved == faces["mask", level]
        changed[level] = READER["changed"](moved, faces["removed", level])
    return dict(jobs=len(reports), incomplete_previews=len(previews), models=len(faces),
                face_pixels=sum(f.width * f.height for f in faces.values()),
                scenes=len(reports)-len(previews), badges=len(reports),
                missing=reports["missing"]["current"], far_only=reports["far-only"]["current"],
                remapped_pixels=changed)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O so the checks execute.")
    print(json.dumps(check(Path(sys.argv[1])), indent=2))
