"""Compare four delivered glTFs and the actual preview. Blender 5.3 -- MODELS OUTPUT."""

from math import radians
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector


def setup(width, height, fill, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 3
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.dither_intensity = 0
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.world = bpy.data.worlds.new("Fill")
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (*fill, 1)
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.data.type = "ORTHO"
    scene.camera.data.clip_start = .001
    return scene


def shot(path, output):
    """Match the lighting and angle of the full-length views in 10."""
    scene = setup(1104, 240, (.29, .29, .29), 24)
    scene.cycles.use_denoising = True
    for direction, power, spread in [((-.36, -1, .58), 2.05, 30), ((1, -.23, .4), 1.4, 49)]:
        bpy.ops.object.light_add(type="SUN")
        lamp = bpy.context.object
        lamp.rotation_euler = (-Vector(direction)).to_track_quat("-Z", "Y").to_euler()
        lamp.data.energy = power
        lamp.data.angle = radians(spread)
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, .01801, 0), rotation=(radians(90), 0, 0))
    paper = bpy.data.materials.new("Paper")
    paper.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.86, .83, .77, 1)
    bpy.context.object.data.materials.append(paper)

    if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str(path)):
        raise ValueError(f"Could not load {path}")
    for image in bpy.data.images:
        if image.source == "FILE" and (not Path(bpy.path.abspath(image.filepath)).is_file() or not image.size[0]):
            raise ValueError(f"Image did not load {image.filepath}")
    direction = Vector((.165, -1, .09)).normalized()
    scene.camera.location = Vector((.126, 0, .020)) + direction
    scene.camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.ortho_scale = .274
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)


def caption(font, y, line, size, accent):
    bpy.ops.object.text_add(location=(40, -y, 0))
    text = bpy.context.object.data
    text.font = font
    text.body = line
    text.size = size
    text.align_y = "CENTER"
    material = bpy.data.materials.new("Ink")
    graph = material.node_tree
    node = graph.nodes.new("ShaderNodeEmission")
    node.inputs[0].default_value = (.26, .088, .042, 1) if accent else (.026, .046, .047, 1)
    graph.links.new(node.outputs[0], graph.nodes["Material Output"].inputs[0])
    bpy.context.object.data.materials.append(material)


def comparison(models, scratch, output):
    rows = [
        ("original", "close", "Walnut", "Original scratch", "Earlier complete pair"),
        ("missing", None, "Ash · Same name", "Incomplete preview", "Close and distant held"),
        ("far-only", "far", "Ash · Fallback", "Distant copy only", "Close, pair and scene held"),
        ("remap", "close", "Ash · Remap", "Scratch moved 128 mm", "Both copies ready"),
        ("removed", "close", "Ash · Removal", "Scratch removed", "Both copies ready"),
    ]
    views = []
    for name, copy, *_ in rows:
        if copy is None:
            views.append(models / name / "preview.png")
        else:
            view = scratch / f"{name}.png"
            shot(models / name / "current" / copy / "rail.gltf", view)
            views.append(view)

    scene = setup(1560, 1360, (.91, .89, .85), 8)
    scene.render.compositor_device = "CPU"
    scene.cycles.use_denoising = False
    scene.cycles.pixel_filter_type = "BOX"
    scene.camera.location = (780, -680, 10)
    scene.camera.data.ortho_scale = 1560
    font = bpy.data.fonts.load(str(Path(bpy.utils.resource_path("LOCAL")) / "datafiles/fonts/Inter.woff2"))
    # Place the preview and renders at their native sizes on the caption sheet.
    tree = bpy.data.node_groups.new("Plate", "CompositorNodeTree")
    scene.compositor_effects.new("Plate").node_group = tree
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layer = tree.nodes.new("CompositorNodeRLayers")
    for i, ((_, _, label, title, status), view) in enumerate(zip(rows, views)):
        y = 160 + 260 * i
        caption(font, y-48, label.upper(), 28, True)
        caption(font, y, title, 41, False)
        caption(font, y+46, status, 30, False)
        photo = tree.nodes.new("CompositorNodeImage")
        photo.image = bpy.data.images.load(str(view))
        shift = tree.nodes.new("CompositorNodeTranslate")
        shift.inputs["X"].default_value = 188
        shift.inputs["Y"].default_value = 680 - y
        tree.links.new(photo.outputs["Image"], shift.inputs["Image"])
        over = tree.nodes.new("CompositorNodeAlphaOver")
        tree.links.new(layer.outputs["Image"], over.inputs["Background"])
        tree.links.new(shift.outputs["Image"], over.inputs["Foreground"])
        layer = over
    tree.links.new(layer.outputs["Image"], tree.nodes.new("NodeGroupOutput").inputs["Image"])
    scene.render.filepath = str(output / "comparison.png")
    bpy.ops.render.render(write_still=True)


models, output = [Path(s).resolve() for s in sys.argv[sys.argv.index("--") + 1:]]
output.mkdir(parents=True, exist_ok=True)
with TemporaryDirectory() as folder:
    comparison(models, Path(folder), output)
