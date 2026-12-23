"""Place the rail pieces and fitting. Only the front is painted."""

from base64 import b64encode
from math import hypot
import struct


def _faces(end, start, stop, face):
    """Piece-local vertices in metres. Keep bare UVs in the original timber."""
    length = float((stop - start) / 1000)
    back = float(end.origin_mm[2] / 1000)
    height = float(end.extent_mm[0] / 1000)
    # Four corners per rectangle, in counterclockwise order viewed from outside.
    # End U follows +Y and increasing file rows go towards the back.
    a, b, c, d = (0, 0, 0), (length, 0, 0), (length, height, 0), (0, height, 0)
    e, f, g, h = [(x, y, back) for x, y, _ in (a, b, c, d)]
    # Along the back the tile runs from the original right end towards the left.
    u0, u1, full = (float(x / 42) for x in (start, stop, end.x_mm))
    t = -back / height
    return (
        (face, (a, b, c, d), (0, 0, 1), 0, 1, 1),
        ("end", (f, g, c, b), (1, 0, 0), 0, 1, 1),
        ("left", (h, e, a, d), (-1, 0, 0), 0, 1, 1),
        ("wood", (f, e, h, g), (0, 0, -1), full-u1, full-u0, 1),
        ("wood", (d, c, g, h), (0, 1, 0), u0, u1, t),
        ("wood", (e, f, b, a), (0, -1, 0), u0, u1, t),
    )


def _matrix(placement, local_origin=(0, 0, 0)):
    """The rotation is stored as rows in the drawing and columns in glTF."""
    values = []
    for column in zip(*placement.rotation):
        values.extend([*map(float, column), 0])
    return values + [float(x / 1000) for x in placement.apply(local_origin)] + [1]


def _fitting():
    """A bevelled 6 × 20 mm brass plate and two small slotted screw heads."""
    brass, slots = [], []

    def boss(x, y, chamfer, centre, base, shoulder, top, inset):
        def ring(z, a, b):
            c = chamfer
            corners = [(-a+c, -b), (a-c, -b), (a, -b+c), (a, b-c),
                       (a-c, b), (-a+c, b), (-a, b-c), (-a, -b+c)]
            return [(u, centre+v, z) for u, v in corners]

        bottom = ring(base, x, y)
        mid = ring(shoulder, x, y)
        cap = ring(top, x-inset, y-inset)
        for lower, upper in ((bottom, mid), (mid, cap)):
            for j in range(8):
                a, b = lower[j-1], lower[j]
                c, d = upper[j-1], upper[j]
                brass.extend([(a, b, d), (a, d, c)])
        for j in range(8):
            brass.append(((0, centre, top), cap[j-1], cap[j]))

    boss(3, 10, 1.4, 0, 0, .8, 1.1, .3)
    for y in (-6.5, 6.5):
        boss(1, 1, .53, y, 1.1, 1.2, 1.5, .18)
        a, b, c, d = [(x, y+v, 1.51) for x, v in ((-.68, -.1), (.68, -.1), (.68, .1), (-.68, .1))]
        slots.extend([(a, b, c), (a, c, d)])
    return (("Brass", [.82, .46, .11, 1], brass), ("Slots", [.05, .025, .01, 1], slots))


def model(end, *, pieces=None, fitting_x_mm=None):
    """One mesh per retained piece and an optional separate fitting."""
    pieces = (None,) if pieces is None else pieces
    fronts = ("face",) if len(pieces) == 1 else tuple(p.name+"-face" for p in pieces)
    names = (*fronts, "end", "left", "wood")
    data = bytearray()
    views, accessors, nodes, meshes = [], [], [], []

    def attribute(rows, kind, **extra):
        start = len(data)
        for row in rows:
            data.extend(struct.pack("<" + "f"*len(row), *row))
        views.append(dict(buffer=0, byteOffset=start, byteLength=len(data)-start, target=34962))
        accessors.append(dict(bufferView=len(views)-1, componentType=5126,
                              count=len(rows), type=kind, **extra))
        return len(accessors)-1

    # Reuse the two triangles for each face.
    data.extend(struct.pack("<6H", 0, 1, 2, 0, 2, 3))
    views.append(dict(buffer=0, byteLength=len(data), target=34963))
    accessors.append(dict(bufferView=0, componentType=5123, type="SCALAR", count=6))

    def positions(points):
        return attribute(points, "VEC3", min=list(map(min, zip(*points))),
                         max=list(map(max, zip(*points))))

    for piece, face in zip(pieces, fronts, strict=True):
        start, stop = (0, end.x_mm) if piece is None else (piece.start_mm, piece.stop_mm)
        primitives = []
        for name, points, normal, u0, u1, v in _faces(end, start, stop, face):
            uv = [(u0, 1), (u1, 1), (u1, 1-v), (u0, 1-v)]
            attrs = dict(POSITION=positions(points), NORMAL=attribute([normal]*4, "VEC3"),
                         TEXCOORD_0=attribute(uv, "VEC2"))
            primitives.append(dict(attributes=attrs, indices=0, material=names.index(name)))
        node = dict(name="Painted rail" if len(pieces) == 1 else piece.name, mesh=len(meshes))
        if piece is not None:
            matrix = _matrix(piece.placement)
            if matrix != [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]:
                node["matrix"] = matrix
        nodes.append(node)
        meshes.append(dict(primitives=primitives))

    materials = [dict(name=name, pbrMetallicRoughness=dict(
        baseColorTexture=dict(index=i), metallicFactor=0, roughnessFactor=0.68))
        for i, name in enumerate(names)]
    if fitting_x_mm is not None:
        # The live fitting is located on the original timber. Its mounting
        # rectangle must still fit on one piece after all cuts.
        owners = [p for p in pieces
                  if (0 if p is None else p.start_mm) <= fitting_x_mm-3
                  and fitting_x_mm+3 <= (end.x_mm if p is None else p.stop_mm)]
        if len(owners) != 1:
            raise ValueError("Move or remove the brass fitting before cutting through its seat.")
        owner, = owners
        node = dict(name="Brass fitting", mesh=len(meshes))
        if owner is None:
            node["translation"] = [float(fitting_x_mm / 1000), .022, 0]
        else:
            pose = _matrix(owner.placement, (fitting_x_mm-owner.start_mm, 22, 0))
            if pose[:12] == [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]:
                node["translation"] = pose[12:15]
            else:
                node["matrix"] = pose
        nodes.append(node)
        primitives = []
        for name, colour, triangles in _fitting():
            points, normals = [], []
            for a, b, c in triangles:
                ux, uy, uz = (p-q for p, q in zip(b, a))
                vx, vy, vz = (p-q for p, q in zip(c, a))
                n = (uy*vz-uz*vy, uz*vx-ux*vz, ux*vy-uy*vx)
                length = hypot(*n)
                normals.extend([tuple(x/length for x in n)]*3)
                points.extend(tuple(x/1000 for x in p) for p in (a, b, c))
            attrs = dict(POSITION=positions(points), NORMAL=attribute(normals, "VEC3"))
            primitives.append(dict(attributes=attrs, material=len(materials)))
            materials.append(dict(name=name, pbrMetallicRoughness=dict(
                baseColorFactor=colour, metallicFactor=.85, roughnessFactor=.36)))
        meshes.append(dict(primitives=primitives))

    uri = "data:application/octet-stream;base64," + b64encode(data).decode("ascii")
    return dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=list(range(len(nodes))))],
                nodes=nodes, meshes=meshes,
                buffers=[dict(byteLength=len(data), uri=uri)], bufferViews=views,
                accessors=accessors, materials=materials,
                images=[dict(uri=name+".png") for name in names],
                textures=[dict(source=i, sampler=int(name == "wood")) for i, name in enumerate(names)],
                # Clamp the two axes on finished rectangles. Repeat the bare tile along X.
                samplers=[dict(wrapS=s, wrapT=33071, magFilter=9728, minFilter=9728)
                          for s in (33071, 10497)])
