"""Read the exported rail edits with Pillow. No Via code or drawing records."""

from base64 import b64decode
import json
from pathlib import Path
import struct
import sys

from PIL import Image, ImageChops


FULL = ("start", "paint", "edge", "edge-undo", "undo", "seated", "former", "marked", "restored")
SHORT = ("trim", "worn", "turn", "dark", "moved", "saved")
SPLIT = ("sawn", "turned", "joined")
FITTING = {"seated": 211, "moved": 80, "former": 80, "saved": 80}
TEAL, CREAM = (36, 97, 92), (229, 201, 150)
IDENTITY = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]
TURN = [0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1, 0]


def model(folder):
    """Check the actual scene, local rectangles, poses and texture bindings."""
    state = folder.name
    doc = json.loads((folder / "rail.gltf").read_bytes())
    roots = doc["scenes"][doc["scene"]]["nodes"]
    nodes = {doc["nodes"][i]["name"]: doc["nodes"][i] for i in roots}
    assert len(nodes) == len(roots) and not any("children" in n for n in nodes.values())
    buffer, = doc["buffers"]
    data = b64decode(buffer["uri"].split(",", 1)[1], validate=True)

    def read(index):
        acc = doc["accessors"][index]
        view = doc["bufferViews"][acc["bufferView"]]
        assert view["buffer"] == 0 and "sparse" not in acc
        offset = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        item = struct.Struct({(5126, "VEC3"): "<3f", (5126, "VEC2"): "<2f",
                              (5123, "SCALAR"): "<H"}[acc["componentType"], acc["type"]])
        return [item.unpack_from(data, offset + i*view.get("byteStride", item.size))
                for i in range(acc["count"])]

    if state in FITTING:
        plate = nodes.pop("Brass fitting")
        assert not {"rotation", "scale", "matrix"}.intersection(plate)
        assert plate["translation"] == [FITTING[state]/1000, .022, 0]
        parts = doc["meshes"][plate["mesh"]]["primitives"]
        xs, ys, zs = zip(*(xyz for part in parts for xyz in read(part["attributes"]["POSITION"])))
        assert [round(1000*v, 4) for v in (min(xs), max(xs), min(ys), max(ys))] == [-3, 3, -10, 10]
        assert max(zs) > 0

    spans = {"Painted rail": (0, 252 if state in FULL else 210)}
    if state in SPLIT:
        spans = {"left": (0, 100), "right": (103, 252)}
    assert nodes.keys() == spans.keys(), state
    grain = {}
    for name, (start, stop) in spans.items():
        node = nodes[name]
        assert not {"translation", "rotation", "scale"}.intersection(node)
        matrix = node.get("matrix", IDENTITY + [0, 0, 0, 1])
        expected = IDENTITY + [0, 0, 0, 1]
        if state == "turn":
            expected = TURN + [.300, -.050, .012, 1]
        if name == "right":
            expected = {"sawn": IDENTITY + [.103, 0, 0, 1], "turned": TURN + [.152, 0, 0, 1],
                        "joined": IDENTITY + [.100, 0, 0, 1]}[state]
        assert matrix == expected, (state, name, matrix)

        width = stop - start
        front = name+"-face.png" if state in SPLIT else "face.png"
        # Local XYZ in mm, glTF UVs top first. Only bare timber repeats.
        sides = {
            (0, 0, 1): (front, lambda x, y, z: (x/width, 1-y/42)),
            (1, 0, 0): ("end.png", lambda x, y, z: (y/42, -z/18)),
            (-1, 0, 0): ("left.png", lambda x, y, z: (1-y/42, -z/18)),
            (0, 0, -1): ("wood.png", lambda x, y, z: ((252-start-x)/42, 1-y/42)),
            (0, 1, 0): ("wood.png", lambda x, y, z: ((start+x)/42, 1+z/42)),
            (0, -1, 0): ("wood.png", lambda x, y, z: ((start+x)/42, 1-(18+z)/42)),
        }
        for part in doc["meshes"][node["mesh"]]["primitives"]:
            attrs = part["attributes"]
            normal, = set(read(attrs["NORMAL"]))
            image, project = sides.pop(normal)
            pbr = doc["materials"][part["material"]]["pbrMetallicRoughness"]
            ref = pbr["baseColorTexture"]
            assert pbr.get("baseColorFactor", [1]*4) == [1]*4 and "COLOR_0" not in attrs
            assert ref.get("texCoord", 0) == 0 and "extensions" not in ref
            tex = doc["textures"][ref["index"]]
            assert doc["images"][tex["source"]]["uri"] == image, (state, image)
            sampler = doc["samplers"][tex["sampler"]]
            assert sampler["wrapS"] == (10497 if image == "wood.png" else 33071)
            assert sampler["wrapT"] == 33071 and sampler["minFilter"] == sampler["magFilter"] == 9728
            positions, uv = read(attrs["POSITION"]), read(attrs["TEXCOORD_0"])
            assert part.get("mode", 4) == 4 and read(part["indices"]) == [(i,) for i in (0, 1, 2, 0, 2, 3)]
            assert len(positions) == len(uv) == len(set(positions)) == 4
            # Both outward triangles wind clockwise in top-first texture coordinates.
            for i, j, k in ((0, 1, 2), (0, 2, 3)):
                (a, b), (c, d), (e, f) = uv[i], uv[j], uv[k]
                assert (c-a)*(f-b) < (d-b)*(e-a)
            for p, pair in zip(positions, uv):
                xyz = tuple(round(v*1000, 4) for v in p)
                for x, n, bounds in zip(xyz, normal, [(0, width), (0, 42), (-18, 0)]):
                    assert x in bounds and (not n or x == bounds[int(n > 0)])
                assert all(abs(a-b) < 1e-6 for a, b in zip(pair, project(*xyz))), (state, name, xyz)
            if normal == (0, 1, 0):
                grain[name] = [round(f(u for u, v in uv)*42, 4) for f in (min, max)]
        assert not sides
    return grain


def png(path):
    with Image.open(path) as image:
        assert image.mode == "RGB" and "transparency" not in image.info
        return image.copy()


def count(image, rgb):
    return sum(n for n, c in image.getcolors(image.width * image.height) if c == rgb)


def check(root):
    face = {state: png(root / state / "face.png") for state in FULL + SHORT}
    teal, red, trim = face["start"], face["paint"], face["trim"]
    assert teal.size == red.size == (1008, 168)
    assert teal.getpixel((0, 0)) == TEAL and red.getpixel((0, 0)) == (151, 63, 45)
    assert trim == red.crop((0, 0, 840, 168)), "Cut changed the retained front"
    lost = count(red, CREAM) - count(trim, CREAM)
    assert lost == 214
    grain = {state: model(root / state) for state in FULL + SHORT + SPLIT}
    for state in grain:
        for name in ("end.png", "left.png", "wood.png"):
            if state != "dark" or name != "wood.png":
                assert (root / state / name).read_bytes() == (root / "start" / name).read_bytes()
    for before, after in (("start", "undo"), ("edge", "edge-undo"), ("marked", "restored")):
        for file in ("rail.gltf", "face.png", "pack.toml"):
            assert (root / before / file).read_bytes() == (root / after / file).read_bytes(), (after, file)

    for state, original in (("edge", red), ("worn", trim)):
        expected = original.copy()
        expected.paste(CREAM, (original.width-12, 0, original.width, 140))
        assert face[state] == expected, state
    assert face["turn"] == face["worn"]
    dark = png(root / "dark/wood.png")
    walnut = png(root / "start/wood.png")
    assert dark.size == walnut.size == (168, 168) and dark != walnut
    strip = walnut.crop((0, 140, 168, 168))
    for x in range(0, 1008, 168):
        area = (x, 140, x + 168, 168)
        assert teal.crop(area) == red.crop(area) == strip
    # This artwork has disjoint pigment and walnut colours. Reconstruct the
    # expected substitution at exactly the pixels that match the original tile.
    assert not (count(walnut, CREAM) or count(walnut, (151, 63, 45)))
    for x in range(0, 840, 168):
        area = (x, 0, x + 168, 168)
        old = face["worn"].crop(area)
        r, g, b = ImageChops.difference(old, walnut).split()
        keep = ImageChops.lighter(r, ImageChops.lighter(g, b)).point(lambda v: 255 if v else 0)
        assert face["dark"].crop(area) == Image.composite(old, dark, keep), x

    former = red.copy()
    former.paste(TEAL, (832, 40, 856, 120))
    assert face["seated"] == teal and face["moved"] == trim
    assert face["former"] == former and face["saved"] == former.crop((0, 0, 840, 168))

    marked = teal.copy()
    for x0, x1 in ((98, 99), (101, 102), (106, 108)):
        marked.paste(CREAM, (4*x0, 84, 4*x1, 88))
    assert marked == face["marked"]
    left, right = (png(root / "joined" / name) for name in ("left-face.png", "right-face.png"))
    assert left == marked.crop((0, 0, 400, 168)) and right == marked.crop((412, 0, 1008, 168))
    for state in ("sawn", "turned"):
        assert png(root / state / "left-face.png") == left, state
        assert png(root / state / "right-face.png") == right, state
    joined = Image.new("RGB", (left.width + right.width, 168))
    joined.paste(left)
    joined.paste(right, (left.width, 0))
    # Read the repeat number from the mesh and the column within it from the grain.
    seam = [grain["joined"]["left"][1], grain["joined"]["right"][0]]
    columns = []
    for source_mm, x in zip(seam, (left.width - 1, left.width)):
        sample = joined.crop((x, 140, x + 1, 168))
        tile_index, = [i for i in range(168) if strip.crop((i, 0, i + 1, 28)) == sample]
        columns.append(int(source_mm // 42) * 168 + tile_index)
    assert columns == [399, 412]

    def marks(image, last):
        return [count(image.crop((4*a, 84, 4*b, 88)), CREAM) for a, b in
                ((98, 99), (101, 102), (last, last+2))]

    seats = {k: count(face[k], TEAL) for k in ("former", "moved", "saved")}
    kept, restored = marks(joined, 103), marks(face["restored"], 106)
    assert seats == {"former": 1920, "moved": 0, "saved": 640}
    assert kept == [16, 0, 32] and restored == [16, 16, 32]
    return dict(models=len(grain), trim_columns=trim.width, lost_scratch_pixels=lost,
                seat_pixels=seats, joined_columns=joined.width, adjacent_columns=columns, source_mm=seam,
                phase_mm=[x % 42 for x in seam], joined_marks=kept, restored_marks=restored)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O so the checks execute.")
    print(json.dumps(check(Path(sys.argv[1])), indent=2))
