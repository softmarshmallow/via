"""Render the native sand sea height grid in Blender with a uniform sand material."""

import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import mesh_object, setup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("height", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    height = np.load(args.height)
    if height.shape != (1537, 1537) or not np.isfinite(height).all():
        raise ValueError("Expected a finite 2304 m sand sea at 1.5 m spacing")
    scene = setup(8)
    y, x = np.indices(height.shape, dtype="f") * 1.5
    points = np.stack((x, y, height), axis=-1).reshape(-1, 3)
    n = height.shape[1]
    cells = np.arange(height.size, dtype="i").reshape(height.shape)[:-1, :-1]
    offsets = np.array([0, 1, n + 1, 0, n + 1, n], dtype="i")
    faces = (cells.reshape(-1, 1) + offsets).reshape(-1, 3)
    obj, _, shader = mesh_object("Sand sea", points, faces)
    obj.data.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    shader.inputs["Base Color"].default_value = (0.78, 0.325, 0.098, 1)
    sun = next(obj for obj in scene.objects if obj.type == "LIGHT")
    sun.rotation_euler = (0, np.deg2rad(-74), 0)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.32
    camera = scene.camera
    camera.location = (1370, 1, 182)
    camera.rotation_euler = tuple(np.deg2rad((75.5, 0, -1)))
    camera.data.angle = np.deg2rad(54)
    camera.data.clip_end = 4000
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 960
    scene.render.filepath = str(args.output.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
