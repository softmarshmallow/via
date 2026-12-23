"""Read the five delivered glTFs and compare their bound PNGs with the original art.

Run with Pillow and two directories as arguments, the source art and the five exports.
"""

from base64 import b64decode
import json
from pathlib import Path
import struct
import sys

from PIL import Image, ImageChops


FACE = (1008, 168)
END = (168, 72)
# Each outward normal gives the binding and the expected UV at a corner in mm.
# glTF UVs start at the top left. The bare wood repeats every 42 mm.
SIDES = {
    (0, 0, 1): ("face.png", lambda x, y, z: (x / 252, 1 - y / 42)),
    (1, 0, 0): ("end.png", lambda x, y, z: (y / 42, -z / 18)),
    (-1, 0, 0): ("left.png", lambda x, y, z: (1 - y / 42, -z / 18)),
    (0, 0, -1): ("wood.png", lambda x, y, z: (6 - x / 42, 1 - y / 42)),
    (0, 1, 0): ("wood.png", lambda x, y, z: (x / 42, 1 + z / 42)),
    (0, -1, 0): ("wood.png", lambda x, y, z: (x / 42, 1 - (18 + z) / 42)),
}


def check_model(path):
    """Follow the real triangles, material indices and texture references of this box."""
    raw = path.read_bytes()
    doc = json.loads(raw)
    root, = doc["scenes"][doc.get("scene", 0)]["nodes"]
    node = doc["nodes"][root]
    assert not {"children", "matrix", "translation", "rotation", "scale"}.intersection(node)
    buffer, = doc["buffers"]
    data = b64decode(buffer["uri"].split(",", 1)[1], validate=True)

    def read(index):
        acc = doc["accessors"][index]
        view = doc["bufferViews"][acc["bufferView"]]
        start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        count = {"VEC2": 2, "VEC3": 3, "SCALAR": 1}[acc["type"]]
        component = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[acc["componentType"]]
        item = struct.Struct("<" + component * count)
        stride = view.get("byteStride", item.size)
        return [item.unpack_from(data, start + i*stride) for i in range(acc["count"])]

    triangles = {normal: [] for normal in SIDES}
    for part in doc["meshes"][node["mesh"]]["primitives"]:
        attrs = part["attributes"]
        assert part.get("mode", 4) == 4 and "COLOR_0" not in attrs
        positions, uv = read(attrs["POSITION"]), read(attrs["TEXCOORD_0"])
        normal, = set(read(attrs["NORMAL"]))
        name, project = SIDES[normal]
        mat = doc["materials"][part["material"]]
        pbr = mat["pbrMetallicRoughness"]
        assert pbr.get("baseColorFactor", [1]*4) == [1]*4
        ref = pbr["baseColorTexture"]
        assert "extensions" not in ref and ref.get("texCoord", 0) == 0
        tex = doc["textures"][ref["index"]]
        assert doc["images"][tex["source"]]["uri"] == name, (path, name)
        sampler = doc["samplers"][tex["sampler"]]
        assert sampler["magFilter"] == sampler["minFilter"] == 9728
        assert sampler["wrapS"] == (10497 if name == "wood.png" else 33071)
        assert sampler["wrapT"] == 33071

        indices = [i for (i,) in read(part["indices"])]
        for offset in range(0, len(indices), 3):
            ids = indices[offset:offset+3]
            coords = []
            for i in ids:
                xyz = tuple(round(v * 1000, 4) for v in positions[i])
                for value, n, limits in zip(xyz, normal, [(0, 252), (0, 42), (-18, 0)]):
                    assert value in limits and (not n or value == limits[int(n > 0)])
                expected = project(*xyz)
                assert all(abs(x-y) < 1e-6 for x, y in zip(uv[i], expected)), (name, xyz, uv[i])
                coords.append(expected)
            # Outward winding in physical space means clockwise in top-first UVs.
            a, b, c = coords
            assert (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0]) < 0
            triangles[normal].append(set(coords))
    for normal, pair in triangles.items():
        assert len(pair) == 2, (path, normal)
        # Shared edge must be a diagonal, so each texel belongs to the rectangle.
        a, b = pair[0] & pair[1]
        assert a[0] != b[0] and a[1] != b[1], (path, normal)
    return raw


def png(path, size, mode="RGB"):
    with Image.open(path) as image:
        assert (image.format, image.size, image.mode) == ("PNG", size, mode), path
        assert "transparency" not in image.info, path
        if mode == "L":
            assert not any(image.histogram()[1:255]), path
        return image.copy()


def changed(before, after):
    r, g, b = ImageChops.difference(before, after).split()
    delta = ImageChops.lighter(r, ImageChops.lighter(g, b))
    return sum(delta.histogram()[1:])


def check(art, models):
    results = {}
    model = check_model(models / "start/rail.gltf")
    left = png(art / "walnut-end.png", END)
    for step in ("start", "paint", "wood", "damage", "end"):
        folder = models / step
        assert (folder / "rail.gltf").read_bytes() == model, (step, "model or bindings")
        face = png(folder / "face.png", FACE)
        end = png(folder / "end.png", END)
        top = "#24615C" if step == "start" else "#973F2D"
        wood = "walnut" if step in ("start", "paint") else "ash"
        masks = "alternate-" if step in ("damage", "end") else ""
        cut = "ash" if step == "end" else "walnut"
        shallow = png(art / f"{masks}shallow.png", FACE, "L")
        deep = png(art / f"{masks}deep.png", FACE, "L")
        tile = png(art / f"{wood}.png", (168, 168))
        assert png(folder / "wood.png", tile.size).tobytes() == tile.tobytes(), (step, "wood")
        assert png(folder / "left.png", END).tobytes() == left.tobytes(), (step, "left")
        grain = Image.new("RGB", FACE)
        for x in range(0, FACE[0], tile.width):
            grain.paste(tile, (x, 0))
        expected = Image.new("RGB", FACE, top)
        expected.paste("#E5C996", mask=shallow)
        expected.paste(grain, mask=deep)
        assert expected.tobytes() == face.tobytes(), (step, "front", changed(expected, face))
        assert png(art / f"{cut}-end.png", END).tobytes() == end.tobytes(), (step, "end")
        assert deep.crop((0, 140, 1008, 168)).getextrema() == (255, 255)
        overlap = ImageChops.multiply(shallow, deep).histogram()[255]
        assert overlap > 0
        row = dict(top=ImageChops.lighter(shallow, deep).histogram()[0],
                   undercoat=shallow.histogram()[255] - overlap, wood=deep.histogram()[255],
                   overlap_showing_wood=overlap)
        if step != "start":
            row.update(face_changed=changed(old_face, face), end_changed=changed(old_end, end))
        old_face, old_end = face, end
        results[step] = row
    return results


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O so the checks execute.")
    print(json.dumps(check(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
