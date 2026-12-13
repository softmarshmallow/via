"""Optional Blender 5.3 review of native Via fields. All distances are metres."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

CASES = ("low", "high", "turned")
EYE_XY = (80, 190)
AIM_XY = (19, 111)
SHOULDER_XY = (132, 90)
SHOULDER_PITCH = 4  # Degrees below horizontal.
SHOULDER_YAW = 7  # Degrees west of north.
SHOULDER_LENS = 49
STEP = 0.5
WALK_X = (108, 116, 121, 136)
WALK_Y = 139
WALK_BEARING = 153  # Clockwise from north.
WALK_PITCH = 17  # Degrees below horizontal.
WALK_LENS = 22


def mesh_object(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set("co", points.astype("f").ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set("vertex_index", faces.astype("i").ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(0, faces.size, 3, dtype="i"))
    mesh.update(calc_edges=True)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mesh.materials.append(mat)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = 1
    shader.inputs["Specular IOR Level"].default_value = 0
    return obj, mat, shader


def sand_paint(world, shape):
    """Reassemble Via's chunk-local material channels on the post grid."""
    paint = np.zeros(shape, dtype=np.uint8)
    for chunk in json.loads((world / "manifest.json").read_text())["chunks"]:
        weights = chunk["weights"]["ground"]
        if "sand" in weights["materials"]:
            channels = np.load(world / weights["file"])
            x0, y0, x1, y1 = chunk["posts"]
            paint[y0 : y1 + 1, x0 : x1 + 1] = channels[
                weights["materials"].index("sand")
            ]
    return paint


def sample(field, x, y):
    """Interpolate on the same SW–NE diagonal used for the review mesh."""
    i, j = (x / STEP).astype(int), (y / STEP).astype(int)
    u, v = x / STEP - i, y / STEP - j
    return (
        field[j, i] * (1 - np.maximum(u, v))
        + field[j + 1, i + 1] * np.minimum(u, v)
        + field[j, i + 1] * np.maximum(u - v, 0)
        + field[j + 1, i] * np.maximum(v - u, 0)
    )


def surface(height, paint, sand, wind, *, coarse_only=False):
    """Resolve review-only ripple relief over the nearest visible sand."""

    def patch(x, y, z, weight, keep, normals):
        points = np.stack((x, y, z), axis=-1).reshape(-1, 3)
        n = x.shape[1]
        cells = np.arange(x.size).reshape(x.shape)[:-1, :-1]
        cells = cells[keep]
        faces = (cells.reshape(-1, 1) + [0, 1, n + 1, 0, n + 1, n]).reshape(-1, 3)
        obj, mat, shader = mesh_object("Via surface", points, faces)
        mesh = obj.data
        mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
        mesh.normals_split_custom_set_from_vertices(normals.reshape(-1, 3).tolist())
        gravel = np.array([0.26, 0.214, 0.18, 1])
        dune = np.array([0.78, 0.49, 0.245, 1])
        vertex_color(
            mesh, mat, shader, gravel + (dune - gravel) * weight.reshape(-1, 1) / 255
        )

        return obj

    width = 24
    x0, y0 = np.subtract(EYE_XY, width)
    y, x = np.indices(height.shape) * STEP
    # Keep large bedforms on their original triangulation. Refine only
    # cells whose four corners carry less than 25 cm of sand.
    near = (x >= x0) & (x < EYE_XY[0]) & (y >= y0) & (y < EYE_XY[1])
    maximum = np.maximum.reduce(
        [sand[:-1, :-1], sand[:-1, 1:], sand[1:, :-1], sand[1:, 1:]]
    )
    fine = near[:-1, :-1] & (maximum > 0.003) & (maximum < 0.25)
    # Reuse coarse-grid shading across mixed resolutions. Only ripple slopes
    # bend the interpolated normals inside a refined cell.
    dy, dx = np.gradient(height, STEP)
    normal = np.stack((-dx, -dy, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    if coarse_only:
        patch(x, y, height, paint, np.s_[:, :], normal)
        return
    patch(x, y, height, paint, ~fine, normal)
    survey = patch(x, y, height, paint, fine, normal)
    y, x = np.indices((width * 32 + 1,) * 2) / 32
    edge = np.minimum.reduce((x, y, width - x, width - y))
    x += x0
    y += y0
    # Round the unit vector so cardinal bearings have exactly zero crossflow.
    angle = np.deg2rad(wind)
    east, north = np.round([np.sin(angle), np.cos(angle)], 15)
    along, across = east * x + north * y, east * y - north * x
    depth = sample(sand, x, y)
    # A 25.5 cm period and 5 mm fundamental are review choices.
    phase = (
        2
        * np.pi
        * (
            along / 0.255
            + 0.23 * np.sin(across * 2.3 + along * 0.85)
            + 0.38 * np.sin(across * 0.85 - along * 1.3)
        )
    )
    runs = np.clip(
        0.66
        + 0.64 * np.sin(1.8 * along + 0.88 * across)
        + 0.35 * np.sin(across * 1.6 - along),
        0,
        1,
    )
    envelope = (
        np.clip(edge / 3, 0, 1)
        * np.clip((depth - 0.003) / 0.023, 0, 1)
        * np.clip((0.25 - depth) / 0.15, 0, 1)
    )
    # A common envelope must be zero on every transition to coarse cells.
    scale = np.zeros_like(sand)
    scale[1:-1, 1:-1] = fine[1:, 1:] & fine[:-1, 1:] & fine[1:, :-1] & fine[:-1, :-1]
    envelope *= sample(scale, x, y)
    relief = 0.005 * runs * envelope * (np.sin(phase) + 0.21 * np.sin(2 * phase))
    selected = fine[(y[:-1, :-1] / STEP).astype(int), (x[:-1, :-1] / STEP).astype(int)]
    refined = np.stack(
        [sample(axis, x, y) for axis in np.moveaxis(normal, 2, 0)], axis=-1
    )
    dy, dx = np.gradient(relief, 1 / 32)
    refined[:, :, 0] -= dx
    refined[:, :, 1] -= dy
    refined /= np.linalg.norm(refined, axis=-1, keepdims=True)
    detail = patch(
        x, y, sample(height, x, y) + relief, sample(paint, x, y), selected, refined
    )
    return survey, detail


def vertex_color(mesh, mat, shader, rgba):
    color = mesh.color_attributes.new("Ground", "FLOAT_COLOR", "POINT")
    color.data.foreach_set("color", rgba.astype("f").ravel())
    source = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    source.layer_name = color.name
    mat.node_tree.links.new(source.outputs["Color"], shader.inputs["Base Color"])


def pavement():
    """Scatter on fixed 4 m tiles. Keep coarse stones everywhere, and resolve
    finer grades inside a padded eye frustum as their projected size dwindles.
    """
    forward = np.subtract(AIM_XY, EYE_XY)
    forward = forward / np.linalg.norm(forward)
    y, x = np.indices((64, 64))
    centers = (np.column_stack((x.ravel(), y.ravel())) + 0.5) * 4
    delta = centers - EYE_XY
    depth = np.sum(delta * forward, axis=1)
    lateral = abs(np.sum(delta * [-forward[1], forward[0]], axis=1))
    seeds = np.random.default_rng(101)
    grid = np.moveaxis(np.indices((130, 130)), 0, 2) - 1
    patches = seeds.uniform([0, 0, 0.35, 0.15], [1, 1, 1.3, 0.95], (130, 130, 4))
    patches[:, :, :2] = 2 * (grid + patches[:, :, :2])
    # Seed, nominal radius, number of candidates per tile edge, and far limit.
    for seed, size, n, far in [
        (309, 0.078, 4, None),
        (310, 0.037, 25, 49),
        (311, 0.018, 82, 26),
        (312, 0.008, 158, 17),
    ]:
        rng = np.random.default_rng(seed)
        tiles = centers
        if far:
            tiles = centers[
                (depth > -4) & (depth < far + 4) & (lateral < 0.45 * depth + 5)
            ]
        y, x = np.indices((n, n))
        cell = np.column_stack((x.ravel(), y.ravel())) + 0.5
        jitter = rng.uniform(-0.39, 0.39, (len(tiles), n * n, 2))
        xy = (tiles[:, None, :] - 2 + (cell + jitter) * (4 / n)).reshape(-1, 2)
        # Neighbouring stones gather in loose, overlapping patches. Each
        # grade samples the same buried bed, independent of wind or supply.
        ij = (xy / 2).astype(int)
        density = np.full(len(xy), 0.12)
        # Look into neighbouring cells, too, so no boundary cuts a cluster.
        for dx in range(3):
            for dy in range(3):
                group = patches[ij[:, 0] + dx, ij[:, 1] + dy]
                d = xy - group[:, :2]
                density += group[:, 2] * np.exp(-np.sum(d * d, axis=1) / group[:, 3])
        keep = rng.random(len(xy)) < density
        radius = size * rng.uniform(0.55, 1.35, len(xy))
        if far:
            keep &= np.sum((xy - EYE_XY) * forward, axis=1) < far * rng.uniform(
                0.55, 1, len(xy)
            )
        yield xy[keep], radius[keep]


def clasts(gravel, *, coarse_only=False):
    """Common bed-anchored review geometry. Sand can bury any part of it."""
    rng = np.random.default_rng(2301)
    unit = bmesh.new()
    bmesh.ops.create_icosphere(unit, subdivisions=1, radius=1)
    unit.verts.index_update()
    vertices = np.array([v.co[:] for v in unit.verts])
    faces = np.array([[v.index for v in f.verts] for f in unit.faces])
    unit.free()
    objects = []
    for xy, radii in pavement():
        x, y = xy.T
        count = len(x)
        z = sample(gravel, x, y)
        shapes = vertices * rng.uniform(0.72, 1.2, (count, len(vertices), 1))
        shapes *= radii[:, None, None] * rng.uniform(
            [1, 0.55, 0.32], [1, 1, 0.60], (count, 1, 3)
        )
        angle = rng.uniform(0, 2 * np.pi, (count, 1))
        a, b = shapes[:, :, 0].copy(), shapes[:, :, 1].copy()
        shapes[:, :, 0] = a * np.cos(angle) - b * np.sin(angle)
        shapes[:, :, 1] = a * np.sin(angle) + b * np.cos(angle)
        z -= radii * rng.uniform(0.015, 0.15, count)
        points = np.stack((x, y, z), axis=1)[:, None, :] + shapes
        indices = faces + np.arange(count)[:, None, None] * len(vertices)
        obj, mat, shader = mesh_object(
            "Clasts", points.reshape(-1, 3), indices.reshape(-1, 3)
        )
        tones = np.array(
            [
                [0.16, 0.135, 0.11, 1],
                [0.36, 0.29, 0.215, 1],
                [0.47, 0.40, 0.32, 1],
                [0.63, 0.54, 0.43, 1],
            ]
        )
        rgb = tones[rng.integers(0, len(tones), count)]
        vertex_color(obj.data, mat, shader, np.repeat(rgb, len(vertices), axis=0))
        objects.append(obj)
        if coarse_only:
            break
    return objects


def setup(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (0.69, 0.81, 1, 1)
    sky.inputs["Strength"].default_value = 0.51
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.rotation_euler = Vector((1, 1, -0.39)).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 7
    sun.data.angle = 0.025
    sun.data.color = (1, 0.86, 0.67)
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 2
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.resolution_percentage = 100
    return scene


def render(
    scene, path, size, eye_z=None, *, shoulder_z=None, walk_eye=None, readback=True
):
    camera = scene.camera
    if walk_eye is not None:
        camera.location = walk_eye
        camera.data.type = "PERSP"
        camera.rotation_euler = tuple(np.deg2rad((90 - WALK_PITCH, 0, -WALK_BEARING)))
        camera.data.lens = WALK_LENS
        camera.data.sensor_width = 36
    elif shoulder_z is not None:
        camera.location = (*SHOULDER_XY, shoulder_z)
        camera.data.type = "PERSP"
        camera.rotation_euler = tuple(
            np.deg2rad((90 - SHOULDER_PITCH, 0, SHOULDER_YAW))
        )
        camera.data.lens = SHOULDER_LENS
        camera.data.sensor_width = 36
    elif eye_z is None:
        camera.location = (128, 128, 320)
        camera.rotation_euler = (0, 0, 0)
        camera.data.type = "ORTHO"
        camera.data.ortho_scale = 255
    else:
        camera.location = (*EYE_XY, eye_z)
        direction = Vector((*AIM_XY, eye_z + 0.5)) - camera.location
        camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        camera.data.type = "PERSP"
        camera.data.lens = 45
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    if not readback:
        return
    image = bpy.data.images.load(str(path))
    image.colorspace_settings.name = "Non-Color"
    pixels = np.empty(size[0] * size[1] * 4, dtype="f")
    image.pixels.foreach_get(pixels)
    return pixels.reshape(size[1], size[0], 4)


def walk(build, out, width, samples, *, movie=False):
    """Walk east at eye height on each delivered mesh, looking across the lee."""
    rows = []
    fps = 24
    stations = np.linspace(106, 136, 10 * fps) if movie else WALK_X
    for case in ("sharp", "low"):
        world = build / case
        height = np.load(world / "fields/height.npy")
        sand = np.load(world / "fields/sand.npy")
        scene = setup(samples)
        surface(height, sand_paint(world, height.shape), sand, 90, coarse_only=True)
        scene.render.use_persistent_data = movie
        frames = []
        for index, x in enumerate(stations):
            ground = float(sample(height, *np.asarray((x, WALK_Y))))
            name = f"{case}-{index:04d}" if movie else f"{case}-walk-{x}"
            pixels = render(
                scene,
                out / f"{name}.png",
                (width, width * 9 // 16),
                walk_eye=(x, WALK_Y, ground + 1.68),
                readback=not movie,
            )
            if not movie:
                frames.append(pixels)
        if movie:
            continue
        # Separate the matched views so adjacent skylines cannot read as a panorama.
        gutter = max(2, width // 160)
        divider = np.full((frames[0].shape[0], gutter, 4), 0.12, dtype="f")
        rows.append(
            np.hstack([np.hstack((frame, divider)) for frame in frames])[:, :-gutter]
        )
    if movie:
        # Stack sharp above low, matching the still sheet. Limit the sequence
        # explicitly in case this directory contains frames from a longer run.
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-framerate",
                str(fps),
                "-i",
                str(out / "sharp-%04d.png"),
                "-framerate",
                str(fps),
                "-i",
                str(out / "low-%04d.png"),
                "-filter_complex",
                "[0:v]pad=iw:ih+4:0:0:0x1f1f1f[top];[top][1:v]vstack,pad=ceil(iw/2)*2:ih",
                "-frames:v",
                str(len(stations)),
                "-c:v",
                "libx264",
                "-crf",
                "15",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(out / "walk.mp4"),
            ],
            check=True,
        )
        return
    # Blender stores the bottom scanline first. Keep sharp on top.
    separator = np.full((gutter, rows[0].shape[1], 4), 0.12, dtype="f")
    save_sheet(out / "walk-comparison.jpg", [np.vstack((rows[1], separator, rows[0]))])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--samples", type=int, default=12)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--walk-movie",
        action="store_true",
        help="Render only the 10 second crest walk and encode with FFmpeg",
    )
    mode.add_argument(
        "--walk-only", action="store_true", help="Only render the crest walk"
    )
    mode.add_argument(
        "--shoulder-only",
        action="store_true",
        help="Skip plan and ground-level renders",
    )
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if not args.shoulder_only:
        walk(args.build, out, args.width, args.samples, movie=args.walk_movie)
        if args.walk_only or args.walk_movie:
            return
    columns = []
    shoulders = []
    measurements = json.loads((args.build / "measurements.json").read_text())
    w = args.width
    sharp_height = np.load(args.build / "sharp" / "fields" / "height.npy")
    shoulder_z = float(sample(sharp_height, *np.asarray(SHOULDER_XY))) + 2.5
    for case in CASES:
        fields = args.build / case / "fields"
        height, sand, gravel = (
            np.load(fields / (key + ".npy")) for key in ("height", "sand", "gravel")
        )
        if case == CASES[0]:
            bed = gravel
        if not np.array_equal(gravel, bed) or height.shape != (513, 513):
            raise ValueError("Expected one common 256 m bed with 0.5 m spacing")
        i, j = (int(v / STEP) for v in EYE_XY)
        if sand[j, i] >= 1.68:
            raise ValueError(f"{case} buries the camera")
        ground = float(sample(height, *np.asarray(SHOULDER_XY)))
        if not shoulder_z > ground:
            raise ValueError(f"{case} buries the shoulder camera")
        scene = setup(args.samples)
        wind = measurements[case]["recipe"]["wind_to_deg"]
        patches = surface(
            height,
            sand_paint(fields.parent, height.shape),
            sand,
            wind,
            coarse_only=args.shoulder_only,
        )
        # Plan and shoulder views share the native grid and world-wide stones.
        _, *finer = clasts(bed, coarse_only=args.shoulder_only)
        if not args.shoulder_only:
            survey, detail = patches
            for obj in [detail, *finer]:
                obj.hide_render = True
        shoulders.append(
            render(
                scene,
                out / f"{case}-shoulder.png",
                (w, w * 9 // 16),
                shoulder_z=shoulder_z,
            )
        )
        if args.shoulder_only:
            continue
        top = render(scene, out / f"{case}-top.png", (w, w))
        survey.hide_render = True
        for obj in [detail, *finer]:
            obj.hide_render = False
        eye = render(
            scene, out / f"{case}-eye.png", (w, w * 9 // 16), float(bed[j, i]) + 1.68
        )
        columns.append(np.vstack((eye, top)))
    save_sheet(out / "shoulder-comparison.jpg", shoulders)
    if columns:
        save_sheet(out / "comparison.jpg", columns)


def save_sheet(path, columns):
    pixels = np.hstack(columns)
    sheet = bpy.data.images.new(
        "Comparison", pixels.shape[1], pixels.shape[0], alpha=False
    )
    sheet.colorspace_settings.name = "Non-Color"
    sheet.pixels.foreach_set(pixels.ravel())
    sheet.file_format = "JPEG"
    sheet.save(filepath=str(path), quality=95)


if __name__ == "__main__":
    main()
