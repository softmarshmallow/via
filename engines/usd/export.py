"""The OpenUSD export of a build directory (spec/build.md 15.4).

    python3 engines/usd/export.py BUILD --out FILE [--pack DIR]

Writes the whole build as one OpenUSD stage. FILE ends in .usdc or .usd (binary), .usda (text) or
.usdz (one package holding the textures too). Python's standard library only. It reads the build
directory and the pack files its manifest names, through the glTF export's reading functions. Exit 0
written, 1 a build it cannot read (the reason on standard error), 2 a bad argument.
"""

import argparse
import hashlib
import io
import json
import os
import re
import runpy
import shutil
import struct
import sys
import zipfile
from array import array
from collections import Counter, namedtuple
from math import fsum, sqrt  # not sum: its rounding changed in Python 3.12
from operator import sub
from types import SimpleNamespace

# Loaded by path: Python's isolated mode keeps neighbouring folders off the import path.
gltf = SimpleNamespace(**runpy.run_path(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "gltf", "export.py")))
Refused, DEFAULT_COLOUR, LITTLE = gltf.Refused, gltf.DEFAULT_COLOUR, gltf.LITTLE

LINE_WIDTH = 0.1  # metres: a feature's line, seen when a program shows guides
CORD_WIDTH = 0.02  # metres: linear-spans.md leaves a cord's radius to its reader
GLTF_TO_WORLD = [1, 0, 0, 0, 0, 0, -1, 0, 0, 1, 0, 0]  # (x, z, -y) back to (x, y, z), build.md 10


# ------------------------------------------------------------------------------ names and values


def prim_name(name):
    """A name as a USD prim name, which holds letters, digits and `_` only. Any other character, and
    a first digit, becomes `_x`, its hexadecimal code and `_`: `bays#r3` is `bays_x23_r3`. So does a
    `_` that would read as the start of such a group, so no two names share a prim name."""
    return re.sub(r"^[0-9]|[^A-Za-z0-9_]|_(?=x[0-9a-f]+[^A-Za-z0-9])", lambda m: f"_x{ord(m[0]):x}_", name)


def via_name(name):
    """The name prim_name was given."""
    return re.sub(r"_x([0-9a-f]+)_", lambda m: chr(int(m[1], 16)), name)


def titled(name):
    """The prim name of a Via name, and the display name that keeps the original in view."""
    prim = prim_name(name)
    return prim, None if prim == name else name


def part(name, used):
    """The same for a name inside a model file, which may repeat: a plain spelling not yet in `used`."""
    base = prim = re.sub(r"[^A-Za-z0-9_]+|^(?=[0-9])", "_", name)
    n = 1
    while prim in used:
        n += 1
        prim = f"{base}_{n}"
    used.add(prim)
    return prim, None if prim == name else name


# A value type: its code in the binary form, how one number is stored, and numbers in one value.
TYPES = {
    "bool": (1, "?", 1), "int": (3, "i", 1), "float": (8, "f", 1), "double": (9, "d", 1),
    "string": (10, None, 1), "token": (11, None, 1), "asset": (12, None, 1), "matrix4d": (15, "d", 16),
    "float2": (20, "f", 2), "texCoord2f": (20, "f", 2), "double3": (23, "d", 3), "float3": (24, "f", 3),
    "point3f": (24, "f", 3), "normal3f": (24, "f", 3), "color3f": (24, "f", 3), "float4": (28, "f", 4),
}


def raw(values):
    """An array's bytes, least significant first."""
    if not LITTLE:
        values = values[:]
        values.byteswap()
    return values.tobytes()


# ------------------------------------------------------------------------------ the text form

# Text and Crate write the same layer. Prims open and close depth first, each prim's properties
# before its children. A path is a string: `/world/looks/ground.outputs:surface`.


class Text:
    """The text form (.usda), for reading and comparing small worlds."""

    def __init__(self, file, world):
        self.file, self.depth, self.path = file, 0, ""
        for line in ("#usda 1.0", "(", '    defaultPrim = "%s"' % world, '    doc = "via engines/usd"',
                     "    metersPerUnit = 1", '    upAxis = "Z"', ")"):
            self.line(line)

    def line(self, text):
        self.file.write(("    " * self.depth + text + "\n").encode("utf-8"))

    def open(self, name, schema="", specifier="def", **meta):
        self.path += "/" + name
        rows = []
        for key, value in sorted(meta.items()):
            if key == "references":
                rows.append(f"    prepend references = <{value}>")
            elif key == "apiSchemas":
                rows.append(f"    prepend apiSchemas = [{self.text('token', value)}]")
            elif value is not None:
                rows.append(f"    {key} = " + ("true" if value is True else self.text("string", value)))
        head = f'{specifier} {schema} "{name}"' if schema else f'{specifier} "{name}"'
        self.file.write(b"\n")
        for line in [head + " (", *rows, ")", "{"] if rows else [head, "{"]:
            self.line(line)
        self.depth += 1

    def attr(self, kind, name, value=None, custom=False, uniform=False, interpolation=None, connect=None):
        head = ("custom " if custom else "") + ("uniform " if uniform else "") + f"{kind} {name}"
        if connect is not None:
            head += f".connect = <{connect}>"
        elif value is not None:
            head += " = " + self.text(kind, value)
        if interpolation:
            self.line(head + " (")
            self.line(f'    interpolation = "{interpolation}"')
            head = ")"
        self.line(head)

    def rel(self, name, target):
        self.line(f"rel {name} = <{target}>")

    def close(self):
        self.path = self.path.rpartition("/")[0]
        self.depth -= 1
        self.line("}")

    def finish(self):
        pass

    def text(self, kind, value):
        if kind.endswith("[]"):
            kind = kind[:-2]
            size = TYPES[kind][2]
            rows = value if size == 1 else zip(*[iter(value)] * size)
            return "[" + ", ".join(self.text(kind, v) for v in rows) + "]"
        _, code, size = TYPES[kind]
        if code is None:
            if kind == "asset":
                return f"@{value}@"
            return '"' + re.sub(r'[\\"]|[\x00-\x1f]', lambda m: "\\" + m[0] if m[0] in '\\"' else
                                f"\\x{ord(m[0]):02x}", value) + '"'
        if kind == "matrix4d":
            return "( " + ", ".join(self.text("double4", value[k : k + 4]) for k in (0, 4, 8, 12)) + " )"
        if size > 1:
            return "(" + ", ".join(self.number(code, v) for v in value) + ")"
        return self.number(code, value)

    @staticmethod
    def number(code, value):
        """The shortest decimal that reads back as the same number."""
        if code in "i?":
            return str(int(value))
        if code == "d":
            text = repr(float(value))
        else:
            value = struct.unpack("f", struct.pack("f", value))[0]
            for digits in (6, 7, 8, 9):
                text = f"{value:.{digits}g}"
                if struct.unpack("f", struct.pack("f", float(text)))[0] == value:
                    break
        return text[:-2] if text.endswith(".0") else text


TYPES["double4"] = (27, "d", 4)  # a matrix row, in the text form only


# ------------------------------------------------------------------------------ the binary form


def lz4(data):
    """One LZ4 block of literals after the format's chunk count (0: a single block). The binary form
    asks for the wrapping; it does not ask that the bytes shrink."""
    if len(data) < 15:
        return bytes([0, len(data) << 4]) + data
    more, last = divmod(len(data) - 15, 255)
    return b"\0\xf0" + b"\xff" * more + bytes([last]) + data


def packed_ints(values):
    """USD's integer coding: each value as its difference from the one before, the commonest difference
    in no bytes and the others in 1, 2 or 4, after two bits for each saying which."""
    if not len(values):
        return lz4(b"")
    steps = array("i", map(sub, values, array("i", [0]) + values[:-1]))
    common = max(Counter(steps).items(), key=lambda item: (item[1], item[0]))[0]
    code, data = {common: 0}, {common: b""}
    for step in set(steps) - {common}:
        code[step] = 1 if -128 <= step < 128 else 2 if -32768 <= step < 32768 else 3
        data[step] = struct.pack("<" + " bhi"[code[step]], step)
    codes = bytes(map(code.__getitem__, steps))
    bits = sum(int.from_bytes(codes[k::4], "little") << 2 * k for k in range(4))
    out = bytearray(struct.pack("<i", common) + bits.to_bytes((len(codes) + 3) // 4, "little"))
    for k in range(0, len(steps), 1 << 16):  # by blocks: join holds some 90 bytes for every piece it is given
        out += b"".join(map(data.__getitem__, steps[k : k + (1 << 16)]))
    return lz4(bytes(out))


class Crate:
    """The binary form (.usdc): crate version 0.8.0 of the USD Core Specification 1.0.1, 16.3. Values
    go to the file as they come, equal ones once; the tables that follow them stay in memory."""

    ARRAY, INLINED, PACKED = 1 << 63, 1 << 62, 1 << 61
    ATTRIBUTE, PRIM, ROOT, RELATIONSHIP = 1, 6, 7, 8  # kinds of spec
    SPECIFIERS = {"def": 0, "over": 1, "class": 2}

    def __init__(self, file, world):
        self.file, self.at = file, 88
        file.write(bytes(88))  # the header, known at the end
        self.tokens = {";-)": 0}  # a property's name is a token index below zero, so 0 names nothing
        self.strings, self.fields, self.sets, self.values, self.paths = {}, {}, {}, {}, {}
        self.flat = array("i")  # the field sets, each ended by -1
        self.order, self.names, self.jumps = array("i"), array("i"), array("i")  # the path tree
        self.set_of, self.kind_of = array("i"), array("i")  # by path index
        self.stack, self.path = [], ""
        self._enter("", self.token(""), [
            self.field("defaultPrim", self.inline(11, self.token(world))),
            self.field("documentation", self.inline(10, self.string("via engines/usd"))),
            self.field("metersPerUnit", self.value("double", 1.0)),
            self.field("upAxis", self.inline(11, self.token("Z")))])

    # Tables. Each gives a thing its index, the same one when it comes again.

    def token(self, text):
        return self.tokens.setdefault(text, len(self.tokens))

    def string(self, text):
        return self.strings.setdefault(self.token(text), len(self.strings))

    def field(self, name, value):
        return self.fields.setdefault((self.token(name), value), len(self.fields))

    def target(self, path):
        """The index of a path something points at, whether or not it is written yet."""
        if path not in self.paths:
            self.paths[path] = self._new_path()
        return self.paths[path]

    def _new_path(self):
        self.set_of.append(-1)
        self.kind_of.append(-1)
        return len(self.set_of) - 1

    # Values: 64 bits holding the type and either the value or its place in the file.

    def inline(self, code, bits):
        return self.INLINED | code << 48 | bits

    def store(self, code, data, flags=0):
        key = code, flags, data if len(data) < 64 else hashlib.blake2b(data, digest_size=16).digest()
        if key not in self.values:
            pad = -self.at % 8  # aligned, a reader can use a large array where it lies
            self.values[key] = flags | code << 48 | self.at + pad
            self.write(bytes(pad) + data)
        return self.values[key]

    def value(self, kind, value):
        code, number, size = TYPES[kind[:-2] if kind.endswith("[]") else kind]
        if kind.endswith("[]"):
            if number is None:
                value = array("I", map(self.string if kind == "string[]" else self.token, value))
            count = struct.pack("<Q", len(value) // size)
            if not len(value):
                return self.ARRAY | code << 48
            if kind == "int[]" and len(value) >= 16:  # the format keeps shorter ones plain
                data = packed_ints(value)
                return self.store(code, count + struct.pack("<Q", len(data)) + data, self.ARRAY | self.PACKED)
            return self.store(code, count + raw(value), self.ARRAY)
        if number is None:
            return self.inline(code, self.string(value) if kind == "string" else self.token(value))
        if size == 1 and number != "d":
            return self.inline(code, int.from_bytes(struct.pack("<" + number, value), "little"))
        return self.store(code, struct.pack(f"<{size}{number}", *(value if size > 1 else [value])))

    def tokens_value(self, indexes):
        return self.store(41, struct.pack("<Q", len(indexes)) + raw(array("I", indexes)))

    # Prims and properties.

    def _enter(self, path, token, fields):
        self.stack.append(SimpleNamespace(place=self._place(path, token), last=None, fields=fields,
                                          properties=[], children=[]))
        self.path = path

    def _place(self, path, token):
        """Add a name to the tree under the open prim. A jump is how far the next sibling lies when the
        name has children too, 0 with a sibling only, -1 with children only, -2 with neither."""
        place = len(self.jumps)
        if self.stack:
            parent = self.stack[-1]
            if parent.last is None:
                self.jumps[parent.place] = -1
            else:
                self.jumps[parent.last] = place - parent.last if self.jumps[parent.last] == -1 else 0
            parent.last = place
        self.order.append(self.target(path) if path is not None else self._new_path())
        self.names.append(token)
        self.jumps.append(-2)
        return place

    def _spec(self, place, fields, kind):
        fields = tuple(fields)
        if fields not in self.sets:
            self.sets[fields] = len(self.flat)
            self.flat.extend(fields)
            self.flat.append(-1)
        index = self.order[place]
        self.set_of[index], self.kind_of[index] = self.sets[fields], kind

    def open(self, name, schema="", specifier="def", **meta):
        fields = [self.field("specifier", self.inline(42, self.SPECIFIERS[specifier]))]
        if schema:
            fields.append(self.field("typeName", self.inline(11, self.token(schema))))
        for key, value in sorted(meta.items()):
            if key == "references":  # one, prepended: no file, a path, no time offset, no custom data
                item = struct.pack("<IIddQ", self.string(""), self.target(value), 0, 1, 0)
                value = self.store(35, b"\x20" + struct.pack("<Q", 1) + item)
            elif key == "apiSchemas":
                value = self.store(32, b"\x20" + struct.pack("<QI", 1, self.token(value)))
            elif value is not None:
                value = self.value("bool" if value is True else "string" if key == "displayName" else "token", value)
            if value is not None:
                fields.append(self.field(key, value))
        token = self.token(name)
        self.stack[-1].children.append(token)
        self._enter(f"{self.path}/{name}", token, fields)

    def _property(self, name, fields, kind):
        token = self.token(name)
        self.stack[-1].properties.append(token)
        # Only an output is ever pointed at, so no other property's path is kept.
        path = f"{self.path}.{name}" if name.startswith("outputs:") else None
        self._spec(self._place(path, -token), fields, kind)

    def attr(self, kind, name, value=None, custom=False, uniform=False, interpolation=None, connect=None):
        fields = [self.field("typeName", self.inline(11, self.token(kind)))]
        if custom:
            fields.append(self.field("custom", self.inline(1, 1)))
        if uniform:
            fields.append(self.field("variability", self.inline(44, 1)))
        if interpolation:
            fields.append(self.field("interpolation", self.inline(11, self.token(interpolation))))
        if value is not None:
            fields.append(self.field("default", self.value(kind, value)))
        if connect is not None:
            fields.append(self.field("connectionPaths", self._explicit(connect)))
        self._property(name, fields, self.ATTRIBUTE)

    def rel(self, name, target):
        self._property(name, [self.field("variability", self.inline(44, 1)),
                              self.field("targetPaths", self._explicit(target))], self.RELATIONSHIP)

    def _explicit(self, path):
        return self.store(34, b"\x03" + struct.pack("<QI", 1, self.target(path)))

    def close(self):
        prim = self.stack.pop()
        if prim.properties:
            prim.fields.append(self.field("properties", self.tokens_value(prim.properties)))
        if prim.children:
            prim.fields.append(self.field("primChildren", self.tokens_value(prim.children)))
        self._spec(prim.place, prim.fields, self.PRIM if self.stack else self.ROOT)
        self.path = self.path.rpartition("/")[0]

    # The file's tail: six tables, then where each is.

    def write(self, data):
        self.file.write(data)
        self.at += len(data)

    def finish(self):
        self.close()
        if -1 in self.set_of:
            raise ValueError("a path is pointed at and never written")

        def count(values):
            return struct.pack("<Q", len(values))

        def sized(data):
            return count(data) + data

        def ints(values):
            return sized(packed_ints(values))

        names = "\0".join(self.tokens).encode("utf-8") + b"\0"
        sections = [
            ("TOKENS", count(self.tokens) + count(names) + sized(lz4(names))),
            ("STRINGS", count(self.strings) + raw(array("I", self.strings))),
            ("FIELDS", count(self.fields) + ints(array("i", (name for name, _ in self.fields)))
             + sized(lz4(raw(array("Q", (value for _, value in self.fields)))))),
            ("FIELDSETS", count(self.flat) + ints(self.flat)),
            ("PATHS", count(self.order) * 2 + ints(self.order) + ints(self.names) + ints(self.jumps)),
            ("SPECS", count(self.set_of) + ints(array("i", range(len(self.set_of)))) + ints(self.set_of)
             + ints(self.kind_of)),
        ]
        places = []
        for name, data in sections:
            places.append(struct.pack("<16sqq", name.encode(), self.at, len(data)))
            self.write(data)
        contents = self.at
        self.write(count(places) + b"".join(places))
        self.file.seek(0)
        self.file.write(struct.pack("<8s8Bq", b"PXR-USDC", 0, 8, 0, 0, 0, 0, 0, 0, contents))


# ------------------------------------------------------------------------------ prims


def place(stage, at=None, turn=None, scale=None, matrix=None):
    """A prim's transform: a 3 by 4 matrix row by row, or the parts a tool can edit one by one."""
    ops = []
    if matrix is not None:  # USD multiplies a row by its matrix, so a column here is a row there
        ops.append(("matrix4d", "xformOp:transform",
                    [float(v) for c in range(4) for v in (matrix[c], matrix[4 + c], matrix[8 + c], c == 3)]))
    if at is not None:
        ops.append(("double3", "xformOp:translate", at))
    if turn is not None:
        ops.append(("float3", "xformOp:rotateXYZ", (0.0, 0.0, turn)))
    if scale is not None:
        ops.append(("float3", "xformOp:scale", (scale, scale, scale)))
    for op in ops:
        stage.attr(*op)
    stage.attr("token[]", "xformOpOrder", [name for _, name, _ in ops], uniform=True)


def facts(stage, values):
    """What Via knows about a prim, as attributes named `via:`: text, or JSON for anything deeper."""
    for key, value in values.items():
        if value is None:
            continue
        if isinstance(value, bool):
            stage.attr("bool", f"via:{key}", value, custom=True)
        elif isinstance(value, int):
            stage.attr("int", f"via:{key}", value, custom=True)
        elif isinstance(value, float):
            stage.attr("float", f"via:{key}", value, custom=True)
        elif isinstance(value, str):
            stage.attr("string", f"via:{key}", value, custom=True)
        else:
            stage.attr("string", f"via:{key}", json.dumps(value, sort_keys=True, separators=(",", ":"),
                                                          ensure_ascii=False), custom=True)


def box(points, margin=0.0):
    """The least box around a flat array of points, as USD's extent."""
    return array("f", [min(points[k::3]) - margin for k in range(3)] + [max(points[k::3]) + margin for k in range(3)])


def mesh(stage, name, points, corners, look, normals=None, colours=None, shades=None, uvs=(), double_sided=False,
         at=None, label=None):
    """A triangle mesh. Without normals USD draws each face flat, as glTF does. `colours` holds one for
    each vertex, or with `shades`, each vertex's place among them."""
    if normals is not None and level(points, normals):
        normals = None
    stage.open(name, "Mesh", apiSchemas="MaterialBindingAPI", displayName=label)
    stage.rel("material:binding", look)
    if double_sided:
        stage.attr("bool", "doubleSided", True, uniform=True)
    stage.attr("float3[]", "extent", box(points))
    stage.attr("int[]", "faceVertexCounts", array("i", [3]) * (len(corners) // 3))
    stage.attr("int[]", "faceVertexIndices", corners)
    if normals is not None:
        stage.attr("normal3f[]", "normals", normals, interpolation="vertex")
    stage.attr("point3f[]", "points", points)
    if colours is not None:
        stage.attr("color3f[]", "primvars:displayColor", colours, interpolation="vertex")
    if shades is not None:
        stage.attr("int[]", "primvars:displayColor:indices", shades)
    for key, values in uvs:
        stage.attr("texCoord2f[]", f"primvars:{key}", values, interpolation="vertex")
    stage.attr("token", "subdivisionScheme", "none", uniform=True)
    if at is not None:
        place(stage, at)
    stage.close()


def level(points, normals):
    """Whether a mesh lies in one level plane, its normals straight off it: still water, a floor. Each face
    then has the normal its corners do, and the array that says so can be a large part of a file."""
    n = len(points) // 3
    axis = next((k for k in range(3) if abs(normals[k]) == 1), None)
    return axis is not None and normals == normals[:3] * n and points[axis::3] == points[axis : axis + 1] * n


def lines(stage, runs, width, closed=False, colour=None):
    """In the open BasisCurves prim: straight lines through the points of each run."""
    points = array("f", (v for run in runs for p in run for v in p))
    stage.attr("int[]", "curveVertexCounts", array("i", map(len, runs)))
    stage.attr("float3[]", "extent", box(points, width / 2))
    stage.attr("point3f[]", "points", points)
    if colour is not None:
        stage.attr("color3f[]", "primvars:displayColor", array("f", colour), interpolation="constant")
    stage.attr("token", "type", "linear", uniform=True)
    stage.attr("float[]", "widths", array("f", [width]), interpolation="constant")
    if closed:
        stage.attr("token", "wrap", "periodic", uniform=True)


Link = namedtuple("Link", "node output")  # an input read from another shader of the same material


def look(stage, name, inputs, nodes=(), label=None):
    """A material: a UsdPreviewSurface with `inputs`, and the shaders those read."""
    stage.open(name, "Material", displayName=label)
    path = stage.path
    stage.attr("token", "outputs:surface", connect=f"{path}/surface.outputs:surface")
    for node, shader, given, output in [("surface", "UsdPreviewSurface", inputs, ("token", "surface")), *nodes]:
        stage.open(node, "Shader")
        stage.attr("token", "info:id", shader, uniform=True)
        for kind, key, value in given:
            if isinstance(value, Link):
                stage.attr(kind, f"inputs:{key}", connect=f"{path}/{value.node}.outputs:{value.output}")
            else:
                stage.attr(kind, f"inputs:{key}", value)
        for k in range(0, len(output), 2):
            stage.attr(output[k], f"outputs:{output[k + 1]}")
        stage.close()
    stage.close()
    return path


def plain(colour, roughness=1.0, metallic=0.0):
    return [("color3f", "diffuseColor", colour), ("float", "metallic", metallic), ("float", "roughness", roughness)]


VERTEX_COLOUR = ("vertex_colour", "UsdPrimvarReader_float3", [("string", "varname", "displayColor")],
                 ("float3", "result"))


# ------------------------------------------------------------------------------ model files


class Images:
    """The pictures of every model, each kept once, under its name and a digest of its bytes."""

    def __init__(self):
        self.files, self.names = {}, {}

    def add(self, name, data):
        """The picture's path beside the stage, or None when USD programs do not all read its format."""
        kind = ".png" if data[:8] == b"\x89PNG\r\n\x1a\n" else ".jpg" if data[:3] == b"\xff\xd8\xff" else None
        if kind is None:
            return None
        digest = hashlib.blake2b(data, digest_size=6).hexdigest()
        if digest not in self.names:
            self.names[digest] = f"textures/{re.sub('[^A-Za-z0-9]+', '_', name)}_{digest}{kind}"
            self.files[self.names[digest]] = data
        return "./" + self.names[digest]


class Model:
    """A glTF file as prims: its materials, then its default scene's nodes and meshes."""

    NUMBERS = {5120: ("b", 127), 5121: ("B", 255), 5122: ("h", 32767), 5123: ("H", 65535), 5125: ("I", 1),
               5126: ("f", 1)}
    SIZES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    WRAPS = {10497: "repeat", 33071: "clamp", 33648: "mirror"}
    READ = {"KHR_materials_emissive_strength", "KHR_mesh_quantization"}

    def __init__(self, path, title, images, lost):
        self.doc, self.buffers = gltf.read_gltf(path)
        self.folder, self.title, self.images = os.path.dirname(path), title, images
        self.lost = lambda what: lost.add(f"{title}: {what}")
        for what in ("animations", "cameras", "skins"):
            if self.doc.get(what):
                self.lost(what)
        for name in self.doc.get("extensionsUsed", []):  # glTF has a file list every one it uses
            if name not in self.READ:
                self.lost(f"extension {name}")

    # Reading.

    def view(self, view, offset, code, count, size):
        v = self.doc["bufferViews"][view]
        start, width = v.get("byteOffset", 0) + offset, array(code).itemsize
        step = v.get("byteStride", width * size) // width
        got = array(code)
        got.frombytes(self.buffers[v["buffer"]][start : start + ((count - 1) * step + size) * width])
        if len(got) != (count - 1) * step + size:
            raise Refused(f"{self.title}: an accessor runs past its buffer")
        if not LITTLE:
            got.byteswap()
        if step == size:
            return got
        out = array(code, bytes(count * size * width))
        for k in range(size):
            out[k::size] = got[k::step]
        return out

    def numbers(self, index):
        """An accessor's values, sparse ones applied: singles, or integers when it holds indexes."""
        a = self.doc["accessors"][index]
        (code, most), count, size = self.NUMBERS[a["componentType"]], a["count"], self.SIZES[a["type"]]
        if "bufferView" in a:
            out = self.view(a["bufferView"], a.get("byteOffset", 0), code, count, size)
        else:
            out = array(code, bytes(count * size * array(code).itemsize))
        if "sparse" in a:
            n, at, new = (a["sparse"][k] for k in ("count", "indices", "values"))
            rows = self.view(at["bufferView"], at.get("byteOffset", 0), self.NUMBERS[at["componentType"]][0], n, 1)
            values = self.view(new["bufferView"], new.get("byteOffset", 0), code, n, size)
            for k, row in enumerate(rows):
                out[row * size : (row + 1) * size] = values[k * size : (k + 1) * size]
        if code == "f":
            return out
        if a.get("normalized"):
            return array("f", (max(v / most, -1.0) for v in out))
        return array("i" if size == 1 else "f", out)

    def corners(self, primitive, count):
        """A primitive's triangles as vertex indexes, or None for points and lines."""
        mode = primitive.get("mode", 4)
        if mode < 4:
            return None
        c = self.numbers(primitive["indices"]) if "indices" in primitive else array("i", range(count))
        if mode == 5:
            return array("i", (v for k in range(len(c) - 2) for v in (c[k], c[k + 1 + k % 2], c[k + 2 - k % 2])))
        if mode == 6:
            return array("i", (v for k in range(1, len(c) - 1) for v in (c[0], c[k], c[k + 1])))
        return c

    def roots(self):
        scenes, nodes = self.doc.get("scenes"), self.doc.get("nodes", [])
        if scenes:
            return scenes[self.doc.get("scene", 0)].get("nodes", [])
        below = {c for n in nodes for c in n.get("children", [])}
        return [k for k in range(len(nodes)) if k not in below]

    # Writing.

    def write(self, stage, matrix, tint=1.0):
        """In the open prim: the materials in use under `looks`, and the nodes under `model`, whose
        matrix takes the file's axes to the stage's."""
        used, todo = {}, list(self.roots())
        while todo:
            node = self.doc["nodes"][todo.pop()]
            todo += node.get("children", [])
            for p in self.doc["meshes"][node["mesh"]]["primitives"] if "mesh" in node else ():
                used[self.look_of(p)] = None
        names = set()
        stage.open("looks", "Scope")
        for key in sorted(used, key=repr):
            used[key] = self.material(stage, names, *key, tint)
        stage.close()
        stage.open("model", "Xform")
        place(stage, matrix=matrix)
        names = set()
        for r in self.roots():
            self.node(stage, r, names, used, tint)
        stage.close()

    def look_of(self, primitive):
        """Which material a primitive needs: its index, and what its vertices' colours do to it. None:
        they have none. `each`: every vertex shows its own. Under a picture, which USD's surface cannot
        multiply by a vertex's colour, their average: 3 numbers the whole picture is multiplied by."""
        index, colours = primitive.get("material"), self.vertex_colours(primitive)
        if colours is None or not self.base_picture(index):
            return index, None if colours is None else "each"
        self.lost("vertex colours over a texture, drawn as their average")
        return index, tuple(fsum(colours[k::3]) / (len(colours) // 3) for k in range(3))

    def vertex_colours(self, primitive):
        """A primitive's own colours, 3 numbers a vertex, or None when it has none or all are white."""
        index = primitive["attributes"].get("COLOR_0")
        if index is None:
            return None
        values = self.numbers(index)
        if self.doc["accessors"][index]["type"] == "VEC4":
            if min(values[3::4]) < 1:
                self.lost("vertex colours' opacity")
            rgb = array("f", bytes(len(values) // 4 * 12))
            for k in range(3):
                rgb[k::3] = values[k::4]
            values = rgb
        return None if min(values) == 1 == max(values) else values

    def factor(self, index, tint):
        if index is None:
            return [*DEFAULT_COLOUR, 1.0]
        c = self.doc["materials"][index].get("pbrMetallicRoughness", {}).get("baseColorFactor", [1, 1, 1, 1])
        return [*(min(1.0, v * tint) for v in c[:3]), c[3]]

    def base_picture(self, index):
        """The picture that colours a material, or None."""
        pbr = self.doc["materials"][index].get("pbrMetallicRoughness", {}) if index is not None else {}
        return self.picture(pbr["baseColorTexture"])[0] if "baseColorTexture" in pbr else None

    def material(self, stage, names, index, vertices, tint):
        m = self.doc["materials"][index] if index is not None else {"name": "default"}
        pbr = m.get("pbrMetallicRoughness", {})
        name, label = part(m.get("name") or f"material_{index}", names)
        red, green, blue, alpha = self.factor(index, tint)
        if vertices and vertices != "each":
            red, green, blue = (a * b for a, b in zip((red, green, blue), vertices))
        nodes = {}

        def texture(node, info, space, scale=None, bias=None, outputs=("float3", "rgb")):
            """A shader reading one of the material's textures, or None when its picture is not carried."""
            path, wraps = self.picture(info)
            if path is None:
                return None
            reader = "st" if not info.get("texCoord") else f"st{info['texCoord']}"
            nodes[reader] = (reader, "UsdPrimvarReader_float2", [("string", "varname", reader)], ("float2", "result"))
            given = [("asset", "file", path), ("token", "sourceColorSpace", space), ("token", "wrapS", wraps[0]),
                     ("token", "wrapT", wraps[1]), ("float2", "st", Link(reader, "result"))]
            if scale and scale != (1.0,) * 4:
                given.append(("float4", "scale", scale))
            if bias:
                given.append(("float4", "bias", bias))
            nodes[node] = (node, "UsdUVTexture", given, outputs)
            return node

        surface = plain((red, green, blue), pbr.get("roughnessFactor", 1.0), pbr.get("metallicFactor", 1.0)
                        ) if index is not None else plain((red, green, blue))
        base = "baseColorTexture" in pbr and texture("base_colour", pbr["baseColorTexture"], "sRGB",
                                                     (red, green, blue, 1.0))
        if base:
            surface[0] = ("color3f", "diffuseColor", Link(base, "rgb"))
        elif vertices:
            nodes["vertex_colour"] = VERTEX_COLOUR
            surface[0] = ("color3f", "diffuseColor", Link("vertex_colour", "result"))
        mode = m.get("alphaMode", "OPAQUE")
        if mode != "OPAQUE":
            # Read apart from the colour: Blender 5.3 takes a multiplied picture's colour for its opacity.
            node = base and texture("opacity", pbr["baseColorTexture"], "sRGB", (1.0, 1.0, 1.0, alpha),
                                    outputs=("float", "a"))
            surface.append(("float", "opacity", Link(node, "a") if node else alpha))
            if mode == "MASK":
                surface.append(("float", "opacityThreshold", m.get("alphaCutoff", 0.5)))
        if "metallicRoughnessTexture" in pbr:
            node = texture("metal_rough", pbr["metallicRoughnessTexture"], "raw",
                           (1.0, pbr.get("roughnessFactor", 1.0), pbr.get("metallicFactor", 1.0), 1.0),
                           outputs=("float", "g", "float", "b"))
            if node:
                surface[1:3] = [("float", "metallic", Link(node, "b")), ("float", "roughness", Link(node, "g"))]
        if "normalTexture" in m:
            s = float(m["normalTexture"].get("scale", 1.0))
            node = texture("normal", m["normalTexture"], "raw", (2 * s, 2 * s, 2.0, 1.0), (-s, -s, -1.0, 0.0))
            if node:
                surface.append(("normal3f", "normal", Link(node, "rgb")))
        if "occlusionTexture" in m:
            s = float(m["occlusionTexture"].get("strength", 1.0))
            node = texture("occlusion", m["occlusionTexture"], "raw", (s, s, s, 1.0),
                           (1 - s, 1 - s, 1 - s, 0.0) if s != 1 else None, outputs=("float", "r"))
            if node:
                surface.append(("float", "occlusion", Link(node, "r")))
        strength = m.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1.0)
        glow = tuple(strength * v for v in m.get("emissiveFactor", (0, 0, 0)))
        if any(glow):
            node = "emissiveTexture" in m and texture("emission", m["emissiveTexture"], "sRGB", (*glow, 1.0))
            surface.append(("color3f", "emissiveColor", Link(node, "rgb") if node else glow))
        return look(stage, name, surface, nodes.values(), label)

    def picture(self, info):
        """A texture's picture beside the stage and how it repeats, or (None, None)."""
        t = self.doc["textures"][info["index"]]
        sampler = self.doc["samplers"][t["sampler"]] if "sampler" in t else {}
        wraps = [self.WRAPS[sampler.get(k, 10497)] for k in ("wrapS", "wrapT")]
        if "source" in t:
            image = self.doc["images"][t["source"]]
            if "bufferView" in image:
                v = self.doc["bufferViews"][image["bufferView"]]
                start = v.get("byteOffset", 0)
                data = self.buffers[v["buffer"]][start : start + v["byteLength"]]
            else:
                data = gltf._uri(os.path.join(self.folder, "model"), image["uri"])
            path = self.images.add(image.get("name") or self.title.split()[-1], bytes(data))
            if path:
                return path, wraps
        self.lost("a texture that is not PNG or JPEG")
        return None, None

    def node(self, stage, index, names, looks, tint):
        n = self.doc["nodes"][index]
        name, label = part(n.get("name") or f"node_{index}", names)
        stage.open(name, "Xform", displayName=label)
        if "matrix" in n:
            m = n["matrix"]  # column by column
            place(stage, matrix=[m[4 * c + r] for r in range(3) for c in range(4)])
        elif any(k in n for k in ("translation", "rotation", "scale")):
            place(stage, matrix=trs(n.get("translation", (0, 0, 0)), n.get("rotation", (0, 0, 0, 1)),
                                    n.get("scale", (1, 1, 1))))
        names = set()
        if "mesh" in n:
            source = self.doc["meshes"][n["mesh"]]
            for k, p in enumerate(source["primitives"]):
                self.primitive(stage, source.get("name") or f"mesh_{n['mesh']}", p, names, looks, tint)
        for c in n.get("children", []):
            self.node(stage, c, names, looks, tint)
        stage.close()

    def primitive(self, stage, title, p, names, looks, tint):
        attributes = p["attributes"]
        points = self.numbers(attributes["POSITION"])
        corners = self.corners(p, len(points) // 3)
        if corners is None:
            return self.lost("points and lines")
        if p.get("targets"):
            self.lost("shape keys")
        for name in attributes:
            if name not in ("POSITION", "NORMAL", "COLOR_0") and not name.startswith("TEXCOORD_"):
                self.lost(f"vertex data {name}")
        key, colours = self.look_of(p), self.vertex_colours(p)
        if key[1] == "each":
            for k, f in enumerate(self.factor(p.get("material"), tint)[:3]):
                colours[k::3] = array("f", (min(1.0, v * f) for v in colours[k::3]))
        uvs = []
        for name in sorted(k for k in attributes if k.startswith("TEXCOORD_")):
            uv = self.numbers(attributes[name])
            uv[1::2] = array("f", (1 - v for v in uv[1::2]))  # glTF counts down from the top, USD up
            uvs.append(("st" if name == "TEXCOORD_0" else "st" + name[9:], uv))
        normals = self.numbers(attributes["NORMAL"]) if "NORMAL" in attributes else None
        name, label = part(title, names)
        mesh(stage, name, points, corners, looks[key], normals=normals, colours=colours, uvs=uvs, label=label,
             double_sided="material" not in p or self.doc["materials"][p["material"]].get("doubleSided", False))


def trs(t, q, s):
    """A glTF node's translation, rotation and scale as a 3 by 4 matrix, row by row."""
    x, y, z, w = q
    turn = ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
            (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
            (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))
    return [v for r in range(3) for v in (turn[r][0] * s[0], turn[r][1] * s[1], turn[r][2] * s[2], t[r])]


# ------------------------------------------------------------------------------ the ground


class Ground:
    """The surface field as one mesh per chunk, split and cut as build.md 15.1 draws it."""

    def __init__(self, build, manifest, field, weights):
        frame, entry = manifest["frame"], manifest["fields"][field]
        self.x0, self.y0 = frame["extent"][:2]
        (self.nx, self.ny), self.step = frame["posts"], frame["resolution"]
        self.build, self.weights = build, weights
        self.colours = {k: v.get("colour", DEFAULT_COLOUR) for k, v in manifest.get("materials", {}).items()}
        shape, self.heights = gltf.read_npy(os.path.join(build, entry["file"]))
        if shape != (self.ny, self.nx):
            raise Refused(f"{entry['file']}: shape {shape}, posts {(self.ny, self.nx)}")
        self.cut = None
        if entry.get("cut"):
            shape, self.cut = gltf.read_npy(os.path.join(build, entry["cut"]))
            if shape != (self.ny - 1, self.nx - 1):
                raise Refused(f"{entry['cut']}: shape {shape}")
        self.whole = {}  # (columns, rows) -> the corners of a chunk with no quad cut

    def height(self, x, y):
        return gltf.drawn_height(self.heights, self.nx, self.ny, self.step, self.x0, self.y0, x, y)

    def chunk(self, stage, chunk, look):
        i0, j0, i1, j1 = chunk["posts"]
        corners = self.corners(i0, j0, i1, j1)
        if not corners:
            return
        columns, rows = i1 - i0 + 1, j1 - j0 + 1
        points = array("f", bytes(12 * columns * rows))
        normals = array("f")
        points[0::3] = array("f", [i * self.step for i in range(columns)]) * rows
        points[1::3] = array("f", [j * self.step for j in range(rows) for _ in range(columns)])
        h, nx, last = self.heights, self.nx, self.nx - 1
        for j in range(j0, j1 + 1):
            row = j * nx
            points[2 + 3 * columns * (j - j0) : 3 * columns * (j - j0 + 1) : 3] = h[row + i0 : row + i1 + 1]
            # Slopes from the whole field's neighbours, so shading runs on across chunks.
            south, north = max(j - 1, 0), min(j + 1, self.ny - 1)
            west = [h[row + max(i0 - 1, 0)], *h[row + i0 : row + i1]]
            east = [*h[row + i0 + 1 : row + i1 + 1], h[row + min(i1 + 1, last)]]
            across = [2 * self.step] * columns
            if i0 == 0:
                across[0] = self.step
            if i1 == last:
                across[-1] = self.step
            along = (north - south) * self.step
            for w, e, dx, s, n in zip(west, east, across, h[south * nx + i0 : south * nx + i1 + 1],
                                      h[north * nx + i0 : north * nx + i1 + 1]):
                a, b = (w - e) / dx, (s - n) / along
                length = sqrt(a * a + b * b + 1)
                normals.extend((a / length, b / length, 1 / length))
        colours, shades = self.paint(chunk, columns, rows)
        mesh(stage, "c_%d_%d" % tuple(chunk["at"]), points, corners, look, normals=normals, colours=colours,
             shades=shades, at=(self.x0 + i0 * self.step, self.y0 + j0 * self.step, 0.0))

    def corners(self, i0, j0, i1, j1):
        """Two triangles a quad, south-west to north-east, leaving out the quads marked as cut."""
        columns = i1 - i0 + 1
        width = self.nx - 1
        cut = self.cut and [self.cut[j * width + i0 : j * width + i1] for j in range(j0, j1)]
        whole = not cut or not any(map(any, cut))
        key = columns, j1 - j0
        if whole and key in self.whole:
            return self.whole[key]
        out = array("i")
        for j in range(j1 - j0):
            for i in range(columns - 1):
                if whole or not cut[j][i]:
                    sw = j * columns + i
                    ne = sw + columns + 1
                    out.extend((sw, sw + 1, ne, sw, ne, ne - 1))
        if whole:
            self.whole[key] = out
        return out

    def paint(self, chunk, columns, rows):
        """The chunk's colours and which of them each post has: its materials' colours by weight, the
        default where nothing is painted."""
        if not self.weights:
            return None, None
        w = chunk["weights"][self.weights]
        if not w["file"]:
            return array("f", DEFAULT_COLOUR), array("i", [0]) * (columns * rows)
        shape, planes = gltf.read_npy(os.path.join(self.build, w["file"]))
        if shape != (len(w["materials"]), rows, columns):
            raise Refused(f"{w['file']}: shape {shape}")
        colours = [self.colours.get(k, DEFAULT_COLOUR) for k in w["materials"]]
        n, mixes, out = columns * rows, {}, array("f")
        shades = array("i", (mixes.setdefault(parts, len(mixes)) for parts in
                             zip(*(planes[k * n : (k + 1) * n] for k in range(len(colours))))))
        for parts in mixes:
            mix = [min(1.0, fsum(c[k] * p for c, p in zip(colours, parts)) / 255) for k in range(3)]
            out.extend(mix if any(parts) else DEFAULT_COLOUR)
        return out, shades


# ------------------------------------------------------------------------------ the export


def export(build, out, pack=None):
    with open(os.path.join(build, "manifest.json"), "rb") as f:
        m = json.load(f)
    if m.get("format") != "via-build-1":
        raise Refused(f"manifest format {m.get('format')!r} is not via-build-1")
    images = Images()
    draft = f"{out}.part"
    try:
        with open(draft, "w+b") as f:
            stage = (Text if out.lower().endswith(".usda") else Crate)(f, prim_name(m["world"]))
            info = write_world(stage, build, m, pack, images)
            stage.finish()
        if out.lower().endswith(".usdz"):
            with open(draft, "rb") as layer:
                bundle(f"{draft}z", f"{prim_name(m['world'])}.usdc", layer, images.files)
            os.replace(f"{draft}z", draft)
        else:
            for name, data in images.files.items():
                path = os.path.join(os.path.dirname(out), name)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as f:
                    f.write(data)
        os.replace(draft, out)
    except zipfile.LargeZipFile:
        raise Refused("this world is too large for one .usdz package: write .usdc") from None
    finally:
        for path in (draft, f"{draft}z"):
            if os.path.exists(path):
                os.remove(path)
    return {**info, "bytes": os.path.getsize(out), "textures": len(images.files)}


def bundle(path, name, layer, files):
    """A .usdz package: a zip that stores its files whole, the stage first, each starting at a multiple
    of 64 bytes so a program can read it in place."""
    contents = [(name, layer), *((k, io.BytesIO(v)) for k, v in files.items())]
    at = 0
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED, allowZip64=False) as z:
        for title, source in contents:
            entry = zipfile.ZipInfo(title)  # dated 1980, whenever it is written
            entry.create_system = 3
            head = 34 + len(title)  # the entry's header, its name and the four bytes before the padding
            pad = -(at + head) % 64
            entry.extra = struct.pack("<HH", 0x1986, pad) + bytes(pad)
            entry.file_size = source.seek(0, io.SEEK_END)
            source.seek(0)
            with z.open(entry, "w") as f:
                shutil.copyfileobj(source, f, 1 << 20)
            at += head + pad + entry.file_size


def write_world(stage, build, m, pack, images):
    if pack is None and m.get("locations", {}).get("pack_root") is not None:
        pack = os.path.join(build, m["locations"]["pack_root"])
    fields = m.get("fields", {})
    surface = next((k for k, v in fields.items() if v.get("role") == "surface"), None)
    weights = next((k for k, v in fields.items() if v.get("role") == "material" and v.get("type") == "weights"), None)
    ground = Ground(build, m, surface, weights) if surface else None
    ground_at = ground.height if ground else lambda x, y: 0.0

    names, columns, asset_of = instances(build, m)
    members = gltf.linear_members(build, m, names)
    lost = not_carried(m, {surface, weights})

    # Prototypes come first, so the root can say what the models lost.
    prototypes = {(a, columns["tint"][r]) for r, a in enumerate(asset_of)}
    prototypes |= {(row["asset"], 1.0) for row in members.values() if row["kind"] == "stock"}
    stage.open("_prototypes", specifier="class")
    paths = {}
    for aid, tint in sorted(prototypes, key=lambda p: (p[0], p[1])):
        name, label = titled(aid if tint == 1 else f"{aid}*{Text.number('f', tint)}")
        stage.open(name, "Xform", kind="component", displayName=label)
        paths[aid, tint] = stage.path
        facts(stage, {"asset": aid, "tint": tint})
        prototype(stage, build, m, aid, tint, pack, images, lost)
        stage.close()
    stage.close()

    stage.open(prim_name(m["world"]), "Xform", kind="assembly")
    facts(stage, {"id": m["id"], "format": m["format"], "frame": m["frame"], "seed": m["seed"]})
    stage.attr("string[]", "via:not_carried", sorted(lost), custom=True)

    if ground:
        stage.open("looks", "Scope")
        path = look(stage, "ground", plain(Link("vertex_colour", "result")), [VERTEX_COLOUR]
                    ) if weights else look(stage, "ground", plain(DEFAULT_COLOUR))
        stage.close()
        stage.open("ground", "Xform", kind="component")
        facts(stage, {"field": surface})
        for chunk in m.get("chunks", []):
            ground.chunk(stage, chunk, path)
        stage.close()

    # By name and not by chunk: a thing keeps its path when it moves, so notes written over the
    # export in another layer still find it.
    stage.open("instances", "Xform", kind="group")
    for r in sorted(range(len(names)), key=names.__getitem__):
        name, label = titled(names[r])
        prototype_path = paths[asset_of[r], columns["tint"][r]]
        stage.open(name, "Xform", displayName=label, instanceable=True, references=prototype_path)
        facts(stage, {"instance": names[r]})
        place(stage, (columns["x"][r] / 1000, columns["y"][r] / 1000, columns["z"][r]),
              -columns["face"][r] / 1000 or 0.0, columns["scale"][r])
        stage.close()
    stage.close()

    if members:
        stage.open("spans", "Xform", kind="group")
        for key, row in sorted(members.items()):
            name, label = titled(key)
            about = {"instance": key, "from": row["from"], "to": row["to"]}
            if row["kind"] == "stock":
                stage.open(name, "Xform", displayName=label, instanceable=True, references=paths[row["asset"], 1.0])
                facts(stage, about)
                place(stage, matrix=row["transform"])
            else:
                stage.open(name, "BasisCurves", displayName=label)
                facts(stage, about)
                first = row["points"][0]
                lines(stage, [[[a - b for a, b in zip(p, first)] for p in row["points"]]], CORD_WIDTH)
                place(stage, first)
            stage.close()
        stage.close()

    if m.get("meshes"):
        stage.open("meshes", "Xform", kind="group")
        for entry in m["meshes"]:
            name, label = titled(entry["name"])
            stage.open(name, "Xform", kind="component", displayName=label)
            facts(stage, {k: entry.get(k) for k in ("feature", "surface", "collides", "material", "triangles")})
            Model(os.path.join(build, entry["file"]), f"mesh {entry['name']}", images, lost).write(stage, GLTF_TO_WORLD)
            stage.close()
        stage.close()

    write_features(stage, build, m, ground_at)
    stage.close()
    return {"instances": len(names), "prototypes": len(prototypes), "not_carried": sorted(lost)}


def instances(build, m):
    """The instance columns, their names, and each row's asset."""
    inst = m.get("instances") or {"count": 0}
    if not inst["count"]:
        return [], {}, []
    columns = {c: gltf.read_npy(os.path.join(build, inst[c]))[1] for c in ("x", "y", "z", "face", "scale", "tint")}
    with open(os.path.join(build, inst["names"]), "rb") as f:
        names = f.read().decode("utf-8").split("\n")[:-1]
    if len(names) != inst["count"] or len(set(names)) != len(names):
        raise Refused("names.txt does not hold one name of its own per instance")
    asset_of = [None] * len(names)
    for chunk in m.get("chunks", []):
        for aid, (first, count) in chunk.get("instances", {}).items():
            asset_of[first : first + count] = [aid] * count
    if len(asset_of) != len(names) or None in asset_of:
        raise Refused(f"the chunks do not place all {len(names)} instances")
    return names, columns, asset_of


def not_carried(m, drawn):
    """What this build holds and the stage does not, in words. Models add their own as they are read."""
    lost = {f"field {k}" for k in m.get("fields", {}) if k not in drawn}
    lost |= {f"material {k}: its texture" for k, v in m.get("materials", {}).items() if v.get("file")}
    lost |= {f"step output {k}" for k, v in m.get("exports", {}).items() if v.get("output") != "linear_spans"}
    for a in m.get("assets", {}).values():
        if a.get("collision", "none") != "none":
            lost.add("collision shapes")
        if len(a.get("files", [])) > 1:
            lost.add("lower-detail copies")
    return lost


def prototype(stage, build, m, aid, tint, pack, images, lost):
    """In the open prim: what every instance of one asset in one tint shares."""
    a = m["assets"][aid]
    if a.get("source") == "model" and not a.get("stand_in"):
        if isinstance(a.get("pack"), str):  # an import's pack binds it (build.md 4, 7)
            root = m.get("locations", {}).get("pack_roots", {}).get(a["pack"])
            pack = os.path.join(build, root) if root is not None else None
        if pack is None:
            raise Refused(f"asset `{aid}` is a model and its pack's root is not known (--pack)")
        Model(os.path.join(pack, a["files"][0]["path"]), f"model {aid}", images, lost).write(stage, a["to_asset"], tint)
        return
    stage.open("looks", "Scope")
    path = look(stage, "colour", plain([min(1.0, c * tint) for c in a.get("colour", DEFAULT_COLOUR)]))
    stage.close()
    shape = a["primitive"] if a.get("source") == "primitive" and not a.get("stand_in") else "box"
    points, corners = {}, array("i")
    for triangle in gltf.primitive_triangles(shape, a["bounds"]):
        corners.extend(points.setdefault(p, len(points)) for p in triangle)
    mesh(stage, shape, array("f", (v for p in points for v in p)), corners, path)


def write_features(stage, build, m, ground_at):
    """Features and footprints as guides, which programs hide until asked, and named points for outputs."""
    with open(os.path.join(build, "features.json"), "rb") as f:
        data = json.load(f)
    known = {f["name"]: f for f in data.get("features", [])}

    def on_ground(p):
        return p[0], p[1], ground_at(p[0], p[1]) if p[2] is None else p[2]

    def draw(name, f):
        """A path or region as lines, a point as an empty transform. A region's rings hold no height
        and a vertex off the extent has none either (9.1): those lie on the ground as drawn."""
        about = {k: f.get(k) for k in ("kind", "authority", "layer", "shape")}
        about.update(footprint_of=f.get("instance"), attrs=f.get("attrs", {}))
        runs = []
        if f["shape"] == "path":
            runs = [f["points"]]
        elif f["shape"] == "region":
            rings = [ring for piece in f.get("pieces", []) for ring in [piece["outer"], *piece.get("holes", [])]]
            runs = [[(x, y, None) for x, y in ring] for ring in rings]
        runs = [[on_ground(p) for p in run] for run in runs]
        name, label = titled(name)
        stage.open(name, "BasisCurves" if runs else "Xform", displayName=label)
        facts(stage, about)
        if runs:
            first = runs[0][0]
            lines(stage, [[[a - b for a, b in zip(p, first)] for p in run] for run in runs], LINE_WIDTH,
                  f["shape"] == "region", (1.0, 0.9, 0.1))
            place(stage, first)
        elif f["shape"] == "point":
            place(stage, on_ground(f["at"]))
        stage.close()

    footprints = [(f["instance"], dict(f, shape="region")) for f in data.get("footprints", [])]
    for group, items in (("features", list(known.items())), ("footprints", footprints)):
        if items:
            stage.open(group, "Xform")
            stage.attr("token", "purpose", "guide", uniform=True)
            for name, f in items:
                draw(name, f)
            stage.close()
    if m.get("outputs"):
        stage.open("outputs", "Xform")
        for key, names in sorted(m["outputs"].items()):
            title, label = titled(key)
            stage.open(title, "Xform", displayName=label)
            for name in names:
                f = known.get(name)
                if f is None:
                    raise Refused(f"output `{key}` names `{name}`, which features.json does not hold")
                title, label = titled(name)
                stage.open(title, "Xform", displayName=label)
                facts(stage, {"kind": f.get("kind"), "shape": f["shape"], "attrs": f.get("attrs", {})})
                if f["shape"] != "region":
                    place(stage, on_ground(f["at"] if f["shape"] == "point" else f["points"][0]))
                stage.close()
            stage.close()
        stage.close()


def main(argv=None):
    p = argparse.ArgumentParser(prog="export.py", description=__doc__.split("\n")[0])
    p.add_argument("build")
    p.add_argument("--out", required=True)
    p.add_argument("--pack")
    try:
        args = p.parse_args(argv)
        if os.path.splitext(args.out)[1].lower() not in (".usd", ".usda", ".usdc", ".usdz"):
            p.error("--out ends in .usdc, .usd, .usda or .usdz")
    except SystemExit as e:
        return 2 if e.code else 0
    try:
        info = export(args.build, args.out, args.pack)
    except (Refused, OSError, KeyError, IndexError, ValueError, struct.error) as e:
        print(f"export.py: {e}", file=sys.stderr)
        return 1
    print(json.dumps(info, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
