"""The OpenUSD export of a build directory, `via-usd-1` (spec/usd.md).

    python3 engines/usd/export.py BUILD --out FILE [--pack DIR]

Writes the whole build as an OpenUSD stage. FILE ends in .usdc or .usd (binary) or .usda (text), with
the ground, the models and what else is large in the folder FILE.parts beside it, or in .usdz: one
package. Python's standard library only. It reads the build directory and the pack files its manifest
names, through the glTF export's reading functions. Exit 0 written, 1 a build it cannot read (the reason
on standard error), 2 a bad argument.
"""

import argparse
import hashlib
import json
import os
import re
import runpy
import shutil
import struct
import sys
import tempfile
import zipfile
from array import array
from collections import Counter, defaultdict, namedtuple
from contextlib import contextmanager
from itertools import chain
from math import fsum, inf, sqrt  # not sum: its rounding changed in Python 3.12
from operator import gt, sub
from types import SimpleNamespace

# Loaded by path: Python's isolated mode keeps neighbouring folders off the import path.
gltf = SimpleNamespace(**runpy.run_path(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "gltf", "export.py")))
Refused, DEFAULT_COLOUR, LITTLE = gltf.Refused, gltf.DEFAULT_COLOUR, gltf.LITTLE

LINE_WIDTH = 0.1  # metres: a feature's line, seen when a program shows guides
CORD_WIDTH = 0.02  # metres: linear-spans.md leaves a cord's radius to its reader
TILE = 8  # chunks along each side of the ground one file holds: a file each would be thousands
SHADES = 64  # steps of tint between black and an asset's own colours

# build.md 15.1's water, as the Godot loader draws it.
WATER = (0.12, 0.3, 0.38)
SHORE_GAP = 0.02  # metres

# Every key of a build this export knows, by the table that holds it, as spec/usd.md 5 and 6 list them. After
# the colon, the type of the `via:` attribute that keeps it; `*` is a table passed through unread, each value
# by its own type. A key with no type becomes something else in the stage, or is left out.
KEYS = {table: dict(key.partition(":")[::2] for key in keys.split()) for table, keys in {
    "": "format:string id:string seed:string world engine frame chunks fields materials assets instances features"
        " outputs meets meshes exports files run locations",
    "engine": "epoch:int name:string",
    "frame": "axes:string bearing:string chunk:double chunks:int[] datum:string extent:double[] posts:int[]"
             " resolution:double unit:string",
    "chunks[]": "at:int[] bounds:double[] count:int digest:string groups:int posts:int[] triangles:int features"
                " footprints instances meshes neighbours weights",
    "chunks[].weights.<field>": "file materials",
    "fields.<field>": "max:double min:double posts:int[] role:string tags:string[] taxon:string type:string"
                      " unit:string cover cut file",
    "materials.<material>": "colour:double[] digest:string file:string params:* repeat:double",
    "assets.<asset>": "bounds:double[] collision:string colour:double[] footprint:double2[] origin:double[]"
                      " pack:string params:* primitive:string size:double[] solidity:string source:string"
                      " stand_in:bool tags:string[] taxon:string triangles:int[] files mounts to_asset",
    "assets.<asset>.files[]": "digest path",
    "assets.<asset>.mounts.<mount>": "connector:string at face rise",
    "instances": "count:int face names scale tint x y z",
    "meshes[]": "collides:bool surface:string triangles:int feature file material name",
    "exports.<step>": "output:string folder",
    "features[]": "attrs:* authority:string kind:string layer:string shape:string at name pieces points",
    "features[].pieces[]": "holes outer",
    "footprints[]": "attrs:* authority:string kind:string layer:string instance pieces",
    "footprints[].pieces[]": "holes outer",
    "meets[]": "a:string b:string connector_a:string connector_b:string face_a:int face_b:int gap:int turn:int"
               " z_a:double z_b:double x y",
}.items()}
# The files of a build this export reads or leaves out for a reason.
FILES = re.compile(r"(manifest|features|meets)\.json|(fields|weights|instances|meshes|export)/.+")


# ------------------------------------------------------------------------------ names and values


def prim_name(text):
    """Any text as a USD name, which holds letters, digits and `_`. An id is one as it is. Elsewhere every
    other character, and a first digit, becomes `_X`, its hexadecimal code and `_`: `a.b` is `a_X2E_b`. So
    does a `_` that would read as the start of such a group, so no two texts share a name."""
    if not text:
        raise Refused("the world, a material, a mount or an output has an empty name, and OpenUSD has none")
    return re.sub(r"^[0-9]|[^A-Za-z0-9_]|_(?=X[0-9A-F]+[^A-Za-z0-9])", lambda m: f"_X{ord(m[0]):X}_", text)


def via_name(name):
    """The text prim_name was given."""
    return re.sub(r"_X([0-9A-F]+)_", lambda m: chr(int(m[1], 16)), name)


def shown(name):
    """The name a program shows beside a prim whose own had to be spelled another way."""
    return None if prim_name(name) == name else name


def steps(name):
    """A name of a build (identity.md) as the steps of a path: `town.houses#lot_3` is town, houses, lot_3."""
    return tuple(prim_name(step) for step in re.split("[.#]", name))


def primvar(field, *material):
    """Where a ground's mesh keeps a field, or a field's one material."""
    path = [*steps(field), *map(prim_name, material)]
    if path[-1] == "indices":  # USD reads such a name as the index of another primvar
        path[-1] = "_X69_ndices"
    return ":".join(["primvars:via", *path])


def file_name(table, name):
    """The part that holds a thing, below the folder and without its ending. A name Windows keeps for a
    device gets a `-`, as build.md 3.4 has it."""
    return "/".join([table, *(re.sub(r"^(con|prn|aux|nul|com[1-9]|lpt[1-9])$", r"\1-", step, flags=re.I)
                              for step in steps(name))])


def sound(text):
    """A text USD can hold. A zero byte ends each name of the binary form, and any text in USD's library."""
    if "\0" in text:
        raise Refused(f"{text!r} holds a zero byte, which USD cannot: take it out where it was written")
    return text


def followed(path):
    """A path USD's library follows. It takes no control character, reads arguments after one word, and
    makes each backslash a slash, which only Windows does too."""
    odd = re.search(r"[\x00-\x1f\x7f-\x9f]|:SDF_FORMAT_ARGS:" + (r"|\\" if os.sep == "/" else ""), path)
    if odd:
        raise Refused(f"USD follows no path that holds {odd[0]!r}: {path!r}")
    return path


def once(path, names):
    """What a prim holds, each name once: USD's library opens no file in which one is there twice."""
    if len(set(names)) < len(names):
        raise Refused(f"two things of this build have one path: {path}{Counter(names).most_common(1)[0][0]}")


def signed(number):
    """A whole number in a name, `n` for minus (identity.md 2.2)."""
    return f"n{-number}" if number < 0 else str(number)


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
    "int64": (5, "q", 1), "string": (10, None, 1), "token": (11, None, 1), "asset": (12, None, 1),
    "matrix4d": (15, "d", 16), "double2": (19, "d", 2),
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

# Text and Crate write the same layer. Prims open and close depth first. A path is a string:
# `/world/looks/ground.outputs:surface`. `parts` leads from the layer to the folder of parts.


class Text:
    """The text form (.usda), for reading and comparing small worlds."""

    ENDING = ".usda"

    def __init__(self, file, main, parts):
        self.file, self.depth, self.path, self.parts = file, 0, "", parts
        self.held = [[]]  # in each open prim, `/` before a prim's name and `.` before a property's
        for line in ("#usda 1.0", "(", f'    defaultPrim = "{main}"', '    doc = "via engines/usd"',
                     "    metersPerUnit = 1", '    upAxis = "Z"', ")"):
            self.line(line)

    def line(self, text):
        self.file.write(("    " * self.depth + text + "\n").encode("utf-8"))

    def open(self, name, schema="", specifier="def", **meta):
        self.held[-1].append("/" + name)
        self.held.append([])
        self.path += "/" + name
        rows = []
        for key, value in sorted(meta.items()):
            if value is None:
                continue
            if key == "inherits":
                rows.append(f"prepend inherits = <{value}>")
            elif key == "payload":
                rows.append(f"prepend payload = {self.text('asset', value[0])}<{value[1]}>")
            elif key == "apiSchemas":
                rows.append(f"prepend apiSchemas = {self.text('token[]', value)}")
            elif key == "variants":
                rows += ["variants = {", *(f'    string {k} = "{v}"' for k, v in value.items()), "}",
                         f"prepend variantSets = {self.text('string[]', value)}"]
            else:
                rows.append(f"{key} = " + ("true" if value is True else self.text("string", value)))
        head = f'{specifier} {schema} "{name}"' if schema else f'{specifier} "{name}"'
        self.file.write(b"\n")
        for line in [head + " (", *("    " + row for row in rows), ")", "{"] if rows else [head, "{"]:
            self.line(line)
        self.depth += 1

    def attr(self, kind, name, value=None, custom=False, uniform=False, interpolation=None, connect=None):
        self.held[-1].append("." + name)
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

    def rel(self, name, *targets, custom=False):
        self.held[-1].append("." + name)
        targets = dict.fromkeys(targets)  # the library reads no list with one path twice either
        paths = ", ".join(f"<{path}>" for path in targets)
        self.line(("custom " if custom else "") + f"rel {name}" + (
            f" = [{paths}]" if len(targets) > 1 else f" = {paths}" if targets else ""))

    def choose(self, group, choices):
        """A variant set on the open prim: gives each choice's item while that choice is open."""
        self.file.write(b"\n")
        self.line(f'variantSet "{group}" = {{')
        self.depth += 1
        for name, item in choices.items():
            self.line(f'"{name}" {{')
            self.depth += 1
            self.held.append([])
            yield item
            once(self.path, self.held.pop())
            self.depth -= 1
            self.line("}")
        self.depth -= 1
        self.line("}")

    def close(self):
        once(self.path, self.held.pop())
        self.path = self.path.rpartition("/")[0]
        self.depth -= 1
        self.line("}")

    def finish(self):
        once(self.path, self.held.pop())

    def text(self, kind, value):
        kind, listed = kind.partition("[")[::2]
        _, code, size = TYPES[kind]
        if code is None:
            rows = [self.quoted(kind, text) for text in (value if listed else [value])]
        else:
            if not listed:  # packed as the binary form packs it, so that both refuse what the type cannot hold
                packed = struct.pack(f"{size}{code}", *(value if size > 1 else [value]))
                value = struct.unpack(f"{size}{code}", packed)
            rows = [self.number(code, v) for v in value]
            if kind == "matrix4d":
                return "( " + ", ".join(f"({', '.join(rows[k : k + 4])})" for k in (0, 4, 8, 12)) + " )"
            if size > 1:
                rows = [f"({', '.join(rows[k : k + size])})" for k in range(0, len(rows) // size * size, size)]
        return f"[{', '.join(rows)}]" if listed else rows[0]

    @staticmethod
    def quoted(kind, text):
        if kind == "asset":
            return "@@@" + text.replace("@@@", "\\@@@") + "@@@" if "@" in text else f"@{text}@"
        return '"' + re.sub(r'[\\"]|[\x00-\x1f]', lambda m: "\\" + m[0] if m[0] in '\\"' else
                            f"\\x{ord(m[0]):02x}", sound(text)) + '"'

    @staticmethod
    def number(code, value):
        """The shortest decimal that reads back as the same number."""
        if code in "iq?":
            return str(int(value))
        if code == "d":
            text = repr(value)
        else:
            for digits in (6, 7, 8, 9):
                text = f"{value:.{digits}g}"
                if struct.unpack("f", struct.pack("f", float(text)))[0] == value:
                    break
        return text[:-2] if text.endswith(".0") else text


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
    before = array("i", [0]) + values[:-1]
    try:
        steps = array("i", map(sub, values, before))
    except OverflowError:  # neighbours far apart: the step wraps round 32 bits, as a reader's sum does
        steps = array("i", ((a - b + (1 << 31)) % (1 << 32) - (1 << 31) for a, b in zip(values, before)))
    common = max(Counter(steps).items(), key=lambda item: (item[1], item[0]))[0]
    codes, data = bytearray(), bytearray()
    for k in range(0, len(steps), 1 << 16):  # by blocks: a large world's tables take a million different steps
        block = steps[k : k + (1 << 16)]
        code, kept = {common: 0}, {common: b""}
        for step in set(block) - {common}:
            code[step] = 1 if -128 <= step < 128 else 2 if -32768 <= step < 32768 else 3
            kept[step] = struct.pack("<" + " bhi"[code[step]], step)
        codes += bytes(map(code.__getitem__, block))
        data += b"".join(map(kept.__getitem__, block))
    bits = sum(int.from_bytes(codes[k::4], "little") << 2 * k for k in range(4))
    return lz4(struct.pack("<i", common) + bits.to_bytes((len(codes) + 3) // 4, "little") + data)


def packed_floats(values):
    """USD's coding of numbers that repeat: `t`, how many different ones there are, those, and each value's
    place among them. None where it would save too little."""
    bits = array("I", values.tobytes())
    table = {}
    places = array("i", (table.setdefault(b, len(table)) for b in bits))
    if len(table) * 4 > len(places):
        return None
    data = packed_ints(places)
    return b"t" + struct.pack("<I", len(table)) + raw(array("I", table)) + struct.pack("<Q", len(data)) + data


class Crate:
    """The binary form (.usdc): crate version 0.8.0 of the USD Core Specification 1.0.1, 16.3. Values
    go to the file as they come, equal ones once; the tables that follow them stay in memory."""

    ENDING = ".usdc"
    ARRAY, INLINED, PACKED = 1 << 63, 1 << 62, 1 << 61
    ATTRIBUTE, PRIM, ROOT, RELATIONSHIP, VARIANT, VARIANT_SET = 1, 6, 7, 8, 10, 11  # kinds of spec
    SPECIFIERS = {"def": 0, "over": 1, "class": 2}
    PREPEND, REPLACE = b"\x20", b"\x03"  # what a list does to the one a weaker layer has

    def __init__(self, file, main, parts):
        self.file, self.at, self.parts = file, 88, parts
        file.write(bytes(88))  # the header, known at the end
        self.tokens = {";-)": 0}  # a property's name is a token index below zero, so 0 names nothing
        self.strings, self.fields, self.sets, self.values, self.paths = {}, {}, {}, {}, {}
        self.flat = array("i")  # the field sets, each ended by -1
        self.order, self.names, self.jumps = array("i"), array("i"), array("i")  # the path tree
        self.set_of, self.kind_of = array("i"), array("i")  # by path index
        self.outside = {}  # prims of other files that payloads bring
        self.stack = []
        self._enter("", self._place("", self.token("")), [
            self.field("defaultPrim", self.inline(11, self.token(main))),
            self.field("documentation", self.inline(10, self.string("via engines/usd"))),
            self.field("metersPerUnit", self.value("double", 1.0)),
            self.field("upAxis", self.inline(11, self.token("Z")))])

    # Tables. Each gives a thing its index, the same one when it comes again.

    def token(self, text):
        return self.tokens.setdefault(sound(text), len(self.tokens))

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
                value = array("I", map(self.token if kind == "token[]" else self.string, value))
            count = struct.pack("<Q", len(value) // size)
            if not len(value):
                return self.ARRAY | code << 48
            if len(value) >= 16:  # the format keeps shorter ones plain
                if kind == "int[]":
                    data = packed_ints(value)
                    return self.store(code, count + struct.pack("<Q", len(data)) + data, self.ARRAY | self.PACKED)
                if kind == "float[]":
                    data = packed_floats(value)
                    if data:
                        return self.store(code, count + data, self.ARRAY | self.PACKED)
            return self.store(code, count + raw(value), self.ARRAY)
        if number is None:
            return self.inline(code, self.string(value) if kind == "string" else self.token(value))
        if size == 1 and number not in "dq":
            return self.inline(code, int.from_bytes(struct.pack("<" + number, value), "little"))
        return self.store(code, struct.pack(f"<{size}{number}", *(value if size > 1 else [value])))

    def listed(self, code, how, *items):
        return self.store(code, how + struct.pack("<Q", len(items)) + b"".join(items))

    def paths_value(self, how, *paths):
        return self.listed(34, how, *(struct.pack("<I", self.target(path)) for path in paths))

    def tokens_value(self, names):
        return self.store(41, struct.pack("<Q", len(names)) + raw(array("I", map(self.token, names))))

    # Prims and properties.

    def _enter(self, path, place, fields):
        self.stack.append(SimpleNamespace(path=path, place=place, last=None, fields=fields, properties=[],
                                          children=[]))

    @property
    def path(self):
        return self.stack[-1].path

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
            if value is None:
                continue
            if key == "inherits":
                key, value = "inheritPaths", self.paths_value(self.PREPEND, value)
            elif key == "payload":  # a file and a prim in it, with no time offset
                self.outside[value[1]] = None
                value = self.listed(55, self.PREPEND, struct.pack("<IIdd", self.string(value[0]),
                                                                  self.target(value[1]), 0, 1))
            elif key == "apiSchemas":
                value = self.listed(32, self.PREPEND, *(struct.pack("<I", self.token(api)) for api in value))
            elif key == "variants":
                sets = [struct.pack("<I", self.string(group)) for group in value]
                fields += [
                    self.field("variantSetChildren", self.tokens_value(value)),
                    self.field("variantSetNames", self.listed(33, self.PREPEND, *sets))]
                key, value = "variantSelection", self.store(45, struct.pack("<Q", len(value)) + b"".join(
                    struct.pack("<II", self.string(group), self.string(choice)) for group, choice in value.items()))
            else:
                value = self.value("bool" if value is True else "string" if key == "displayName" else "token", value)
            fields.append(self.field(key, value))
        path = f"{self.path}/{name}"
        self.stack[-1].children.append(name)
        self._enter(path, self._place(path, self.token(name)), fields)

    def choose(self, group, choices):
        """A variant set on the open prim: gives each choice's item while that choice is open."""
        self._spec(self._place(None, self.token(f"{{{group}=}}")), [
            self.field("variantChildren", self.tokens_value(choices))],
            self.VARIANT_SET)
        for name, item in choices.items():  # a name differs between choices, so its path here need not say which
            self._enter(self.path, self._place(None, self.token(f"{{{group}={name}}}")), [])
            yield item
            self.close(self.VARIANT)

    def _property(self, name, fields, kind):
        if not all(name.split(":")):
            raise Refused(f"{self.path}.{name}: USD has no property with an empty name")
        self.stack[-1].properties.append(name)
        # Only an output is ever pointed at, so no other property's path is kept.
        path = f"{self.path}.{name}" if name.startswith("outputs:") else None
        self._spec(self._place(path, -self.token(name)), fields, kind)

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
            fields.append(self.field("connectionPaths", self.paths_value(self.REPLACE, connect)))
        self._property(name, fields, self.ATTRIBUTE)

    def rel(self, name, *targets, custom=False):
        targets = dict.fromkeys(targets)
        fields = [self.field("variability", self.inline(44, 1))]
        if custom:
            fields.append(self.field("custom", self.inline(1, 1)))
        if targets:
            fields.append(self.field("targetPaths", self.paths_value(self.REPLACE, *targets)))
        self._property(name, fields, self.RELATIONSHIP)

    def close(self, kind=None):
        prim = self.stack.pop()
        once(prim.path + ".", prim.properties)
        once(prim.path + "/", prim.children)
        if prim.properties:
            prim.fields.append(self.field("properties", self.tokens_value(prim.properties)))
        if prim.children:
            prim.fields.append(self.field("primChildren", self.tokens_value(prim.children)))
        self._spec(prim.place, prim.fields, kind or (self.PRIM if self.stack else self.ROOT))

    # The file's tail: six tables, then where each is.

    def write(self, data):
        self.file.write(data)
        self.at += len(data)

    def finish(self):
        for path in self.outside:
            if self.set_of[self.paths[path]] < 0:
                self._place(path, self.token(path[1:]))
        self.close()
        held = array("i", (k for k, fields in enumerate(self.set_of) if fields >= 0))
        for path, k in self.paths.items():
            if self.set_of[k] < 0 and path not in self.outside:
                raise ValueError(f"{path} is pointed at and never written")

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
            ("SPECS", count(held) + b"".join(ints(array("i", column)) for column in (
                held, (self.set_of[k] for k in held), (self.kind_of[k] for k in held)))),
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
        ops.append(("float3", "xformOp:scale", scale))
    for op in ops:
        stage.attr(*op)
    stage.attr("token[]", "xformOpOrder", [name for _, name, _ in ops], uniform=True)


def flat(kind, value):
    """A list from a build's JSON as an attribute of that type takes it: one run of numbers."""
    code, size = TYPES[kind[:-2]][1:]
    if code is None:
        return value
    return array("B" if code == "?" else code, value if size == 1 else chain.from_iterable(value))


def keep(stage, name, value):
    """What Via passes through unread, by the type of each value (spec/usd.md 4)."""
    if value is None:
        return
    if isinstance(value, dict) and value and "" not in value:
        for key in sorted(value):
            keep(stage, f"{name}:{prim_name(key)}", value[key])
        return
    rows = value if isinstance(value, list) else [value]
    kinds, kind = {type(v) for v in rows}, None
    if len(kinds) == 1:
        kind = {bool: "bool", int: "int", float: "double", str: "string"}.get(*kinds)
    elif kinds == {int, float} and all(float(v) == v for v in rows):
        kind = "double"
    if kind == "int" and not -(1 << 31) <= min(rows) <= max(rows) < 1 << 31:
        kind = "int64" if -(1 << 63) <= min(rows) <= max(rows) < 1 << 63 else None
    if kind == "string" and any("\0" in text for text in rows):
        kind = None
    if kind is None:
        kind, value = "string", json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    elif rows is value:
        kind, value = kind + "[]", flat(kind + "[]", value)
    stage.attr(kind, name, value, custom=True)


def nest(stage, rows, schema="", specifier="def", kind=None):
    """For each (path, item), sorted by path: opens the prims above the last step, the groups, and gives
    that step and the item. The caller opens and closes the item's own prim."""
    inside, last = [], ()
    for path, item in sorted(rows, key=lambda row: row[0]):
        if last and path[: len(last)] == last:
            raise Refused(f"{'/'.join(path)}: two names of this build have one path, or a name is also a group")
        shared = 0
        while shared < min(len(inside), len(path) - 1) and inside[shared] == path[shared]:
            shared += 1
        for _ in inside[shared:]:
            stage.close()
        for step in path[shared:-1]:
            stage.open(step, schema, specifier, kind=kind)
        inside, last = list(path[:-1]), path
        yield path[-1], item
    for _ in inside:
        stage.close()


def box(points, margin=0.0):
    """The least box around a flat array of points, as USD's extent."""
    return array("f", [min(points[k::3]) - margin for k in range(3)] + [max(points[k::3]) + margin for k in range(3)])


def surface(stage, points, corners, normals=None, colours=None, shades=None, uvs=(), double_sided=False):
    """In the open Mesh prim: its triangles. Without normals USD draws each face flat, as glTF does.
    `colours` holds one for each vertex, or with `shades`, each vertex's place among them."""
    if normals is not None and level(points, normals):
        normals = None
    if double_sided:
        stage.attr("bool", "doubleSided", True, uniform=True)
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


def mesh(stage, name, points, corners, looks=(), label=None, body=None, guide=False, fields=(), **shape):
    """A Mesh prim. `looks`: each material and the faces it is for, or one alone for them all. `body`: things bump
    into it, as it is (`none`) or as its hull (`convexHull`)."""
    apis = ["MaterialBindingAPI"] if looks else []
    stage.open(name, "Mesh", apiSchemas=apis + (BODY if body else []) or None, displayName=label)
    if looks:
        stage.rel("material:binding", looks[0][0])
    if body:
        stage.attr("token", "physics:approximation", body, uniform=True)
    if guide:
        stage.attr("token", "purpose", "guide", uniform=True)
    stage.attr("float3[]", "extent", box(points))
    surface(stage, points, corners, **shape)
    for key, values in fields:
        stage.attr("float[]", key, values, interpolation="vertex")
    if len(looks) > 1:
        stage.attr("token", "subsetFamily:materialBind:familyType", "partition", uniform=True)  # a face is in one
        for look, faces in looks:
            stage.open(look.rpartition("/")[2], "GeomSubset", apiSchemas=["MaterialBindingAPI"])
            stage.rel("material:binding", look)
            stage.attr("token", "elementType", "face", uniform=True)
            stage.attr("token", "familyName", "materialBind", uniform=True)
            stage.attr("int[]", "indices", faces)
            stage.close()
    stage.close()


BODY = ["PhysicsCollisionAPI", "PhysicsMeshCollisionAPI"]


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


def look(stage, name, inputs, nodes=(), about=None, label=None):
    """A material: a UsdPreviewSurface with `inputs`, and the shaders those read."""
    stage.open(name, "Material", displayName=label)
    path = stage.path
    if about:
        about()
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


def reader(node, kind, name):
    """The shader that reads a mesh's own values by name."""
    return node, f"UsdPrimvarReader_{kind}", [("string", "varname", name)], (kind, "result")


VERTEX_COLOUR = reader("vertex_colour", "float3", "displayColor")


class Paint(namedtuple("Paint", "path kind name colour rows")):
    """A colour of an asset that its tints restate: `colour` times each of `rows`. A colour that is shown is 1 at
    most. What multiplies a picture (`float4`) may be more, since the picture is darker than white."""

    def put(self, stage, tint=1.0, **how):
        stage.attr(self.kind, self.name, self.at(tint), **how)

    def at(self, tint):
        colour, most = [c * tint for c in self.colour], inf if self.kind == "float4" else 1.0
        values = array("f", (min(most, v * colour[k % 3]) for k, v in enumerate(self.rows)))
        return values + array("f", [1.0]) if self.kind == "float4" else values


# ------------------------------------------------------------------------------ model files


class Images:
    """The pictures of every model and material, each written once, under its name and a digest."""

    def __init__(self, folder):
        self.folder, self.names = folder, {}
        self.known = {}  # where a model has a picture -> its file here: many models share few files

    def add(self, name, data):
        """The picture's file in the folder of parts, or None when USD programs do not all read its kind."""
        kind = ".png" if data[:8] == b"\x89PNG\r\n\x1a\n" else ".jpg" if data[:3] == b"\xff\xd8\xff" else None
        if kind is None:
            return None
        digest = hashlib.blake2b(data, digest_size=6).hexdigest()
        if digest not in self.names:
            self.names[digest] = f"textures/{re.sub('[^A-Za-z0-9]+', '_', name)[:64]}_{digest}{kind}"
            os.makedirs(os.path.join(self.folder, "textures"), exist_ok=True)
            with open(os.path.join(self.folder, self.names[digest]), "wb") as f:
                f.write(data)
        return self.names[digest]


def holds(value, key):
    """Whether a JSON value has something under `key`, however deep."""
    if isinstance(value, dict):
        return bool(value.get(key)) or any(holds(v, key) for v in value.values())
    return isinstance(value, list) and any(holds(v, key) for v in value)


def apart(a, b):
    """How far apart two colours are: up to 1, they count as one. They come as the square roots of linear numbers, near
    what sRGB stores and rounded alike everywhere. A tenth lighter or darker is the limit, and a twentieth between
    two channels, since that is another hue: a green door must not turn grey."""
    low, _, high = sorted(map(sub, a, b))
    return max(10 * high, -10 * low, 20 * (high - low))


def by_colour(colours, places, corners):
    """A mesh's faces in groups of nearly one colour (spec/usd.md 4): each group's colour with its faces, and whether
    every vertex drawn has its group's colour. `places`: which of `colours` each vertex has."""
    above = list(range(len(places)))  # for each vertex an earlier one of its part, or itself

    def first(v):
        while above[v] != v:
            above[v] = v = above[above[v]]
        return v

    for a, b, c in zip(corners[0::3], corners[1::3], corners[2::3]):
        if not above[a] == above[b] == above[c]:
            a, b, c = first(a), first(b), first(c)
            above[a] = above[b] = above[c] = min(a, b, c)
    parts, groups = defaultdict(list), {}
    for v, place in enumerate(places):
        parts[first(v)].append(colours[place])
    faces = [first(v) for v in corners[0::3]]  # each one's part
    mean = {v: tuple(fsum(c) / len(parts[v]) for c in zip(*parts[v])) for v in dict.fromkeys(faces)}
    roots = {rgb: [sqrt(c) for c in rgb] for rgb in mean.values()}
    for rgb in roots:
        if all(apart(roots[rgb], roots[group]) > 1 for group in groups):
            groups[rgb] = array("i")
    nearest = {rgb: min(groups, key=lambda group: apart(roots[rgb], roots[group])) for rgb in roots}
    for face, v in enumerate(faces):
        groups[nearest[mean[v]]].append(face)
    exact = all(set(parts[v]) == {nearest[rgb]} for v, rgb in mean.items())
    return list(groups.items()) or [(colours[0], array("i"))], exact


class Model:
    """A glTF file as prims: its materials, then its default scene's nodes and meshes."""

    NUMBERS = {5120: ("b", 127), 5121: ("B", 255), 5122: ("h", 32767), 5123: ("H", 65535), 5125: ("I", 1),
               5126: ("f", 1)}
    SIZES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    WRAPS = {10497: "repeat", 33071: "clamp", 33648: "mirror"}
    READ = {"KHR_materials_emissive_strength", "KHR_mesh_quantization"}
    CARRIED = "POSITION", "NORMAL", "COLOR_0", "TEXCOORD_"  # vertex data, by how its name begins

    def __init__(self, path, title, images):
        self.doc, self.buffers = gltf.read_gltf(path)
        self.path, self.title, self.images = path, title, images
        self.colours = {None: None}  # an accessor -> what vertex_colours made of it
        self.groups = {}  # a primitive -> what looks_of made of it
        self.lost = {what for what in ("animations", "cameras", "skins") if self.doc.get(what)}
        # glTF has a file list every extension it uses.
        self.lost.update(f"extension {name}" for name in self.doc.get("extensionsUsed", []) if name not in self.READ)
        if holds(self.doc, "extras"):
            self.lost.add("extras")
        if len(self.doc.get("scenes", ())) > 1:
            self.lost.add("other scenes")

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
            share = {v: max(v / most, -1.0) for v in set(out)}  # a byte has few values, a mesh many bytes
            return array("f", map(share.__getitem__, out))
        return array("i" if size == 1 else "f", out)

    def corners(self, primitive, count):
        """A primitive's triangles as vertex indexes, or None for points and lines."""
        mode = primitive.get("mode", 4)
        if mode < 4:
            return None
        c = self.numbers(primitive["indices"]) if "indices" in primitive else array("i", range(count))
        if max(c, default=-1) >= count:
            raise Refused(f"{self.title}: a part has {count} vertices and an index of {max(c)}")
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

    def parts(self, node):
        """The parts of a node's mesh. One without positions has no shape, and one that has them holds as many of
        everything else (glTF 2.0, 3.7.2.1)."""
        every = self.doc["meshes"][node["mesh"]]["primitives"] if "mesh" in node else []
        shaped = [p for p in every if "POSITION" in p["attributes"]]
        if shaped != every:
            self.lost.add("a part without positions")
        for p in shaped:
            many = {name: self.doc["accessors"][k]["count"] for name, k in p["attributes"].items()}
            for name, n in many.items():
                if n != many["POSITION"] and name.startswith(self.CARRIED):
                    raise Refused(f"{self.title}: a part has {many['POSITION']} vertices and {n} values of {name}")
        return shaped

    def solid(self, matrix):
        """Every triangle at once, taken by `matrix` out of the file's axes: points, each kept once, and
        corners."""
        known, corners = {}, array("i")
        todo = [(r, matrix) for r in reversed(self.roots())]
        while todo:
            index, above = todo.pop()
            n = self.doc["nodes"][index]
            m = times(above, self.local(n)) if self.local(n) else above
            for p in self.parts(n):
                xyz = self.numbers(p["attributes"]["POSITION"])
                order = self.corners(p, len(xyz) // 3)
                if order is not None:
                    places = [known.setdefault(tuple(m[r] * x + m[r + 1] * y + m[r + 2] * z + m[r + 3]
                                                     for r in (0, 4, 8)), len(known))
                              for x, y, z in zip(xyz[0::3], xyz[1::3], xyz[2::3])]
                    corners.extend(places[v] for v in (order[::-1] if mirrored(m) else order))
            todo += [(c, m) for c in reversed(n.get("children", []))]
        return array("f", chain.from_iterable(known)), corners

    @staticmethod
    def local(n):
        """A node's own transform as a 3 by 4 matrix, or None."""
        if "matrix" in n:
            return [n["matrix"][4 * c + r] for r in range(3) for c in range(4)]  # it comes column by column
        if any(k in n for k in ("translation", "rotation", "scale")):
            return trs(n.get("translation", (0, 0, 0)), n.get("rotation", (0, 0, 0, 1)), n.get("scale", (1, 1, 1)))
        return None

    # Writing.

    def looks(self, stage, names, paints):
        """The materials in use, in the open prim: each one's path by what looks_of calls it."""
        used, todo = set(), list(self.roots())
        while todo:
            node = self.doc["nodes"][todo.pop()]
            todo += node.get("children", [])
            for p in self.parts(node):
                used.update(key for key, _ in self.looks_of(p))
        return {key: self.material(stage, names, paints, *key) for key in sorted(used, key=repr)}

    def nodes(self, stage, name, looks, paints):
        stage.open(name, "Xform")
        names = set()
        for r in self.roots():
            self.node(stage, r, names, looks, paints)
        stage.close()

    def looks_of(self, primitive):
        """The materials a primitive needs, each with the faces it is for: its index, and what its vertices' colours
        do to it. None: they have none. `each`: every vertex shows its own. Under a picture, which USD's surface
        cannot multiply by a vertex's colour, those of a group of faces: 3 numbers the picture is multiplied by."""
        index, own = primitive.get("material"), self.vertex_colours(primitive)
        if own is None or not self.base_picture(index):
            return [((index, None if own is None else "each"), ())]
        if id(primitive) not in self.groups:
            groups, exact = by_colour(*own, self.corners(primitive, len(own[1])) or ())
            if not exact:
                self.lost.add("shades of vertex colours over a texture")
            self.groups[id(primitive)] = [((index, rgb), faces) for rgb, faces in groups]
        return self.groups[id(primitive)]

    def vertex_colours(self, primitive):
        """A primitive's own colours, each different one once, and which of them each vertex has. None when it has
        none or all are white."""
        index = primitive["attributes"].get("COLOR_0")
        if index not in self.colours:
            self.colours[index] = self.read_colours(index)
        return self.colours[index]

    def read_colours(self, index):
        values, size, known = self.numbers(index), self.SIZES[self.doc["accessors"][index]["type"]], {}
        if size == 4 and min(values[3::4]) < 1:
            self.lost.add("vertex colours' opacity")
        places = array("i", (known.setdefault(rgb, len(known)) for rgb in
                             zip(values[0::size], values[1::size], values[2::size])))
        colours = [tuple(min(1.0, max(0.0, v)) for v in rgb) for rgb in known]  # glTF 2.0, 3.7.2.1
        return None if all(min(rgb) == 1 for rgb in colours) else (colours, places)

    def factor(self, index):
        if index is None:
            return [*DEFAULT_COLOUR, 1.0]
        return self.doc["materials"][index].get("pbrMetallicRoughness", {}).get("baseColorFactor", [1, 1, 1, 1])

    def base_picture(self, index):
        """The picture that colours a material, or None."""
        pbr = self.doc["materials"][index].get("pbrMetallicRoughness", {}) if index is not None else {}
        return self.picture(pbr["baseColorTexture"])[0] if "baseColorTexture" in pbr else None

    def material(self, stage, names, paints, index, vertices):
        m = self.doc["materials"][index] if index is not None else {"name": "default"}
        pbr = m.get("pbrMetallicRoughness", {})
        name, label = part(m.get("name") or f"material_{index}", names)
        *colour, alpha = self.factor(index)
        group = vertices if vertices and vertices != "each" else (1.0, 1.0, 1.0)
        nodes = {}

        def texture(node, info, space, scale=None, bias=None, outputs=("float3", "rgb")):
            """A shader reading one of the material's textures, or None when its picture is not carried."""
            path, wraps = self.picture(info)
            if path is None:
                return None
            uv = "st" if not info.get("texCoord") else f"st{info['texCoord']}"
            nodes[uv] = reader(uv, "float2", uv)
            given = [("asset", "file", stage.parts + path), ("token", "sourceColorSpace", space),
                     ("token", "wrapS", wraps[0]), ("token", "wrapT", wraps[1]), ("float2", "st", Link(uv, "result"))]
            if scale and tuple(scale) != (1.0,) * 4:
                given.append(("float4", "scale", scale))
            if bias:
                given.append(("float4", "bias", bias))
            nodes[node] = (node, "UsdUVTexture", given, outputs)
            return node

        picture = Paint(f"{stage.path}/{name}/base_colour", "float4", "inputs:scale", colour, group)
        base = "baseColorTexture" in pbr and texture("base_colour", pbr["baseColorTexture"], "sRGB", picture.at(1.0))
        if base:
            paints.append(picture)
            shown = Link(base, "rgb")
        elif vertices:
            nodes["vertex_colour"] = VERTEX_COLOUR
            shown = Link("vertex_colour", "result")
        else:
            paints.append(Paint(f"{stage.path}/{name}/surface", "color3f", "inputs:diffuseColor", colour, group))
            shown = paints[-1].at(1.0)
        surface = plain(shown, pbr.get("roughnessFactor", 1.0), pbr.get("metallicFactor", 1.0)
                        ) if index is not None else plain(shown)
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
        return look(stage, name, surface, nodes.values(), label=label)

    def picture(self, info):
        """A texture's picture among the parts and how it repeats, or (None, None)."""
        t = self.doc["textures"][info["index"]]
        sampler = self.doc["samplers"][t["sampler"]] if "sampler" in t else {}
        wraps = [self.WRAPS[sampler.get(k, 10497)] for k in ("wrapS", "wrapT")]
        if sampler.get("magFilter") == 9728:
            self.lost.add("a texture's nearest filter")
        if "source" in t:
            image = self.doc["images"][t["source"]]
            uri = image.get("uri", "data:")  # without one its bytes are in the model, as those of such a URI are
            key = (self.path, t["source"]) if uri.startswith("data:") else (os.path.dirname(self.path), uri)
            if key not in self.images.known:
                self.images.known[key] = self.images.add(image.get("name") or self.title.split()[-1], self.data(image))
            if self.images.known[key]:
                return self.images.known[key], wraps
        self.lost.add("a texture that is not PNG or JPEG")
        return None, None

    def data(self, image):
        """A picture's bytes, from the model or a file beside it."""
        if "bufferView" not in image:
            return gltf._uri(self.path, image["uri"])
        v = self.doc["bufferViews"][image["bufferView"]]
        start = v.get("byteOffset", 0)
        return bytes(self.buffers[v["buffer"]][start : start + v["byteLength"]])

    def node(self, stage, index, names, looks, paints):
        n = self.doc["nodes"][index]
        name, label = part(n.get("name") or f"node_{index}", names)
        stage.open(name, "Xform", displayName=label)
        if self.local(n):
            place(stage, matrix=self.local(n))
        names = set()
        for p in self.parts(n):
            title = self.doc["meshes"][n["mesh"]].get("name") or f"mesh_{n['mesh']}"
            self.primitive(stage, title, p, names, looks, paints)
        for c in n.get("children", []):
            self.node(stage, c, names, looks, paints)
        stage.close()

    def primitive(self, stage, title, p, names, looks, paints):
        attributes = p["attributes"]
        points = self.numbers(attributes["POSITION"])
        corners = self.corners(p, len(points) // 3)
        if corners is None:
            return self.lost.add("points and lines")
        if p.get("targets"):
            self.lost.add("shape keys")
        for name in attributes:
            if not name.startswith(self.CARRIED):
                self.lost.add(f"vertex data {name}")
        name, label = part(title, names)
        groups, (colours, shades) = self.looks_of(p), self.vertex_colours(p) or (None, None)
        if colours is not None:
            colours = array("f", chain.from_iterable(colours))
            if groups[0][0][1] == "each":
                paints.append(Paint(f"{stage.path}/{name}", "color3f[]", "primvars:displayColor",
                                    self.factor(p.get("material"))[:3], colours))
                colours = paints[-1].at(1.0)
        uvs = []
        for uv in sorted(k for k in attributes if k.startswith("TEXCOORD_")):
            values = self.numbers(attributes[uv])
            values[1::2] = array("f", (1 - v for v in values[1::2]))  # glTF counts down from the top, USD up
            uvs.append(("st" if uv == "TEXCOORD_0" else "st" + uv[9:], values))
        mesh(stage, name, points, corners, [(looks[key], faces) for key, faces in groups], label,
             colours=colours, shades=shades, uvs=uvs,
             normals=self.numbers(attributes["NORMAL"]) if "NORMAL" in attributes else None,
             double_sided="material" not in p or self.doc["materials"][p["material"]].get("doubleSided", False))


def write_model(stage, copies, matrix, collision):
    """In the open prim: every detail copy's materials under `looks`, its nodes under `model`, whose matrix
    takes the file's axes to the asset's, and what things bump into. Gives the colours a tint restates."""
    start, names, paints = len(stage.path) + 1, set(), []
    stage.open("looks", "Scope")
    looks = [copy.looks(stage, names, paints) for copy in copies]
    stage.close()
    every, many = {f"LOD{k}": k for k in range(len(copies))}, len(copies) > 1
    stage.open("model", "Xform", variants={"LOD": "LOD0"} if many else None)
    place(stage, matrix=matrix)
    for k in stage.choose("LOD", every) if many else every.values():
        copies[k].nodes(stage, f"lod{k}", looks[k], paints)
    stage.close()
    if collision in ("hull", "mesh"):
        points, corners = copies[0].solid(matrix)
        if corners:
            mesh(stage, "collision", points, corners, body="convexHull" if collision == "hull" else "none", guide=True)
    return [paint._replace(path=paint.path[start:]) for paint in paints]


def times(a, b):
    """Two 3 by 4 matrices as one: what `a` does to what `b` did."""
    return [a[r] * b[c] + a[r + 1] * b[4 + c] + a[r + 2] * b[8 + c] + (a[r + 3] if c == 3 else 0.0)
            for r in (0, 4, 8) for c in range(4)]


def mirrored(m):
    """Whether a 3 by 4 matrix turns a shape inside out, so that its triangles have to run the other way."""
    return (m[0] * (m[5] * m[10] - m[6] * m[9]) + m[1] * (m[6] * m[8] - m[4] * m[10])
            + m[2] * (m[4] * m[9] - m[5] * m[8])) < 0


def trs(t, q, s):
    """A glTF node's translation, rotation and scale as a 3 by 4 matrix, row by row."""
    x, y, z, w = q
    turn = ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
            (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
            (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))
    return [v for r in range(3) for v in (turn[r][0] * s[0], turn[r][1] * s[1], turn[r][2] * s[2], t[r])]


# ------------------------------------------------------------------------------ the ground


BYTES = array("f", (b / 255 for b in range(256)))  # a weight as written, as a part of 1


class Ground:
    """Each chunk's ground: the surface field as a mesh, split and cut as build.md 15.1 draws it, every
    other field on its posts, and the water over it."""

    def __init__(self, build, m):
        frame, self.build, self.fields = m["frame"], build, m.get("fields", {})
        self.x0, self.y0 = frame["extent"][:2]
        (self.nx, self.ny), self.step = frame["posts"], frame["resolution"]
        self.colours = {k: v.get("colour") or DEFAULT_COLOUR for k, v in m.get("materials", {}).items()}
        whole = [k for k, f in sorted(self.fields.items()) if f.get("file") and not f.get("posts")]
        drawn = next((k for k in whole if self.fields[k].get("role") == "surface"), None)
        self.heights = self.read(self.fields[drawn]["file"], (self.ny, self.nx)) if drawn else None
        cut = drawn and self.fields[drawn].get("cut")
        self.cut = self.read(cut, (self.ny - 1, self.nx - 1)) if cut else None
        self.others = {k: self.read(self.fields[k]["file"], (self.ny, self.nx)) for k in whole if k != drawn}
        self.water = next((v for k, v in self.others.items() if "water_level" in (self.fields[k].get("tags") or ())
                           ), None) if drawn else None
        weights = [k for k, f in sorted(self.fields.items()) if f.get("type") == "weights"]
        self.painted = next((k for k in weights if self.fields[k].get("role") == "material"), None)
        self.any = bool(whole or weights)
        self.whole = {}  # (columns, rows) -> the corners of a chunk with no quad cut

    def read(self, file, shape):
        found, values = gltf.read_npy(os.path.join(self.build, file))
        if found != shape:
            raise Refused(f"{file}: shape {found}, not {shape}")
        return values

    def height(self, x, y):
        """The ground's height as drawn, 0 where the build has none."""
        if self.heights is None:
            return 0.0
        return gltf.drawn_height(self.heights, self.nx, self.ny, self.step, self.x0, self.y0, x, y)

    def window(self, values, posts):
        """A field's values at a chunk's posts."""
        i0, j0, i1, j1 = posts
        out = array("f")
        for row in range(j0 * self.nx, (j1 + 1) * self.nx, self.nx):
            out.extend(values[row + i0 : row + i1 + 1])
        return out

    def write(self, stage, chunk, water):
        """In the open prim, which stands at the chunk's south-west post: `ground`, and `water` where there
        is some, drawn with the material at that path. Gives the least box around both."""
        posts = i0, j0, i1, j1 = chunk["posts"]
        columns, rows = i1 - i0 + 1, j1 - j0 + 1
        points = array("f", bytes(12 * columns * rows))
        points[0::3] = array("f", [i * self.step for i in range(columns)]) * rows
        points[1::3] = array("f", [j * self.step for j in range(rows) for _ in range(columns)])
        if self.heights is not None:
            points[2::3] = self.window(self.heights, posts)
        corners = self.corners(*posts)
        fields = [(primvar(k), self.window(values, posts)) for k, values in self.others.items()]
        colours = shades = None
        for name, w in sorted(chunk.get("weights", {}).items()):
            n, planes = columns * rows, ()
            if w["file"]:
                planes = self.read(w["file"], (len(w["materials"]), rows, columns))
                fields += [(primvar(name, material), array("f", map(BYTES.__getitem__, planes[k * n : (k + 1) * n])))
                           for k, material in enumerate(w["materials"])]
            if name == self.painted:
                colours, shades = self.paint(w["materials"], planes, n)
        if self.heights is None:
            colours = shades = None  # nothing to see: a level sheet that keeps the fields
        mesh(stage, "ground", points, corners, colours=colours, shades=shades, fields=fields,
             normals=self.normals(*posts) if self.heights is not None else None, guide=self.heights is None,
             body="none" if corners and self.heights is not None else None)
        bounds = box(points)
        over = self.surf(stage, posts, water) if self.water else None
        if over:
            bounds = array("f", [*map(min, bounds[:3], over[:3]), *map(max, bounds[3:], over[3:])])
        return bounds, bool(over)

    def normals(self, i0, j0, i1, j1):
        """Slopes from the whole field's neighbours, so shading runs on across chunks."""
        h, nx, last, columns, out = self.heights, self.nx, self.nx - 1, i1 - i0 + 1, array("f")
        for j in range(j0, j1 + 1):
            row, south, north = j * nx, max(j - 1, 0), min(j + 1, self.ny - 1)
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
                out.extend((a / length, b / length, 1 / length))
        return out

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

    def paint(self, materials, planes, n):
        """The colours of a chunk's `n` posts and which of them each has: its materials' colours by weight,
        the default where nothing is painted."""
        if not planes:
            return array("f", DEFAULT_COLOUR), array("i", [0]) * n
        colours = [self.colours.get(k, DEFAULT_COLOUR) for k in materials]
        mixes, out = {}, array("f")
        shades = array("i", (mixes.setdefault(parts, len(mixes)) for parts in
                             zip(*(planes[k * n : (k + 1) * n] for k in range(len(colours))))))
        for parts in mixes:
            mix = [min(1.0, fsum(c[k] * p for c, p in zip(colours, parts)) / 255) for k in range(3)]
            out.extend(mix if any(parts) else DEFAULT_COLOUR)
        return out, shades

    def surf(self, stage, posts, look):
        """The water over a chunk, in each quad with a wet post, clearer where it is shallow. Gives the box
        around it, or None."""
        i0, j0, i1, j1 = posts
        h, w, nx = self.heights, self.water, self.nx
        if not any(map(gt, self.window(w, posts), self.window(h, posts))):
            return None
        used, corners = {}, array("i")  # a post -> its vertex
        for row in range(j0 * nx, j1 * nx, nx):
            for k in range(row + i0, row + i1):
                quad = k, k + 1, k + nx + 1, k + nx
                if any(w[q] > h[q] for q in quad):
                    sw, se, ne, nw = (used.setdefault(q, len(used)) for q in quad)
                    corners.extend((sw, se, ne, sw, ne, nw))
        points, opacity = array("f"), array("f")
        for k in used:
            j, i = divmod(k, nx)
            z = w[k] if w[k] > h[k] else self.shore(i, j)
            points.extend(((i - i0) * self.step, (j - j0) * self.step, z))
            opacity.append(min(0.85, max(0.3, 0.3 + 1.2 * (z - h[k]))))
        mesh(stage, "water", points, corners, [(look, ())] if look else (), double_sided=True,
             normals=array("f", (0, 0, 1)) * len(used), fields=[("primvars:displayOpacity", opacity)])
        return box(points)

    def shore(self, i, j):
        """The water's height at a dry post beside wet ones: under the post's own ground, so that the edge
        lies between them. It runs on level under a bank, and beside a falling stream it falls too."""
        h, w = self.heights, self.water
        level, depth, n = 0.0, 0.0, 0
        for b in range(max(j - 1, 0), min(j + 2, self.ny)):
            for k in range(b * self.nx + max(i - 1, 0), b * self.nx + min(i + 2, self.nx)):
                if w[k] > h[k]:
                    level, depth, n = level + w[k], depth + (w[k] - h[k]), n + 1
        ground = h[j * self.nx + i]
        return level / n if level / n <= ground - SHORE_GAP else ground - max(depth / n, SHORE_GAP)


# ------------------------------------------------------------------------------ the export


WRITTEN = "written.json"  # in the folder of parts: what an export wrote
# What systems and programs leave in any folder: settings, previews, and what a USB stick cannot say of a file.
LITTER = re.compile(r"(.*/)?(\.DS_Store|\._[^/]+|Thumbs\.db|desktop\.ini|\.thumbs/.+\.png)")


def digests(out, beside):
    """A digest of each file of an export, by its path in the folder of parts. The first file's path is empty."""
    found, paths = {}, [out] if os.path.exists(out) else []
    for path in paths + [os.path.join(here, file) for here, _, files in os.walk(beside) for file in files]:
        name = "" if path == out else os.path.relpath(path, beside).replace(os.sep, "/")
        if name != WRITTEN and not LITTER.fullmatch(name):
            with open(path, "rb") as f:
                found[name] = hashlib.blake2b(f.read(), digest_size=16).hexdigest()
    return found


def seal(z):
    """A digest of what a package holds. An export leaves one as the package's comment."""
    held = [(entry.filename, entry.CRC, entry.file_size) for entry in z.infolist()]
    return hashlib.blake2b(json.dumps(held).encode(), digest_size=16).hexdigest().encode()


def spare(out, beside):
    """Refuse to replace a person's work: files the last export did not write, or that changed since."""
    listed = {}
    try:
        if beside:
            with open(os.path.join(beside, WRITTEN), "rb") as f:
                listed = dict(json.load(f))
        else:  # a package
            with zipfile.ZipFile(out) as z:
                if z.comment == seal(z):
                    return
    except (FileNotFoundError, zipfile.BadZipFile, ValueError, TypeError):
        pass
    theirs = [os.path.normpath(f"{beside}/{name}" if name else out)
              for name, digest in sorted(digests(out, beside).items()) if listed.get(name) != digest]
    if theirs:
        named = theirs[:10] + [f"and {len(theirs) - 10} more"] * (len(theirs) > 10)
        raise Refused("\n  ".join(["the last export did not write these files, or they changed since:", *named]) +
                      "\nMove what you want to keep and delete the rest. Edits go in a layer (spec/usd.md 7).")


def export(build, out, pack=None):
    with open(os.path.join(build, "manifest.json"), "rb") as f:
        m = json.load(f)
    if m.get("format") != "via-build-1":
        raise Refused(f"manifest format {m.get('format')!r} is not via-build-1")
    folder, title = os.path.split(out)
    if folder and not os.path.isdir(folder):
        raise Refused(f"{folder} is not a folder: make it first, or write elsewhere")
    followed(os.path.abspath(out))
    form, package = Text if out.lower().endswith(".usda") else Crate, out.lower().endswith(".usdz")
    beside = "" if package else f"{out}.parts"
    if os.path.lexists(beside) and not os.path.isdir(beside):
        raise Refused(f"{beside} is not a folder: move it, or write elsewhere")
    spare(out, beside)  # before a long export, and again once there is something to put in their place
    with tempfile.TemporaryDirectory(prefix=f".{title}.", dir=folder or ".") as work:
        draft, parts = os.path.join(work, "stage"), os.path.join(work, "parts")
        os.mkdir(parts)
        with open(draft, "w+b") as f:
            stage = form(f, prim_name(m["world"]), "./" if package else f"./{title}.parts/")
            info = World(build, m, pack, stage, parts, package).write()
            stage.finish()
        if package:
            bundle(os.path.join(work, "package"), f"{prim_name(m['world'])}.usdc", draft, parts)
            draft, wrote = os.path.join(work, "package"), [""]
        else:
            listed = digests(draft, parts)
            with open(os.path.join(parts, WRITTEN), "wb") as f:
                f.write(json.dumps(listed, indent=1, sort_keys=True).encode())
            wrote = [*listed, WRITTEN]
        size = sum(os.path.getsize(os.path.join(parts, name) if name else draft) for name in wrote)
        spare(out, beside)
        moves = [] if package else [(beside, os.path.join(work, "old")), (parts, beside)]
        done = []
        try:
            for move in [*moves, (draft, out)]:
                if os.path.lexists(move[0]):
                    os.replace(*move)
                    done.append(move)
        except OSError:  # on Windows, a file that another program holds open
            for source, target in reversed(done):
                os.replace(target, source)
            raise
    return {**info, "bytes": size}


def bundle(path, name, layer, folder):
    """A .usdz package: a zip that stores its files whole, the stage first, each starting at a multiple
    of 64 bytes so a program can read it in place."""
    pictures = os.path.join(folder, "textures")
    files = [(name, layer)] + [(f"textures/{file}", os.path.join(pictures, file))
                               for file in sorted(os.listdir(pictures) if os.path.isdir(pictures) else ())]
    at = 0
    try:
        with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED, allowZip64=False) as z:
            for title, source in files:
                entry = zipfile.ZipInfo(title)  # dated 1980, whenever it is written
                entry.create_system = 3
                head = 34 + len(title)  # the entry's header, its name and the four bytes before the padding
                pad = -(at + head) % 64
                entry.extra = struct.pack("<HH", 0x1986, pad) + bytes(pad)
                entry.file_size = os.path.getsize(source)
                with open(source, "rb") as f, z.open(entry, "w") as to:
                    shutil.copyfileobj(f, to, 1 << 20)
                at += head + pad + entry.file_size
            z.comment = seal(z)
    except zipfile.LargeZipFile:
        raise Refused("this world is too large for one .usdz package: write .usdc") from None


class World:
    """One export of one build: its root layer, the folder for the parts, and what neither could hold."""

    def __init__(self, build, m, pack, stage, folder, package):
        self.build, self.m, self.stage, self.folder, self.package = build, m, stage, folder, package
        root = m.get("locations", {}).get("pack_root")
        self.pack = pack if pack is not None or root is None else os.path.join(build, root)
        self.root, self.images = "/" + prim_name(m["world"]), Images(folder)
        self.lost = set()  # what has no place in this stage
        self.lacks = defaultdict(list)  # what a model or a material lost -> which of them did
        self.names, self.columns, self.asset_of = instances(build, m)
        self.spans, taken = {}, list(self.names)
        for step, entry in sorted(m.get("exports", {}).items()):  # these may add assets of their own
            self.spans[step] = gltf.linear_members(build, {"assets": m["assets"], "exports": {step: entry}}, taken)
            taken += self.spans[step]
        self.ground = Ground(build, m)
        self.paints = {}  # an asset -> the colours its tints restate
        self.side = round(m["frame"]["chunk"] * 1000)
        self.corner = [round(v * 1000) for v in m["frame"]["extent"][:2]]
        self.post = round(m["frame"]["resolution"] * 1000)
        self.near = {tuple(chunk["at"]): self.chunk_name(chunk) for chunk in m.get("chunks", [])}
        self.features = {f["name"]: f for f in self.listed("features", "features")}
        self.footprints = {f["instance"]: f for f in self.listed("features", "footprints")}
        self.lost.update(re.match("[^/]*/?", name)[0] for name in m.get("files", {}) if not FILES.fullmatch(name))

    def listed(self, file, table):
        """The records of one table of features.json or meets.json. A table neither should have is not carried."""
        name = self.m.get(file)
        if not name:
            return []
        with open(os.path.join(self.build, name), "rb") as f:
            data = json.load(f)
        self.lost.update(f"{name}: {key}" for key in data if key not in ("features", "footprints", "meets"))
        return data.get(table, [])

    def write(self):
        stage, m = self.stage, self.m
        stage.open(self.root[1:], "Xform", kind="assembly")
        self.fact("string", "stage", "via-usd-1")
        self.facts("", m)
        self.facts("engine", m.get("engine", {}), "engine:")
        self.facts("frame", m["frame"], "frame:")
        for table in (self.write_looks, self.write_assets, self.write_tints, self.write_materials, self.write_chunks,
                      self.write_instances, self.write_fields, self.write_meshes, self.write_features,
                      self.write_outputs, self.write_meets, self.write_exports, self.write_reports):
            table()
        lost = sorted([*self.lost, *(f"{what} ({table}: {len(names)}, first {min(names)})"
                                     for (what, table), names in self.lacks.items())])
        self.fact("string[]", "not_carried", lost)
        stage.close()
        return {"assets": len(m.get("assets", {})), "instances": len(self.names), "not_carried": lost,
                "textures": len(self.images.names)}

    # What every table uses.

    def at(self, table, name):
        """The path of a thing in the stage."""
        return "/".join([self.root, table, *steps(name)])

    def fact(self, kind, key, value):
        self.stage.attr(kind, f"via:{key}", value, custom=True)

    def facts(self, table, values, under=""):
        """One table of the build as attributes of the open prim, or what this export does not know of it."""
        for key, value in sorted(values.items()):
            kind = KEYS[table].get(key)
            if kind is None:
                self.lost.add(f"{table}.{key}".lstrip("."))
            elif kind == "*":
                keep(self.stage, f"via:{under}{key}", value or None)
            elif kind and value is not None:
                self.fact(kind, under + key, flat(kind, value) if kind.endswith("[]") else value)

    def lack(self, table, name, lost):
        """What a model or a material lost, on its own prim, which is open. The world's says each kind once."""
        if lost:
            self.fact("string[]", "not_carried", sorted(lost))
        for what in lost:
            self.lacks[what, table].append(name)

    def payload(self, name, prim):
        """What brings a prim of a part, or None in a package, which has no parts."""
        return None if self.package else (f"{self.stage.parts}{name}{self.stage.ENDING}", f"/{prim}")

    @contextmanager
    def part(self, name, main):
        """The layer a part is written to: a file of its own, or in a package the root layer."""
        if self.package:
            yield self.stage
            return
        path = os.path.join(self.folder, *name.split("/")) + self.stage.ENDING
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w+b") as f:
            layer = type(self.stage)(f, main, "../" * name.count("/"))
            yield layer
            layer.finish()

    @contextmanager
    def loaded(self, layer, prim, schema="Xform"):
        """The prim a payload brings, open in its part, or in a package the prim that is open already."""
        if not self.package:
            layer.open(prim, schema)
        yield layer
        if not self.package:
            layer.close()

    def copied(self, path, name):
        """A file of the build among the parts, as an address."""
        target = os.path.join(self.folder, *name.split("/"))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copyfile(path, target)
        return self.stage.parts + followed(name)

    # The tables, in the order they are written.

    def write_looks(self):
        stage, ground = self.stage, self.ground
        plainly = any(entry.get("material") is None for entry in self.m.get("meshes", []))
        if ground.heights is None and not plainly:
            return
        stage.open("looks", "Scope")
        if ground.heights is not None and ground.painted:
            look(stage, "ground", plain(Link("vertex_colour", "result")), [VERTEX_COLOUR])
        elif ground.heights is not None:
            look(stage, "ground", plain(DEFAULT_COLOUR))
        if plainly:
            look(stage, "plain", plain(DEFAULT_COLOUR))
        if ground.water:
            depth = ("float", "opacity", Link("depth", "result"))
            look(stage, "water", [*plain(WATER, 0.25), ("float", "ior", 1.33), depth],
                 [reader("depth", "float", "displayOpacity")])
        stage.close()

    def write_assets(self):
        assets = self.m.get("assets", {})
        if assets:
            self.stage.open("assets", specifier="class")
            for prim, aid in nest(self.stage, [(steps(aid), aid) for aid in assets], specifier="class"):
                self.write_asset(prim, aid, assets[aid])
            self.stage.close()

    def write_asset(self, prim, aid, a):
        stage, name, kind = self.stage, file_name("assets", aid), a.get("collision")
        model = a.get("source") == "model" and not a.get("stand_in")
        copies = self.models(aid, a) if model else []
        stage.open(prim, "Xform", "class", apiSchemas=["GeomModelAPI"], kind="component",
                   payload=self.payload(name, prim) if model else None)
        self.fact("string", "asset", aid)
        self.facts("assets.<asset>", a)
        self.fact("double", "tint", 1.0)
        if a.get("files"):
            self.fact("string[]", "files", [file["path"] for file in a["files"]])
            self.fact("string[]", "digests", [file.get("digest", "") for file in a["files"]])
            for file in a["files"]:
                self.facts("assets.<asset>.files[]", file)
            if not model:  # a stand-in's box lies in the asset's own axes already
                self.fact("double[]", "to_asset", flat("double[]", a["to_asset"]))
        notices = {copy.doc.get("asset", {}).get("copyright") for copy in copies} - {None, ""}
        if notices:
            self.fact("string[]", "copyright", sorted(notices))
        if a.get("bounds"):
            stage.attr("float3[]", "extentsHint", array("f", a["bounds"]))
        if a.get("mounts"):
            stage.open("mounts", "Scope")
            for key, mount in sorted(a["mounts"].items()):
                stage.open(prim_name(key), "Xform", displayName=shown(key))
                self.facts("assets.<asset>.mounts.<mount>", mount)
                place(stage, (*mount["at"], mount.get("rise", 0)), -mount["face"] / 1000 or 0.0)
                stage.close()
            stage.close()
        if kind == "box":
            x0, y0, z0, x1, y1, z1 = a["bounds"]
            stage.open("collision", "Cube", apiSchemas=BODY[:1])
            stage.attr("float3[]", "extent", array("f", [-0.5] * 3 + [0.5] * 3))
            stage.attr("token", "purpose", "guide", uniform=True)
            stage.attr("double", "size", 1.0)
            place(stage, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), scale=(x1 - x0, y1 - y0, z1 - z0))
            stage.close()
        if model:
            with self.part(name, prim) as layer, self.loaded(layer, prim):
                self.paints[aid] = write_model(layer, copies, a["to_asset"], kind)
            self.lack("models", aid, set().union(*(copy.lost for copy in copies)))
        else:
            self.paints[aid] = write_shape(stage, a, kind)
        stage.close()

    def models(self, aid, a):
        """An asset's files, the finest first."""
        root = self.pack
        if isinstance(a.get("pack"), str):  # an import's pack binds it (build.md 4, 7)
            root = self.m.get("locations", {}).get("pack_roots", {}).get(a["pack"])
            root = os.path.join(self.build, root) if root is not None else None
        if root is None:
            raise Refused(f"asset `{aid}` is a model and its pack's root is not known (--pack)")
        return [Model(os.path.join(root, file["path"]), f"model {aid}", self.images) for file in a["files"]]

    def model(self, aid, tint):
        """The class a thing inherits: its asset, or the asset in a tint."""
        shade = int(tint * SHADES + 0.5)
        return "/".join([self.root, *(("assets", *steps(aid)) if shade == SHADES else
                                      ("tints", *steps(aid), f"t{shade}"))])

    def write_tints(self):
        stage = self.stage
        used = {(aid, int(tint * SHADES + 0.5)) for aid, tint in zip(self.asset_of, self.columns.get("tint", ()))}
        rows = [((*steps(aid), f"t{shade}"), (aid, shade)) for aid, shade in used if shade != SHADES]
        if not rows:
            return
        stage.open("tints", specifier="class")
        for prim, (aid, shade) in nest(stage, rows, specifier="class"):
            stage.open(prim, "Xform", "class", inherits=self.at("assets", aid))
            for over, paint in nest(stage, [(tuple(p.path.split("/")), p) for p in self.paints[aid]], specifier="over"):
                stage.open(over, specifier="over")
                paint.put(stage, shade / SHADES)
                stage.close()
            stage.close()
        stage.close()

    def write_materials(self):
        stage, materials = self.stage, self.m.get("materials", {})
        if not materials:
            return
        stage.open("materials", "Scope")
        for name, entry in sorted(materials.items()):
            nodes, lost = [], []
            inputs = plain(entry.get("colour") or DEFAULT_COLOUR, 0.85)  # as build.md 10 has a mesh's
            if entry.get("file"):
                if self.pack is None:
                    raise Refused(f"material `{name}` has a picture and its pack's root is not known (--pack)")
                with open(os.path.join(self.pack, entry["file"]), "rb") as f:
                    path = self.images.add(name, f.read())
                if path is None:
                    lost.append("a picture that is not PNG or JPEG")
                else:
                    tile = 1 / entry["repeat"]
                    nodes = [reader("st", "float2", "st"),
                             ("tile", "UsdTransform2d", [("float2", "in", Link("st", "result")),
                                                         ("float2", "scale", (tile, tile))], ("float2", "result")),
                             ("picture", "UsdUVTexture", [
                                 ("asset", "file", stage.parts + path), ("token", "sourceColorSpace", "sRGB"),
                                 ("float2", "st", Link("tile", "result")), ("token", "wrapS", "repeat"),
                                 ("token", "wrapT", "repeat")], ("float3", "rgb"))]
                    inputs[0] = ("color3f", "diffuseColor", Link("picture", "rgb"))

            def about(name=name, entry=entry, lost=lost):
                self.fact("string", "name", name)
                self.facts("materials.<material>", entry)
                self.lack("materials", name, lost)

            look(stage, prim_name(name), inputs, nodes, about, shown(name))
        stage.close()

    def chunk_name(self, chunk):
        """A chunk by its ground: how many squares it has each way, and in millimetres their side and its
        south-west post. An edit of a ground's points then never meets a ground with other posts."""
        (i0, j0, i1, j1), (x, y) = chunk["posts"], self.chunk_corner(chunk)
        return f"c{i1 - i0}x{j1 - j0}_{self.post}_{signed(x)}_{signed(y)}"

    def chunk_corner(self, chunk):
        return [corner + post * self.post for corner, post in zip(self.corner, chunk["posts"])]

    def write_chunks(self):
        stage, ground, chunks = self.stage, self.ground, self.m.get("chunks", [])
        drawn = ground.heights is not None
        stage.open("chunks", "Xform", kind="group", apiSchemas=["MaterialBindingAPI"] if drawn else None)
        if drawn:
            stage.rel("material:binding", self.at("looks", "ground"))
        tiles = {}  # by place and not by index, so the ground a file holds stays in it when a world grows
        for chunk in chunks:
            x, y = (v // (self.side * TILE) for v in self.chunk_corner(chunk))
            tiles.setdefault((y, x), []).append(chunk)
        for (y, x), some in sorted(tiles.items()):
            name = f"ground/{signed(x)}_{signed(y)}"
            if ground.any:
                with self.part(name, self.chunk_name(some[0])) as layer:
                    for chunk in some:
                        self.write_chunk(chunk, name, layer)
            else:
                for chunk in some:
                    self.write_chunk(chunk)
        stage.close()

    def write_chunk(self, chunk, name=None, layer=None):
        stage, prim, water = self.stage, self.chunk_name(chunk), self.root + "/looks/water"
        stage.open(prim, "Xform", apiSchemas=["GeomModelAPI"] if layer else None, kind="component",
                   payload=self.payload(name, prim) if layer else None)
        self.facts("chunks[]", chunk)
        for w in chunk.get("weights", {}).values():
            self.facts("chunks[].weights.<field>", w)
        rows = chain.from_iterable(self.names[first : first + n] for first, n in chunk.get("instances", {}).values())
        for key, table, things in (("instances", "instances", rows), ("meshes", "meshes", chunk.get("meshes", ())),
                                   ("features", "features", chunk.get("features", ())),
                                   ("footprints", "footprints", chunk.get("footprints", ()))):
            stage.rel(f"via:{key}", *(self.at(table, thing) for thing in things), custom=True)
        stage.rel("via:neighbours",
                  *(f"{self.root}/chunks/{self.near[tuple(at)]}" for at in chunk.get("neighbours", ())),
                  custom=True)
        place(stage, [v / 1000 for v in self.chunk_corner(chunk)] + [0.0])
        if layer:
            with self.loaded(layer, prim):
                bounds, wet = self.ground.write(layer, chunk, water if self.package else None)
            stage.attr("float3[]", "extentsHint", bounds)
            if wet and not self.package:  # a part cannot point at a material outside it
                stage.open("water", specifier="over", apiSchemas=["MaterialBindingAPI"])
                stage.rel("material:binding", water)
                stage.close()
        stage.close()

    def write_instances(self):
        # By name and not by chunk: a thing keeps its path when it moves, so an edit in another layer finds it.
        stage, columns = self.stage, self.columns
        stage.open("instances", "Xform", kind="group")
        self.facts("instances", self.m.get("instances") or {})
        for prim, r in nest(stage, [(steps(name), r) for r, name in enumerate(self.names)], "Xform", kind="group"):
            tint = columns["tint"][r]
            stage.open(prim, "Xform", inherits=self.model(self.asset_of[r], tint), instanceable=True)
            self.fact("string", "name", self.names[r])
            if tint != 1:
                self.fact("double", "tint", tint)
            place(stage, (columns["x"][r] / 1000, columns["y"][r] / 1000, columns["z"][r]),
                  -columns["face"][r] / 1000 or 0.0, (columns["scale"][r],) * 3)
            stage.close()
        stage.close()

    def write_fields(self):
        stage, fields = self.stage, self.m.get("fields", {})
        if not fields:
            return
        stage.open("fields", "Scope")
        for prim, name in nest(stage, [(steps(name), name) for name in fields], "Scope"):
            entry = fields[name]
            stage.open(prim, "Scope")
            self.fact("string", "name", name)
            self.facts("fields.<field>", entry)
            if entry.get("posts"):
                i0, j0, i1, j1 = entry["posts"]
                shape = j1 - j0 + 1, i1 - i0 + 1
                self.fact("float[]", "values", self.ground.read(entry["file"], shape))
                self.fact("bool[]", "cover", self.ground.read(entry["cover"], shape))
            stage.close()
        stage.close()

    def write_meshes(self):
        stage, entries, materials = self.stage, self.m.get("meshes", []), self.m.get("materials", {})
        if not entries:
            return
        stage.open("meshes", "Xform", kind="group")
        for prim, entry in nest(stage, [(steps(entry["name"]), entry) for entry in entries], "Xform", kind="group"):
            name, bound, body = file_name("meshes", entry["name"]), entry.get("material"), entry.get("collides")
            # One node, one primitive, in glTF's axes (build.md 10): turned to Via's, (x, -z, y). Nothing in it is
            # lost: beside those it says only what the entry does.
            file = Model(os.path.join(self.build, entry["file"]), f"mesh {entry['name']}", self.images)
            node = file.doc["nodes"][file.roots()[0]]
            source = file.doc["meshes"][node["mesh"]]["primitives"][0]
            points, normals = (turned(file.numbers(source["attributes"][key])) for key in ("POSITION", "NORMAL"))
            corners = file.corners(source, len(points) // 3)
            x, y, z = node.get("translation", (0, 0, 0))
            at, uvs = (x, 0.0 - z, y), []
            if materials.get(bound, {}).get("file"):
                plan = array("f", bytes(len(points) // 3 * 8))
                for k in (0, 1):
                    plan[k::2] = array("f", (at[k] + v for v in points[k::3]))
                uvs = [("st", plan)]
            stage.open(prim, "Mesh", apiSchemas=["MaterialBindingAPI"] + (BODY if body else []), kind="component",
                       payload=self.payload(name, prim))
            self.fact("string", "name", entry["name"])
            self.facts("meshes[]", entry)
            stage.rel("via:feature", self.at("features", entry["feature"]), custom=True)
            stage.rel("material:binding",
                      f"{self.root}/materials/{prim_name(bound)}" if bound in materials else self.at("looks", "plain"))
            if body:
                stage.attr("token", "physics:approximation", "none", uniform=True)
            stage.attr("float3[]", "extent", box(points))
            place(stage, at)
            with self.part(name, prim) as layer, self.loaded(layer, prim, "Mesh"):
                surface(layer, points, corners, normals=normals, uvs=uvs, double_sided=True)
            stage.close()
        stage.close()

    def runs(self, f):
        """A feature's lines: one for a path, a ring each for a region, or a point alone. A ring holds no
        height and a vertex off the extent has none either (build.md 9.1): those lie on the ground as drawn."""
        if "pieces" in f:
            runs = [[(*p, None) for p in ring] for piece in f["pieces"] for ring in [piece["outer"], *piece["holes"]]]
        else:
            runs = [f["points"] if "points" in f else [f["at"]]]
        return [[(x, y, self.ground.height(x, y) if z is None else z) for x, y, z in run] for run in runs]

    def write_features(self):
        for table, items in (("features", self.features), ("footprints", self.footprints)):
            if items:
                self.stage.open(table, "Xform")
                self.stage.attr("token", "purpose", "guide", uniform=True)
                for prim, name in nest(self.stage, [(steps(name), name) for name in items], "Xform"):
                    self.write_feature(prim, table, name, items[name])
                self.stage.close()

    def write_feature(self, prim, table, name, f):
        stage, runs = self.stage, self.runs(f)
        drawn = bool(runs) and "at" not in f
        stage.open(prim, "BasisCurves" if drawn else "Xform")
        self.fact("string", "name", name)
        self.facts(f"{table}[]", f)
        if "pieces" in f:
            self.fact("int[]", "pieces", array("i", (1 + len(piece["holes"]) for piece in f["pieces"])))
            for piece in f["pieces"]:
                self.facts(f"{table}[].pieces[]", piece)
        if table == "footprints":
            stage.rel("via:instance", self.at("instances", name), custom=True)
        if drawn:
            lines(stage, [[[a - b for a, b in zip(p, runs[0][0])] for p in run] for run in runs], LINE_WIDTH,
                  "pieces" in f, (1.0, 0.9, 0.1))
        if runs:
            place(stage, runs[0][0])
        stage.close()

    def write_outputs(self):
        stage, outputs = self.stage, self.m.get("outputs", {})
        if not outputs:
            return
        stage.open("outputs", "Xform")
        for key, names in sorted(outputs.items()):
            stage.open(prim_name(key), "Xform", displayName=shown(key))
            for prim, name in nest(stage, [(steps(name), name) for name in names], "Xform"):
                if name not in self.features:
                    raise Refused(f"output `{key}` names `{name}`, which features.json does not hold")
                runs, view = self.runs(self.features[name]), eye(self.features[name]) if key == "bookmark" else None
                stage.open(prim, "Camera" if view else "Xform")
                self.fact("string", "name", name)
                stage.rel("via:feature", self.at("features", name), custom=True)
                if view:  # 75 degrees from top to bottom, and as far as Godot's (build.md 15.1)
                    x0, y0, x1, y1 = self.m["frame"]["extent"]
                    across = sqrt((x1 - x0) * (x1 - x0) + (y1 - y0) * (y1 - y0))
                    stage.attr("float2", "clippingRange", (0.05, across + 100))
                    stage.attr("float", "focalLength", 13.1951)
                    stage.attr("float", "horizontalAperture", 36.0)
                    stage.attr("float", "verticalAperture", 20.25)
                    place(stage, matrix=view)
                elif runs:
                    place(stage, runs[0][0])
                stage.close()
            stage.close()
        stage.close()

    def write_meets(self):
        meets = self.listed("meets", "meets")
        if not meets:
            return
        # Every thing, and every group of things: a placed set can have the mount.
        stage, things = self.stage, {name[: end.start()] for name in self.names for end in re.finditer("[.#]|$", name)}
        stage.open("meets", "Xform")
        for prim, row in nest(stage, [((prim_name(f"{row['a']}+{row['b']}"),), row) for row in meets]):
            name, between = f"{row['a']}+{row['b']}", {}
            for mount in (row["a"], row["b"]):  # a thing's mount is its name and one step more
                for owner in (mount, mount.rpartition(".")[0]):
                    table = "features" if owner in self.features else "instances" if owner in things else None
                    if table:
                        between[self.at(table, owner)] = None
                        break
            stage.open(prim, "Xform", displayName=name)
            self.fact("string", "name", name)
            self.facts("meets[]", row)
            stage.rel("via:between", *between, custom=True)
            place(stage, (row["x"], row["y"], row["z_a"]))
            stage.close()
        stage.close()

    def write_exports(self):
        stage, exports = self.stage, self.m.get("exports", {})
        if not exports:
            return
        stage.open("exports", "Xform", kind="group")
        for prim, step in nest(stage, [(steps(step), step) for step in exports], "Xform", kind="group"):
            entry, found = exports[step], []
            for here, _, files in os.walk(os.path.join(self.build, entry["folder"])):
                found += [os.path.join(here, file) for file in files]
            stage.open(prim, "Xform", kind="group")
            self.fact("string", "name", step)
            self.facts("exports.<step>", entry)
            if self.package and found:
                self.lost.add(f"the files of export step {step}")
            elif not self.package:
                names = sorted(os.path.relpath(path, self.build).replace(os.sep, "/").partition("/")[2]
                               for path in found)
                top = entry["folder"].partition("/")[0]
                self.fact("asset[]", "files", [self.copied(os.path.join(self.build, top, name), f"exports/{name}")
                                               for name in names])
            self.write_spans(self.spans[step])
            stage.close()
        stage.close()

    def write_spans(self, members):
        stage = self.stage
        for key, row in sorted(members.items()):
            stock = row["kind"] == "stock"
            stage.open(prim_name(key), "Xform" if stock else "BasisCurves", displayName=shown(key),
                       inherits=self.model(row["asset"], 1) if stock else None,
                       instanceable=stock or None)
            for about, value in (("name", key), ("from", row["from"]), ("to", row["to"])):
                self.fact("string", about, value)
            if stock:
                place(stage, matrix=row["transform"])
            else:
                first = row["points"][0]
                lines(stage, [[[a - b for a, b in zip(p, first)] for p in row["points"]]], CORD_WIDTH)
                place(stage, first)
            stage.close()

    def write_reports(self):
        found = [key for key in ("changes", "diagnostics") if os.path.isfile(os.path.join(self.build, f"{key}.json"))]
        if found and self.package:
            self.lost.add("the build's reports")
        elif found:
            self.stage.open("reports", "Scope")
            for key in found:
                self.fact("asset", key, self.copied(os.path.join(self.build, f"{key}.json"), f"reports/{key}.json"))
            self.stage.close()


def turned(values):
    """Points or directions in glTF's axes, in Via's: (x, -z, y)."""
    out = array("f", bytes(4 * len(values)))
    out[0::3], out[1::3], out[2::3] = values[0::3], array("f", (0.0 - z for z in values[2::3])), values[1::3]
    return out


def eye(f):
    """The view a bookmark asks for, as build.md 15.1 has it: a camera's matrix, or None."""
    attrs = f.get("attrs") or {}
    at, toward, rise = f.get("at"), attrs.get("toward"), attrs.get("eye_height")
    aim = toward.get("at") if isinstance(toward, dict) else None
    if not (at and aim and None not in at and None not in aim and type(rise) in (int, float)):
        return None
    x, y, z = aim[0] - at[0], aim[1] - at[1], aim[2] - at[2] - rise
    flat_, length = sqrt(x * x + y * y), sqrt(x * x + y * y + z * z)
    if flat_ < 0.001:
        return None
    ahead, right = (x / length, y / length, z / length), (y / flat_, 0.0 - x / flat_, 0.0)
    up = (right[1] * ahead[2], 0.0 - right[0] * ahead[2], right[0] * ahead[1] - right[1] * ahead[0])
    return [v for k in range(3) for v in (right[k], up[k], 0.0 - ahead[k], at[k] + (rise if k == 2 else 0))]


def write_shape(stage, a, collision):
    """In the open prim: a primitive, or the box that stands for a model this build has none of."""
    colour = a.get("colour") or DEFAULT_COLOUR
    stage.open("looks", "Scope")
    path = look(stage, "colour", plain(colour))
    stage.close()
    shape = a["primitive"] if a.get("source") == "primitive" and not a.get("stand_in") else "box"
    known, corners = {}, array("i")
    for triangle in gltf.primitive_triangles(shape, a["bounds"]):
        corners.extend(known.setdefault(p, len(known)) for p in triangle)
    points = array("f", chain.from_iterable(known))
    stage.open("model", "Xform")
    stage.open("lod0", "Xform")
    mesh(stage, shape, points, corners, [(path, ())])
    stage.close()
    stage.close()
    if collision in ("hull", "mesh"):
        mesh(stage, "collision", points, corners, body="convexHull" if collision == "hull" else "none", guide=True)
    return [Paint("looks/colour/surface", "color3f", "inputs:diffuseColor", colour, (1.0, 1.0, 1.0))]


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
    except (Refused, OSError, KeyError, IndexError, ValueError, ArithmeticError, struct.error) as e:
        print(f"export.py: {e}", file=sys.stderr)
        return 1
    print(json.dumps(info, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
