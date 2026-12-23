"""An independent studio finish. Only NumPy, Pillow and the delivered files are used."""

import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image


def read(folder):
    drawing = json.loads((folder / "drawing.json").read_bytes())
    hashes = drawing["hashes"]
    for name in ("handoff.json", "samples.csv", "input.png", "panel.png", "visibility.png", "distance.png"):
        if hashes[name] != sha256((folder / name).read_bytes()).hexdigest():
            raise ValueError(f"The transferred {name} changed. Rebuild the handoff from its source.")
    data = json.loads((folder / "handoff.json").read_bytes())
    grid = data["grid"]
    if (data["format"] != "via-appearance-1" or grid["rows"] != "top_first" or grid["filter"] != "nearest"
            or grid["unit"] != "mm" or data["images"]["distance"]["positive"] != "outside"):
        raise ValueError("Expected registered nearest samples on the front in millimetres.")
    w, h = grid["samples"]
    table = np.loadtxt(folder / "samples.csv", delimiter=",", skiprows=1, ndmin=2)
    table = table.reshape((h, w, 7))

    def decoded(name, index, axis=0):
        low, high = data["images"][name]["ranges"][axis]
        return low + table[:, :, index]*(high-low)/65535

    return (data, decoded("panel", 2), decoded("panel", 3, 1),
            decoded("distance", 5), decoded("visibility", 6))


def model(width, height):
    """A small plaque, face +Z, lower edge at Y = 0. Bind both material images by URI."""
    half = width/2000
    high = height/1000
    positions, normals, uv = [], [], []
    corners = [(x, h, z) for z in (0, -.012) for x, h in ((-half, 0), (half, 0), (half, high), (-half, high))]
    for face, n in (((0, 1, 2, 3), (0, 0, 1)), ((7, 6, 5, 4), (0, 0, -1)),
                    ((0, 4, 5, 1), (0, -1, 0)), ((1, 5, 6, 2), (1, 0, 0)),
                    ((2, 6, 7, 3), (0, 1, 0)), ((3, 7, 4, 0), (-1, 0, 0))):
        for j in (0, 1, 2, 0, 2, 3):
            x, y, z = corners[face[j]]
            positions.append((x, y, z))
            normals.append(n)
            uv.append(((x/half+1)/2, 1-y/high) if n[2] == 1 else (float(j in (1, 2)), .02))
    content = bytearray()
    views, acc = [], []
    for rows in (positions, normals, uv):
        values = np.asarray(rows, dtype="<f4")
        views.append(dict(buffer=0, byteOffset=len(content), byteLength=values.nbytes))
        acc.append(dict(bufferView=len(acc), componentType=5126, count=len(rows),
                        type=f"VEC{values.shape[1]}", min=values.min(0).tolist(), max=values.max(0).tolist()))
        content.extend(values.tobytes())
    uri = "data:application/octet-stream;base64," + b64encode(content).decode()
    return dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)],
                meshes=[dict(primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), material=0)])],
                buffers=[dict(byteLength=len(content), uri=uri)], bufferViews=views, accessors=acc,
                materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),
                                                           metallicRoughnessTexture=dict(index=1)))],
                textures=[dict(source=i, sampler=0) for i in range(2)],
                samplers=[dict(wrapS=33071, wrapT=33071, minFilter=9728, magFilter=9728)],
                images=[dict(uri="enamel.png"), dict(uri="finish.png")])


def make(folder, destination):
    data, u, v, distance, opened = read(folder)
    w, h = data["grid"]["extent_mm"]
    width, height = data["grid"]["samples"]
    with Image.open(folder / "input.png") as supplied:
        rgb = np.array(supplied.resize((width, height), Image.Resampling.LANCZOS))
    # Centre the illustration in the registered frame. The artist chooses all colours and gloss.
    x, y = (u/w-.5)*160, (v/h-.5)*120
    inside = distance <= 0
    gold = (distance <= 0) & (distance > -1.7)
    sky = np.array([18, 55, 80])+((y+30)/60)[:, :, None]*[4, 27, 31]
    sun = np.hypot(x-13, y-8)
    sky[sun < 11] = [248, 188, 82]
    sky[(sun > 13) & (sun < 14)] = [225, 160, 71]
    ridge = np.minimum(abs(x+23)*.83-11, abs(x+4)*1.14-4)
    sky[y < -ridge] = [54, 138, 141]
    sky[(y < -ridge) & (y > -ridge-1.5)] = [178, 215, 187]
    sky[y < 5*np.cos(.12*x)-11] = [12, 47, 60]
    sky[(y < -14) & (y > -25) & (y % 4 < 1) & (abs(x-13) < 13+5*np.cos(y))] = [199, 151, 74]
    rgb[inside] = np.uint8(np.clip(sky[inside], 0, 255))
    gold |= (distance > 2) & (distance < 3)
    gold |= np.hypot(abs(x)-71, abs(y)-51) < 2.8
    rgb[gold] = [222, 168, 86]
    threshold = data["minimum_margin"]["threshold_mm"]
    rough = .73 - .49*opened*(distance > threshold)
    orm = np.stack([np.full_like(rough, 255), np.rint(rough*255), gold*216], axis=2)
    destination.mkdir(parents=True, exist_ok=False)
    Image.fromarray(rgb).save(destination / "enamel.png")
    Image.fromarray(np.uint8(orm)).save(destination / "finish.png")
    (destination / "studio.gltf").write_text(json.dumps(model(w, h), indent=2)+"\n", encoding="utf-8", newline="\n")
    (destination / "pack.toml").write_text('[asset.studio]\nfile = "studio.gltf"\n', encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handoff", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        make(args.handoff, args.destination)
    except (KeyError, OSError, ValueError) as exc:
        parser.error(str(exc))
