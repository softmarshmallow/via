"""Render the stone garden from a Via glTF export in Blender."""

import argparse
import sys
from math import cos, radians, sin
from pathlib import Path

import bpy
from mathutils import Vector


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exported_glb", type=Path)
    parser.add_argument("preview_png", type=Path)
    parser.add_argument("--view", choices=("overview", "arch"), default="overview")
    script_args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args = parser.parse_args(script_args)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(args.exported_glb.resolve()))
    scene = bpy.context.scene

    scene.world = bpy.data.worlds.new("Sky")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.44, 0.64, 0.92, 1.0)
    background.inputs["Strength"].default_value = 0.51

    bearing, elevation = radians(127), radians(46)
    to_sun = Vector((sin(bearing) * cos(elevation), cos(bearing) * cos(elevation), sin(elevation)))
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 5.65
    sun.data.angle = radians(4.2)
    sun.data.color = (1.0, 0.83, 0.565)

    if args.view == "arch":
        eye = Vector((-1.54, -6.6, 4.48))
        target = Vector((-1.79, 1.78, 4.05))
        frame_width, focus_offset, fstop = 3.25, -0.05, 3.6
        width, height, samples = 1280, 755, 16
    else:
        eye = Vector((10, -29, 17))
        target = Vector((0, -0.12, 1.54))
        frame_width, focus_offset, fstop = 17.4, 1.8, 0.165
        width, height, samples = 1920, 1152, 40
    look = target - eye
    bpy.ops.object.camera_add(location=eye)
    camera = bpy.context.object
    scene.camera = camera
    camera.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 36.0 * look.length / frame_width
    camera.data.clip_end = 400
    camera.data.dof.use_dof = True
    camera.data.dof.focus_distance = look.length + focus_offset
    camera.data.dof.aperture_fstop = fstop
    camera.data.dof.aperture_blades = 8

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1
    scene.cycles.sample_clamp_indirect = 3
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.32
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(args.preview_png.resolve())
    scene.render.use_file_extension = True
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
