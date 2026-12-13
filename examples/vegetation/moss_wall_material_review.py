"""Compare scanned moss materials with the existing Via wall fixture."""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy

VARIANTS = ("procedural", "scan-color", "scan-color-normal")
VIEWS = ("play", "near")
NEAR_LOCATION = (-0.938, -0.307, 0.975)
NEAR_TARGET = (-0.857, -0.018, 0.865)


def file_digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def geometry_digest(mesh):
    digest = hashlib.sha256()
    for positions, _, _ in mesh.streams.values():
        digest.update(positions.tobytes())
    return digest.hexdigest()


def matrix_values(matrix):
    return [list(row) for row in matrix]


def build_scene(fixture, size, samples, *, refined_margin=False):
    from mesh import Mesh, add, cross, dot, mul, stone, sub, unit
    from vegetation.growth import Triangle, raycast

    bpy.ops.wm.read_factory_settings(use_empty=True)
    wall = fixture.host_mesh(Mesh, stone)
    sandstone, patina = fixture.sandstone()
    patina.default_value = 0
    for name, _, vertices, colors in fixture.streams(wall):
        fixture.make_object(name, vertices, colors, sandstone)
    fixture.mortar()
    fixture.backdrop()
    growth_options = {"refined_margin": True} if refined_margin else {}
    moss, checks = fixture.grow(
        wall, Mesh, Triangle, raycast, add, sub, cross, mul, unit, dot, **growth_options
    )
    if not checks["front_triangles"] or not checks["course_triangles"]:
        raise RuntimeError(
            "Expected seated moss on the wall face and projecting course."
        )
    tissue = fixture.moss_material(tips=False)
    shoots = fixture.moss_material(tips=True)
    tissue_objects = []
    for name, _, vertices, colors in fixture.streams(moss):
        is_shoot = name == "Moss tips"
        obj = fixture.make_object(name, vertices, colors, shoots if is_shoot else tissue)
        if not is_shoot:
            tissue_objects.append(obj)
    scene = fixture.setup_render(size, samples)
    return scene, tissue, tissue_objects, wall, moss, checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--via-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--material-root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--size", nargs=2, type=int, default=(1440, 1050))
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--variant", action="append", choices=VARIANTS)
    parser.add_argument("--view", action="append", choices=VIEWS)
    parser.add_argument("--refined-margin", action="store_true")
    parser.add_argument("--tile-m", type=float)
    parser.add_argument("--material-options", type=json.loads, default={})
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if min(args.size) <= 0 or args.samples <= 0:
        parser.error("Resolution and samples must be positive.")
    if args.tile_m is not None and (not math.isfinite(args.tile_m) or args.tile_m <= 0):
        parser.error("Texture tile size must be positive and finite.")
    if not isinstance(args.material_options, dict):
        parser.error("Material options must be a JSON object.")

    material_options = {}
    if args.refined_margin:
        material_options.update(color_influence=0.6, normal_strength=0.65)
    material_options.update(args.material_options)
    variants = args.variant or VARIANTS
    views = args.view or VIEWS
    via = args.via_root.resolve()
    sys.path[:0] = [
        str(via / "lib"),
        str(via / "examples" / "vegetation"),
        str(args.material_root.resolve()),
    ]
    import moss_wall as fixture

    scene, tissue, objects, wall, moss, checks = build_scene(
        fixture, args.size, args.samples, refined_margin=args.refined_margin
    )
    materials = {"procedural": tissue}
    if any(variant != "procedural" for variant in variants):
        import moss_wall_material as scan

        tile_m = args.tile_m if args.tile_m is not None else scan.TILE_METRES

        for obj in objects:
            scan.apply_moss_uv(obj, tile_m=tile_m)
        for variant in variants:
            if variant != "procedural":
                materials[variant] = scan.scanned_moss_material(
                    fixture, use_normal=variant == "scan-color-normal", **material_options
                )

    sun = bpy.data.objects["Raking daylight"]
    background = scene.world.node_tree.nodes["Background"]
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    camera = scene.camera
    bpy.context.view_layer.update()
    receipt = {
        "fixture_sha256": file_digest(Path(fixture.__file__)),
        "review_script_sha256": file_digest(Path(__file__)),
        "seed": fixture.SEED,
        "renderer": f"Blender {bpy.app.version_string} Cycles",
        "resolution": args.size,
        "samples": scene.cycles.samples,
        "denoising": scene.cycles.use_denoising,
        "max_bounces": scene.cycles.max_bounces,
        "light": {
            "position_m": list(sun.location),
            "transform": matrix_values(sun.matrix_world),
            "sun_energy": sun.data.energy,
            "sun_angle_degrees": math.degrees(sun.data.angle),
            "sun_color": list(sun.data.color),
            "world_strength": background.inputs["Strength"].default_value,
            "world_color": list(background.inputs["Color"].default_value),
            "exposure": scene.view_settings.exposure,
            "view_transform": scene.view_settings.view_transform,
        },
        "patina_amount": 0,
        "moss_visible": True,
        "opening_xz_m": fixture.OPENING,
        "reserved_xz_m": fixture.RESERVED,
        "moss_geometry": checks,
        "wall_geometry_sha256": geometry_digest(wall),
        "moss_geometry_sha256": geometry_digest(moss),
        "views": {},
    }
    if args.refined_margin:
        receipt["growth_candidate"] = "feather-margin"
    if any(variant != "procedural" for variant in variants):
        receipt["tile_m"] = tile_m
        receipt["material_options"] = material_options
        receipt["material_source_sha256"] = file_digest(Path(scan.__file__))
        receipt["textures_sha256"] = {
            Path(image.filepath).name: file_digest(Path(bpy.path.abspath(image.filepath)))
            for image in sorted(bpy.data.images, key=lambda img: img.filepath)
            if image.source == "FILE" and image.filepath
        }
    for view in views:
        location, target = (
            (fixture.CAMERA, fixture.TARGET) if view == "play" else (NEAR_LOCATION, NEAR_TARGET)
        )
        camera.location = location
        fixture.aim(camera, target)
        bpy.context.view_layer.update()
        view_record = {
            "camera": {
                "location_m": location,
                "target_m": target,
                "transform": matrix_values(camera.matrix_world),
                "lens_mm": camera.data.lens,
                "horizontal_fov_degrees": math.degrees(camera.data.angle_x),
                "clip_start_m": camera.data.clip_start,
            },
            "images": {},
        }
        receipt["views"][view] = view_record
        for variant in variants:
            for obj in objects:
                obj.data.materials[0] = materials[variant]
            image = out / f"{view}-{variant}.png"
            scene.render.filepath = str(image)
            bpy.ops.render.render(write_still=True)
            view_record["images"][variant] = {"file": image.name, "sha256": file_digest(image)}
            (out / "wall-material-receipt.json").write_text(
                json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
            )


if __name__ == "__main__":
    main()
