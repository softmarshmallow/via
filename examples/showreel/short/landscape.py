"""Render Sunspire or Highwater from a glTF export and the compiled Via fields."""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


def sea(build, valley, city):
    """Use the compiled water depth to place the shallows along the shore."""
    meta = json.loads((build / "manifest.json").read_text())
    height, level = (np.load(build / meta["fields"][k]["file"]) for k in ("height", "water"))
    ny, nx = height.shape
    frame = meta["frame"]
    x, y, *_ = frame["extent"]
    step = frame["resolution"]
    surface = float(level[height < level].max())
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=nx - 1, y_subdivisions=ny - 1, size=1)
    plane = bpy.context.object
    width, depth = (nx - 1) * step, (ny - 1) * step
    plane.scale = (width, depth, 1)
    plane.location = (x + width / 2, y + depth / 2, surface)
    mesh = plane.data
    field = mesh.attributes.new(name="depth", type="FLOAT", domain="POINT")
    field.data.foreach_set("value", (level - height).ravel())
    water = bpy.data.materials.new("Bay")
    mesh.materials.append(water)
    # Continue the deep-water shader beyond the edge of the compiled grid.
    bpy.ops.mesh.primitive_plane_add(size=12000 if city else 3000, location=(0, 0, surface - 0.025))
    sea_floor = bpy.context.object.data
    sea_floor.attributes.new(name="depth", type="FLOAT", domain="POINT")
    for pt in sea_floor.attributes["depth"].data:
        pt.value = 5
    sea_floor.materials.append(water)
    nodes = water.node_tree.nodes
    link = water.node_tree.links.new
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["IOR"].default_value = 1.333
    pos = nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (0.25, 1.11, 1)
    link(pos, stretch.inputs[0])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.26
    noise.inputs["Detail"].default_value = 2
    link(stretch.outputs[0], noise.inputs[0])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.38
    bump.inputs["Distance"].default_value = 0.18
    link(noise.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], bsdf.inputs["Normal"])
    attr = nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "depth"
    shade = nodes.new("ShaderNodeMath")
    shade.operation = "MULTIPLY_ADD"
    shade.inputs[1].default_value = 0.068 if city else 0.13 if valley else 0.147
    link(attr.outputs["Fac"], shade.inputs[0])
    detail = nodes.new("ShaderNodeMath")
    detail.operation = "MULTIPLY"
    detail.inputs[1].default_value = 0.36
    link(noise.outputs[0], detail.inputs[0])
    link(detail.outputs[0], shade.inputs[2])
    ramp = nodes.new("ShaderNodeValToRGB")
    stops = ramp.color_ramp.elements
    stops[0].color = (0.92, 0.99, 1.0, 1)
    stops[1].color = (0.002, 0.075, 0.16, 1)
    stops.new(0.31).color = (0.82, 0.96, 0.9, 1)
    stops.new(0.42).color = (0.065, 0.62, 0.52, 1)
    stops.new(0.80).color = (0.017, 0.29, 0.34, 1)
    link(shade.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], bsdf.inputs["Base Color"])


def setup(build, samples, valley, *, city=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(build.with_suffix(".glb").resolve()))
    for obj in bpy.context.scene.objects:
        if obj.name.startswith("tide.top"):
            obj.hide_render = True
    scene = bpy.context.scene
    sea(build, valley, city)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.sample_clamp_indirect = 3
    scene.render.use_persistent_data = True
    if sys.platform == "darwin":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.refresh_devices()
        if any(d.type == "METAL" for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == "METAL"
            scene.cycles.device = "GPU"
    scene.world = bpy.data.worlds.new("Sky")
    sky = scene.world.node_tree.nodes["Background"]
    sky.inputs[0].default_value = (0.32, 0.64, 1, 1)
    sky.inputs[1].default_value = 0.54
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.rotation_euler = Vector((0.98, 0.48, -0.73)).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 6.2
    sun.data.angle = math.radians(4)
    sun.data.color = (1, 0.79, 0.53)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.27
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    scene.camera = cam
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 0.065
    return scene


def air(scene):
    # Match clear blue skylight in shadow, with warm light grazing the opposite bank.
    sun = next(o for o in scene.objects if o.type == "LIGHT")
    sun.rotation_euler = Vector((0.92, -0.30, -0.54)).to_track_quat("-Z", "Y").to_euler()
    sun.data.color = (1, 0.71, 0.39)
    sun.data.energy = 8.7
    scene.camera.data.dof.use_dof = False
    scene.camera.data.clip_end = 4000
    tree = scene.world.node_tree
    sky = tree.nodes["Background"]
    sky.inputs[1].default_value = 0.47
    ray = tree.nodes.new("ShaderNodeLightPath")
    direction = tree.nodes.new("ShaderNodeTexCoord")
    angle = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(direction.outputs["Generated"], angle.inputs[0])
    gradient = tree.nodes.new("ShaderNodeValToRGB")
    edge = gradient.color_ramp.elements
    edge[0].color = (2.7, 2.45, 2.04, 1)
    edge[1].color = (0.25, 0.65, 1.18, 1)
    edge[1].position = 0.43
    tree.links.new(angle.outputs["Z"], gradient.inputs[0])
    blend = tree.nodes.new("ShaderNodeMixRGB")
    blend.inputs[1].default_value = (0.42, 0.72, 1.0, 1)
    tree.links.new(ray.outputs["Is Camera Ray"], blend.inputs[0])
    tree.links.new(gradient.outputs[0], blend.inputs[2])
    tree.links.new(blend.outputs[0], sky.inputs[0])
    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        nodes = mat.node_tree.nodes
        link = mat.node_tree.links.new
        output = next((n for n in nodes if n.type == "OUTPUT_MATERIAL"), None)
        if output is None or not output.inputs[0].links:
            continue
        old = output.inputs[0].links[0].from_socket
        fog = nodes.new("ShaderNodeMixShader")
        view = nodes.new("ShaderNodeCameraData")
        amount = nodes.new("ShaderNodeMapRange")
        amount.inputs[1].default_value = 15
        amount.inputs[2].default_value = 1830
        link(view.outputs["View Distance"], amount.inputs[0])
        color = nodes.new("ShaderNodeEmission")
        color.inputs[0].default_value = (0.38, 0.57, 0.83, 1)
        link(amount.outputs[0], fog.inputs[0])
        link(old, fog.inputs[1])
        link(color.outputs[0], fog.inputs[2])
        link(fog.outputs[0], output.inputs[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--valley", action="store_true", help="Use the Highwater camera and light")
    parser.add_argument("--still", action="store_true", help="Lock the camera for comparing builds")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.out.mkdir(parents=True, exist_ok=True)
    scene = setup(args.build, args.samples, args.valley)
    cam = scene.camera
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.width * 9 // 16
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    if args.valley:
        air(scene)
    for i in range(1 if args.still else 96):
        t = i / 95
        t -= 0.074 * math.sin(math.tau * t)
        if args.valley and args.still:
            eye, aim, lens = (16, -47, 46), (-8, 133, 52), 29
        elif args.valley:
            eye = (13 - 27 * t, -48 + 92 * t, 51 - 39 * t)
            aim = (-5 - 16 * t, 133 + 25 * t, 54 - 27 * t)
            lens = 29 + 2 * t
        elif args.still:
            eye, aim, lens = (-69, -140, 88), (-22, 0, 9), 40
        else:
            eye = (-69 + 46 * t, -115 + 42 * t, 71 - 21 * t)
            aim = (-12 + 23 * t, -1, 9.5 + 8 * t)
            lens = 38 + 2 * t
        cam.location = eye
        look = Vector(aim) - Vector(eye)
        cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.data.dof.focus_distance = look.length
        scene.render.filepath = str(args.out.resolve() / f"{i:04d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
