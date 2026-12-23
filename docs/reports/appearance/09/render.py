"""Render the standalone glTFs with Blender 5.3. Run with -- ROOT OUTPUT."""

from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def rail(path, height):
    # The glTF importer maps +Y up to +Z up and +Z out to -Y out.
    bpy.ops.import_scene.gltf(filepath=str(path))
    objects = list(bpy.context.selected_objects)
    for obj in objects:
        if obj.parent is None:
            obj.location.z += height - .021
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ Vector(p) for obj in objects if obj.type == "MESH" for p in obj.bound_box]
    for extent, expected in [(min, (0, 0, height - .021)), (max, (.252, .018, height + .021))]:
        if (Vector(map(extent, zip(*points))) - Vector(expected)).length > 1e-6:
            raise ValueError(f"Unexpected size or axes in {path}")


def sun(direction, strength, spread):
    bpy.ops.object.light_add(type="SUN")
    lamp = bpy.context.object
    lamp.rotation_euler = (-Vector(direction)).to_track_quat("-Z", "Y").to_euler()
    lamp.data.energy = strength
    lamp.data.angle = radians(spread)


def caption(camera, font, line, xy, size, colour):
    # Camera-facing ink is separate from the rails and casts no shadows.
    bpy.ops.object.text_add()
    text = bpy.context.object
    text.parent = camera
    text.location = (*xy, -.1)
    text.visible_shadow = text.visible_diffuse = text.visible_glossy = False
    text.data.font = font
    text.data.body = line
    text.data.size = size
    text.data.align_y = "CENTER"
    material = bpy.data.materials.new("Ink")
    graph = material.node_tree
    ink = graph.nodes.new("ShaderNodeEmission")
    ink.inputs[0].default_value = (*colour, 1)
    graph.links.new(ink.outputs[0], graph.nodes["Material Output"].inputs[0])
    text.data.materials.append(material)


def plate(root, path, rows, detail=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.dither_intensity = 0
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = (1220, 968) if detail else (1640, 1230)
    scene.world = bpy.data.worlds.new("Fill")
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.29, .29, .29, 1)
    sun((-.36, -1, .58), 2.05, 30)
    sun((1, -.23, .4), 1.4, 49)
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, .018, 0), rotation=(radians(90), 0, 0))
    paper = bpy.data.materials.new("Paper")
    paper.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.86, .83, .77, 1)
    bpy.context.object.data.materials.append(paper)

    bpy.ops.object.camera_add()
    scene.camera = cam = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.clip_start = .001
    cam.data.ortho_scale = .158 if detail else .320
    target = Vector((.217 if detail else .106, .009, -.003))
    direction = Vector((1.9, -1, .08) if detail else (.23, -1, .095)).normalized()
    cam.location = target + direction
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    font = bpy.data.fonts.load(str(Path(bpy.utils.resource_path("LOCAL")) / "datafiles/fonts/Inter.woff2"))
    step = .058
    for i, (name, edit, label) in enumerate(rows):
        z = ((len(rows) - 1) / 2 - i) * step
        rail(root / name / "rail.gltf", z)
        x = .036 if detail else -.148
        z -= target.z
        size = .005 if detail else .0076
        caption(cam, font, edit, (x, z + size * .55), size * .70, (.26, .088, .042))
        caption(cam, font, label, (x, z - size * .57), size, (.026, .046, .047))
    for image in bpy.data.images:
        if image.source == "FILE" and (not Path(bpy.path.abspath(image.filepath)).is_file() or not image.size[0]):
            raise ValueError(f"Image did not load {image.filepath}")
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


root, output = [Path(s).resolve() for s in sys.argv[sys.argv.index("--") + 1:]]
output.mkdir(parents=True, exist_ok=True)
plate(root, output / "rails.png", [
    ("start", "01   START", "Teal coat"),
    ("paint", "02   PAINT", "Red coat"),
    ("wood", "03   WOOD", "Pale ash"),
    ("damage", "04   MASKS", "New marks"),
])
plate(root, output / "ends.png", [
    ("damage", "04   CUT END", "Original"),
    ("end", "05   CUT END", "Replacement"),
], detail=True)
