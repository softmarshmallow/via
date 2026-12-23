"""Read actual Godot textures, placement rows and frames without importing Via or its drawings."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import tomllib

import numpy as np
from PIL import Image


RAILS = ("walnut", "ash", "restored", "repeat")
STATES = ("stock", "west", "both", "middle", "undo", "clean", "spill")
NAMES = ("west", "row#middle", "plain")
ASSIGN = ("000", "100", "120", "020", "000", "020", "000")


def read(path):
    return json.loads(path.read_bytes())


def pixels(path):
    with Image.open(path) as image:
        return np.array(image.convert("RGB"))


def bindings(path, files):
    """Read the material through its primitive and texture indices, including embedded images."""
    files.add(path)
    raw = path.read_bytes()
    if raw.startswith(b"glTF"):
        size, = struct.unpack_from("<I", raw, 12)
        doc = json.loads(raw[20:20+size])
        binary = raw[28+size:]
    else:
        doc = json.loads(raw)
    for mesh in doc["meshes"]:
        for primitive in mesh["primitives"]:
            pbr = doc["materials"][primitive["material"]]["pbrMetallicRoughness"]
            maps = {}
            for key, channel in (("baseColorTexture", "color"), ("metallicRoughnessTexture", "roughness")):
                if key not in pbr:
                    continue
                source = doc["textures"][pbr[key]["index"]]["source"]
                ref = doc["images"][source]
                if "uri" in ref:
                    image = path.parent / ref["uri"]
                    files.add(image)
                else:
                    view = doc["bufferViews"][ref["bufferView"]]
                    start = view.get("byteOffset", 0)
                    image = BytesIO(binary[start:start+view["byteLength"]])
                maps[channel] = pixels(image)
            yield maps


def model(folder, screen, got):
    manifest = read(folder / "build/manifest.json")
    assert got["id"] == manifest["id"]
    root = (folder / "build" / manifest["locations"]["pack_root"]).resolve()
    files, seen, ids = set(), set(), {}
    triangles = 0
    for asset, surfaces in got["surfaces"].items():
        entry = manifest["assets"][asset]
        count = sum(x["triangles"] for x in surfaces)
        triangles += count * sum(row[0] == asset for row in got["instances"].values())
        if asset == "cap":
            continue
        assert count == entry["triangles"][0]
        first, *detail = entry["files"]
        for surface, material in zip(surfaces, bindings(root / first["path"], files), strict=True):
            assert "color" in material
            if "roughness" in material:
                assert surface["roughness"] == surface["metallic"]
            for name, data in material.items():
                index = surface[name]
                seen.add(index)
                slot = got["textures"][index]
                actual = pixels(screen / slot["file"])
                assert np.array_equal(data, actual), (screen.name, asset, name)
                assert actual.shape[:2] == (slot["height"], slot["width"])
                ids.setdefault(asset, []).append(sha256(actual.tobytes()).hexdigest())
        for item in detail:
            # Detail copies travel in the pack. The loader draws the first model.
            far = list(bindings(root / item["path"], files))
            assert far[0]["color"].shape == (84, 504, 3)
    assert seen == set(range(len(got["textures"])))
    return dict(build=manifest["id"], model_and_image_bytes=sum(p.stat().st_size for p in files),
                instances=got["instances"], model_triangles=triangles, texture_resources=len(seen),
                texture_image_bytes=sum(t["bytes"] for t in got["textures"]), maps=ids)


def check(root):
    cases = read(root / "cases.json")
    screens = root / "screens"
    loaded = read(screens / "loaded.json")
    actual = loaded.pop("cases")
    assert actual.keys() == cases.keys()
    expected = {*RAILS, *STATES, "studio"}
    assert set(cases) in (expected, expected | {"outside"})
    result, inputs, frames = {}, {}, {}
    for tag, case in cases.items():
        folder = root / case["folder"]
        target = screens / tag
        observed = actual[tag]
        row = result[tag] = model(folder, target, observed)
        assert row["build"] == case["build"]
        for frame in ("close", "play", *(("group",) if tag in STATES else ())):
            data = pixels(target / (frame+".png"))
            assert data.shape == (540, 1200, 3) and np.ptp(data) > 60
            frames[tag, frame] = data
        if tag in STATES:
            report = read(folder / "report.json")
            assert not report["held"] and report["candidate"] == report["source"]
            assert report["candidate_build"] == row["build"]
            inputs[tag] = report["source_build"]
            row["source_build"] = inputs[tag]
            state = STATES.index(tag)
            assignments = [("panel", "exposed", "middle")[int(n)] for n in ASSIGN[state]]
            assert [report["assignments"][name] for name in NAMES] == assignments
            assert row["texture_resources"] == len(set(assignments))
            for name, asset, x in zip(NAMES, assignments, (5.4, 8, 10.6)):
                key, *pose = row["instances"][name]
                assert key == asset and np.allclose(pose, (x, .125, -8), atol=1e-6, rtol=0)
            for name, x, shift in zip(("west_cap", "middle_cap"), (5.4, 8), report["drawing"]["dx"]):
                key, *pose = row["instances"][name]
                assert key == "cap" and np.allclose(pose, (x+shift/1000, 2.625, -8), atol=1e-6, rtol=0)
        if tag in RAILS:
            row["revision"] = read(folder / "artwork.json")["revision"]
            pair = tomllib.loads((folder / "pack.toml").read_text())["asset"]["door_rail"]
            assert [pair["file"], *pair["detail"]] == ["close/rail.gltf", "far/rail.gltf"]
    for tag, code in zip(STATES, ASSIGN, strict=True):
        row = result[tag]
        assert row["maps"]["panel"] == result["stock"]["maps"]["panel"]
        changed = frames[tag, "group"] != frames["stock", "group"]
        counts = [int(np.any(section, axis=2).sum()) for section in np.split(changed, 3, axis=1)]
        assert [n > 0 for n in counts] == [x != "0" for x in code]
        row["changed_screen_pixels"] = counts
    assert inputs["undo"] == inputs["clean"] == inputs["spill"]
    assert result["ash"]["build"] == result["walnut"]["build"]
    assert result["ash"]["revision"] != result["walnut"]["revision"]
    assert result["ash"]["maps"] != result["walnut"]["maps"]
    assert not np.array_equal(frames["ash", "close"], frames["walnut", "close"])
    for before, undo in (("walnut", "restored"), ("walnut", "repeat"), ("stock", "undo"), ("stock", "spill")):
        assert result[before] == result[undo]
        for view in ("close", "play"):
            assert np.array_equal(frames[before, view], frames[undo, view])
    for tag, row in result.items():
        print(tag, *(row[k] for k in ("model_and_image_bytes", "model_triangles",
                                      "texture_resources", "texture_image_bytes")), row.get("changed_screen_pixels", ""))
    return dict(**loaded, cases=result)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for the independent comparison.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = check(args.folder)
    if args.out:
        args.out.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
