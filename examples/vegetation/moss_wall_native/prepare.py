"""Prepare the native Godot version of Via's seeded moss-wall fixture."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import struct
import sys
import zlib

import bpy
import numpy as np


WIDTH, HEIGHT = 2048, 1024
SUPERSAMPLING = 2
COURSE_DEPTH_MIN_M = -0.025
COURSE_DEPTH_MAX_M = 0.16
TUFT_RADIUS_M = 0.018
TUFT_SPACING_M = 0.031
SCAN_TILE_M = 0.45 * 216 / 1024


def godot(point):
    x, y, z = point
    return x, z, -y


def coverage_uv(point, top):
    """Map the front and course fields to two channels of a common image."""
    x, y, z = point
    depth = (-y - COURSE_DEPTH_MIN_M) / (COURSE_DEPTH_MAX_M - COURSE_DEPTH_MIN_M)
    return (x + 2.5) / 4.5, depth if top else 1 - z / 2.7


def verify_course_margin(course_mask):
    """Check the uninterrupted patch of stone visible in the fixed close camera."""
    height, width = course_mask.shape
    first = round(coverage_uv((-0.86, 0, 0), True)[0] * width)
    last = round(coverage_uv((-0.72, 0, 0), True)[0] * width)
    strip = course_mask[:, first:last]
    occupied = np.flatnonzero(strip.any(axis=0))
    if len(occupied) < strip.shape[1] // 2:
        raise RuntimeError("The fixed near camera has lost its moss against bare stone.")
    row = strip[:, occupied].argmax(axis=0) + 0.5
    depth = row * (COURSE_DEPTH_MAX_M - COURSE_DEPTH_MIN_M) / height
    # A shifted or slanted straight cutoff also fails on this 14 cm of one stone.
    trend = np.polyval(np.polyfit(occupied, depth, 1), occupied)
    p10, p90 = np.percentile(depth - trend, [10, 90])
    spread = float(p90 - p10)
    if spread < 0.002:
        raise RuntimeError("The course moss in the near camera ends in a straight line.")
    if course_mask[0].any() or course_mask[-1].any():
        raise RuntimeError("Course growth reaches the edge of its coverage atlas.")
    return round(spread, 6)


def thin_course_fringe(mask, seed):
    """Break sparse growth into small flecks within 5.5 mm of a seated edge."""
    height, width = mask.shape
    dx, dy = 4.5 / width, (COURSE_DEPTH_MAX_M - COURSE_DEPTH_MIN_M) / height
    rows, columns = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    if not len(rows):
        return
    margin_x, margin_y = math.ceil(0.006 / dx), math.ceil(0.006 / dy)
    rows = slice(max(0, rows[0] - margin_y), min(height, rows[-1] + margin_y + 1))
    columns = slice(max(0, columns[0] - margin_x), min(width, columns[-1] + margin_x + 1))
    seated = mask[rows, columns]
    rng = np.random.default_rng(seed)

    def noise(pitch):
        u = np.arange(columns.start, columns.stop) * (dx / pitch)
        v = np.arange(rows.start, rows.stop) * (dy / pitch)
        i, j = u.astype(int), v.astype(int)
        values = rng.random((j[-1] + 2, i[-1] + 2), dtype=np.float32)
        j = j[:, None]
        fu, fv = u - i, (v - j[:, 0])[:, None]
        lower = values[j, i] * (1 - fu) + values[j, i + 1] * fu
        upper = values[j + 1, i] * (1 - fu) + values[j + 1, i + 1] * fu
        return lower * (1 - fv) + upper * fv

    def interior(radius):
        core = seated.copy()
        for i in range(8):
            angle = i * math.tau / 8
            shift = round(radius * math.sin(angle) / dy), round(radius * math.cos(angle) / dx)
            core &= np.roll(seated, shift, axis=(0, 1))
        return core

    flecks = 0.65 * noise(0.0036) + 0.35 * noise(0.0017)
    keep = (interior(0.0055) | (interior(0.0035) & (flecks > 0.25))
            | (interior(0.0016) & (flecks > 0.43)) | (flecks > 0.60))
    seated &= keep


def opaque_course_at(mask, point):
    u, v = coverage_uv(point, True)
    x, y = int(u * mask.shape[1]), int(v * mask.shape[0])
    # Check a full output texel on each side of the anchor for linear sampling.
    border = SUPERSAMPLING
    return (border <= x < mask.shape[1] - border and border <= y < mask.shape[0] - border
            and mask[y - border:y + border + 1, x - border:x + border + 1].all())


def rasterize(mask, points, top):
    height, width = mask.shape
    a, b, c = [(u * width, v * height) for u, v in
               (coverage_uv(point, top) for point in points)]
    lo_x = max(0, math.floor(min(a[0], b[0], c[0])))
    hi_x = min(width, math.ceil(max(a[0], b[0], c[0])))
    lo_y = max(0, math.floor(min(a[1], b[1], c[1])))
    hi_y = min(height, math.ceil(max(a[1], b[1], c[1])))
    if lo_x >= hi_x or lo_y >= hi_y:
        return
    x = np.arange(lo_x, hi_x) + 0.5
    y = (np.arange(lo_y, hi_y) + 0.5)[:, None]

    def edge(first, second):
        return (second[0] - first[0]) * (y - first[1]) - (second[1] - first[1]) * (x - first[0])

    ab, bc, ca = edge(a, b), edge(b, c), edge(c, a)
    inside = ((ab >= 0) & (bc >= 0) & (ca >= 0)) | ((ab <= 0) & (bc <= 0) & (ca <= 0))
    mask[lo_y:hi_y, lo_x:hi_x] |= inside


def png_chunk(name, data):
    return (struct.pack(">I", len(data)) + name + data
            + struct.pack(">I", zlib.crc32(name + data)))


def colony_density(coverage, depth_m, seed):
    """Model local colony bodies and sparse pockets in one wall projection."""
    dx, dy = 4.5 / WIDTH, depth_m / HEIGHT
    occupied = coverage.astype(np.float32) / 255

    # Nearby seated growth thickens the mat. Small islands, internal voids,
    # bevel boundaries and the lobed fringe inherit their local support.
    support = occupied.copy()
    for radius in (0.007, 0.017, 0.033):
        for direction in range(8):
            angle = direction * math.tau / 8
            shift = round(radius * math.sin(angle) / dy), round(radius * math.cos(angle) / dx)
            support += np.roll(occupied, shift, axis=(0, 1))
    support /= 25

    # A continuous, wall-owned tissue field. The same slow flow bends both
    # the branching growth and its smaller leaves. There is no tile phase.
    rng = np.random.default_rng(seed)
    x = (np.arange(WIDTH, dtype=np.float32) + 0.5) * dx
    y = (np.arange(HEIGHT, dtype=np.float32) + 0.5)[:, None] * dy

    def field(u, v, pitch_x, pitch_y, angle):
        along, across = math.cos(angle), math.sin(angle)
        u, v = (along * u + across * v) / pitch_x, (along * v - across * u) / pitch_y
        i, j = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
        fu, fv = u - i, v - j
        i -= i.min()
        j -= j.min()
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        grid = rng.uniform(-1, 1, (j.max() + 2, i.max() + 2)).astype(np.float32)
        lower = grid[j, i] + (grid[j, i + 1] - grid[j, i]) * fu
        upper = grid[j + 1, i] + (grid[j + 1, i + 1] - grid[j + 1, i]) * fu
        return (lower + (upper - lower) * fv).astype(np.float32)

    u = x + 0.024 * field(x, y, 0.080, 0.062, 0.41)
    v = y + 0.024 * field(x, y, 0.075, 0.068, -0.78)
    growth = field(u, v, 0.076, 0.041, 0.24)
    branch = field(u, v, 0.036, 0.022, -0.73)
    shoots = field(u + 0.008 * branch, v + 0.007 * growth, 0.018, 0.010, 0.65)
    leaves = field(u, v, 0.009, 0.007, -0.48)

    # Narrow ridges link lobes across the mat. Leaves and gaps sharpen the
    # ridges where the colony has enough local support to carry their detail.
    ridge = 1 - np.clip(np.abs(branch + 0.42 * growth + 0.36 * shoots), 0, 1)
    tissue = 0.21 * growth + 0.17 * branch + 0.18 * (2 * ridge**3 - 1)
    tissue += 0.26 * shoots + 0.14 * leaves
    density = np.clip(0.23 + 0.42 * support + (0.64 + 0.36 * support) * tissue, 0.04, 1)
    # Premultiply so linear sampling and mip filtering preserve the conditional density.
    return np.rint(coverage * density).astype(np.uint8)


def write_coverage(path, masks, seed):
    atlas = np.zeros((HEIGHT, WIDTH, 4), dtype=np.uint8)
    for channel, (mask, depth) in enumerate(zip(
        masks, (2.7, COURSE_DEPTH_MAX_M - COURSE_DEPTH_MIN_M), strict=True,
    )):
        samples = mask.reshape(HEIGHT, SUPERSAMPLING, WIDTH, SUPERSAMPLING)
        coverage = atlas[:, :, channel]
        coverage[:] = np.rint(255 * samples.mean(axis=(1, 3))).astype(np.uint8)
        atlas[:, :, channel + 2] = colony_density(coverage, depth, seed * 401 + channel)
    if atlas[[0, -1], :, :].any() or atlas[:, [0, -1], :].any():
        raise RuntimeError("Coverage must have a zero texel border for clamp sampling.")
    header = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 6, 0, 0, 0)
    rows = b"".join(b"\0" + row.tobytes() for row in atlas)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", header)
                     + png_chunk(b"IDAT", zlib.compress(rows, 9)) + png_chunk(b"IEND", b""))
    return [int(np.count_nonzero(atlas[:, :, i])) for i in range(2)]


def stone_scan_uv(points):
    """Unwrap the front, bevels, and receding surfaces of one ashlar."""
    unique = sorted(set(points))
    front = min(y for _, y, _ in unique)
    mid = (min(z for _, _, z in unique) + max(z for _, _, z in unique)) * 0.5
    bevels = {}
    for side in (-1, 1):
        profile = [(y, z) for _, y, z in unique if side * (z - mid) > 0]
        inset = min(y for y, _ in profile if y > front)
        front_z = [z for y, z in profile if y == front]
        inset_z = [z for y, z in profile if y == inset]
        rise = abs(math.fsum(inset_z) / len(inset_z) - math.fsum(front_z) / len(front_z))
        depth = inset - front
        # Preserve the original face height, then use the bevel's arc length.
        extension = math.hypot(depth, rise) - rise
        bevels[side] = (depth, extension / depth)

    for x, y, z in points:
        side = 1 if z > mid else -1
        depth, bevel_scale = bevels[side]
        inward = y - front
        wrap = min(inward, depth) * bevel_scale + max(0, inward - depth)
        # Blender exports V as 1 - V. Removing the integer repeat is unnecessary.
        yield x / SCAN_TILE_M, (z + side * wrap) / SCAN_TILE_M


def export_wall(fixture, walls, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)

    def material(name, color, roughness):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Roughness"].default_value = roughness
        return mat

    stone = material("Stone", (1, 1, 1), 0.92)
    tree = stone.node_tree
    pigment = tree.nodes.new("ShaderNodeVertexColor")
    pigment.layer_name = "Surface pigment"
    shader = tree.nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = 0.92
    tree.links.new(pigment.outputs["Color"], shader.inputs["Base Color"])
    vertices = []
    pigments = bytearray()
    scan_uv = []
    for _, _, points, colors in fixture.streams(walls):
        vertices.extend(points)
        pigments.extend(colors)
        scan_uv.extend(stone_scan_uv(points))
    stone_obj = fixture.make_object("Stone", vertices, pigments, stone)
    uv_layer = stone_obj.data.uv_layers.new(name="Moss scan")
    uv_layer.uv.foreach_set("vector", [value for uv in scan_uv for value in uv])
    fixture.mortar()
    mortar = material("Mortar", (0.075, 0.056, 0.037), 0.97)
    earth = material("Earth", (0.055, 0.047, 0.036), 0.95)
    for obj in bpy.context.scene.objects:
        if obj.name.startswith("Recessed lime mortar"):
            obj.data.materials[0] = mortar
        elif obj.name == "Foreground earth":
            obj.data.materials[0] = earth
    bpy.ops.export_scene.gltf(filepath=str(output), export_format="GLB",
                              export_texcoords=True, export_yup=True,
                              export_all_vertex_colors=False,
                              export_cameras=False, export_lights=False)
    glb = output.read_bytes()
    json_size = struct.unpack_from("<I", glb, 12)[0]
    document = json.loads(glb[20:20 + json_size])
    stone_mesh = next(mesh for mesh in document["meshes"] if mesh["name"] == "Stone")
    primitives = [primitive for mesh in document["meshes"] for primitive in mesh["primitives"]]
    stone_primitive, = stone_mesh["primitives"]
    total_triangles = sum(document["accessors"][primitive["indices"]]["count"] // 3
                          for primitive in primitives)
    if (not {"COLOR_0", "TEXCOORD_0"} <= stone_primitive["attributes"].keys()
            or document["accessors"][stone_primitive["indices"]]["count"] != len(vertices)
            or total_triangles != len(vertices) // 3 + 50):
        raise RuntimeError("Expected original wall triangles, ashlar pigment, and ashlar scan UVs.")
    return len(vertices) // 3, total_triangles


def sparse_tufts(fixture, candidates, host_index, raycast):
    rng = random.Random(fixture.SEED * 293 + 17)
    rng.shuffle(candidates)
    tufts = []
    rectangles = (fixture.OPENING, fixture.RESERVED)
    for hit in candidates:
        x, y, z = hit.point
        if -y < 0.041 or hit.normal[2] < 0.67:
            continue
        if any(fixture.inside(x, z, area, TUFT_RADIUS_M) for area in rectangles):
            continue
        position = godot(hit.point)
        if any(math.dist(position, tuft["position"]) < TUFT_SPACING_M for tuft in tufts):
            continue
        independent = raycast((x, y, fixture.COURSE_RAY_START_M), (0, 0, -1),
                              host_index.get((math.floor(x * 10), math.floor(y * 10)), ()),
                              fixture.COURSE_RAY_REACH_M)
        if (independent is None or hit.host_id != independent.host_id
                or math.dist(hit.point, independent.point) > 1e-6):
            raise RuntimeError("Tuft anchor does not coincide with the selected host surface.")
        tufts.append({"position": [round(value, 7) for value in position],
                      "normal": [round(value, 7) for value in godot(hit.normal)],
                      "scale": round(rng.uniform(0.70, 1.10), 4)})
    return sorted(tufts, key=lambda tuft: tuft["position"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "generated")
    parser.add_argument("--via-root", type=Path, default=Path(__file__).resolve().parents[3])
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    example = Path(__file__).resolve().parents[1]
    root = args.via_root.resolve()
    sys.path[:0] = [str(example), str(root / "lib")]
    import moss_wall as fixture
    from mesh import Mesh, add, cross, dot, mul, stone, sub, unit
    from vegetation.growth import Triangle, raycast

    class CoverageOnly:
        """Keep the canonical growth traversal and random sequence without storing its mesh."""

        def face(self, points, pigment):
            pass

    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    walls = fixture.host_mesh(Mesh, stone)
    masks = tuple(np.zeros((HEIGHT * SUPERSAMPLING, WIDTH * SUPERSAMPLING), dtype=np.bool_)
                  for _ in range(2))
    candidates = []

    def sample(top, points, hit):
        for left, right, low, high in (fixture.OPENING, fixture.RESERVED):
            xs, _, zs = zip(*points)
            if min(xs) < right and max(xs) > left and min(zs) < high and max(zs) > low:
                raise RuntimeError("Coverage overlaps an excluded region.")
        if top and any(not 0 < v < 1 for _, v in (coverage_uv(point, top) for point in points)):
            raise RuntimeError("Seated course coverage exceeds the padded projection.")
        rasterize(masks[top], points, top)
        if top:
            candidates.append(hit)

    _, checks = fixture.grow(walls, CoverageOnly, Triangle, raycast, add, sub, cross, mul,
                             unit, dot, refined_margin=True, seated_sample=sample)
    names = ["wall.glb", "coverage.png", "tufts.json"]
    thin_course_fringe(masks[1], fixture.SEED * 389)
    near_margin_spread_m = verify_course_margin(masks[1])
    coverage_pixels = write_coverage(output / names[1], masks, fixture.SEED)
    wall_triangles, total_triangles = export_wall(fixture, walls, output / names[0])
    host_index = fixture.receiving_index(walls, Triangle, cross, sub)[1]
    tuft_candidates = [hit for hit in candidates if opaque_course_at(masks[1], hit.point)]
    tufts = sparse_tufts(fixture, tuft_candidates, host_index, raycast)
    if not all(coverage_pixels) or not 0 < len(tufts) <= 90:
        raise RuntimeError(f"Expected both coverage channels and sparse tufts, got {coverage_pixels}, {len(tufts)}.")
    (output / names[2]).write_text(json.dumps(tufts, separators=(",", ":")) + "\n", encoding="utf-8")
    receipts = {
        "seed": fixture.SEED,
        "frame": "Godot metres (x, source_z, -source_y)",
        "opening_xy_m": fixture.OPENING,
        "reserved_xy_m": fixture.RESERVED,
        "ashlar_triangles": wall_triangles,
        "stone_mortar_and_earth_triangles": total_triangles,
        "moss_base_triangles": 0,
        "scan_tile_m": SCAN_TILE_M,
        "coverage_source_triangles": [checks["front_triangles"], checks["course_triangles"]],
        "coverage_channels": {
            "r": "front occupancy",
            "g": "course occupancy",
            "b": "front density weighted by front occupancy",
            "a": "course density weighted by course occupancy",
        },
        "nonzero_coverage_texels": coverage_pixels,
        "near_margin_spread_m": near_margin_spread_m,
        "coverage_course_depth_m": [COURSE_DEPTH_MIN_M, COURSE_DEPTH_MAX_M],
        "tuft_instances": len(tufts),
        "tuft_exclusion_radius_m": TUFT_RADIUS_M,
        "wall_geometry_sha256": hashlib.sha256(
            b"".join(positions.tobytes() for positions, _, _ in walls.streams.values())
        ).hexdigest(),
        "files": {name: {"bytes": (output / name).stat().st_size,
                         "sha256": hashlib.sha256((output / name).read_bytes()).hexdigest()}
                  for name in names},
    }
    (output / "receipt.json").write_text(
        json.dumps(receipts, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(receipts, sort_keys=True))


if __name__ == "__main__":
    main()
