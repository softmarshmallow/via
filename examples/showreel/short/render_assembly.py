"""Render a silent 24 fps assembly shot of Via's exported stone garden.

Run Blender with --background --factory-startup --python-exit-code 1
--python render_assembly.py -- stone-garden.glb frames.
"""

import argparse
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


def points(obj):
    v = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
    obj.data.vertices.foreach_get("co", v.ravel())
    return v


def components(obj, vertices):
    """Trace disconnected solids across glTF's split vertex normals."""
    triangles = np.empty((len(obj.data.polygons), 3), dtype=np.int32)
    obj.data.loops.foreach_get("vertex_index", triangles.ravel())
    _, ids = np.unique(vertices, axis=0, return_inverse=True)
    ids = ids.ravel()
    labels = np.arange(ids.max() + 1)
    edges = ids[triangles]
    while True:
        old = labels.copy()
        parents = labels[edges].min(axis=1)
        np.minimum.at(labels, edges, parents[:, None])
        labels = labels[labels]
        if np.array_equal(labels, old):
            break
    _, index = np.unique(labels[ids], return_inverse=True)
    index = index.ravel()
    lows = np.full((index.max() + 1, 3), np.inf)
    highs = -lows.copy()
    np.minimum.at(lows, index, vertices)
    np.maximum.at(highs, index, vertices)
    return index, lows, highs


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def wave(x, z):
    # A shallow gradient keeps both shoulders of each arch ahead of its apex.
    return 12.7 * z + 2.55 * (x + 1.79) - 2.1


class Assembly:
    """Order the baked solids. The reveal is independent of compiler execution."""

    def __init__(self):
        meshes = {
            o.name.partition(".")[0]: o for o in bpy.data.objects if o.type == "MESH" and o.data.polygons
        }
        self.cloister = meshes["cloister"]
        self.grove = meshes["grove"]
        self.insert = meshes["insert"]
        self.seat = meshes["window_insert"]
        self.stones = points(self.cloister)
        self.plants = points(self.grove)
        self.parts, low, high = components(self.cloister, self.stones)
        self.sizes = high - low
        self.pivots = (low + high) / 2
        self.pivots[:, 2] = low[:, 2]
        x, _, z = self.pivots.T
        self.when = wave(x, z)
        # Leave the foundations in place. The long recessed mortar cores
        # are continuous behind entire arches and only appear after closure.
        self.when[z < 0.28] = -4
        self.cores = self.sizes.max(axis=1) > 0.86
        self.when[self.cores] = wave(high[self.cores, 0], high[self.cores, 2]) + 1
        self.arrival = wave(-1.79, 3.6) + 1.0
        self.finished = self.when.max() + 2.0
        self.duration = self.finished * 1.6
        print(f"Assembly of {len(low)} solids.")
        self.prepare_ivy()
        self.complete = False

    def prepare_ivy(self):
        # Four creepers along the face of the main wall share the grove mesh.
        groups, low, high = components(self.grove, self.plants)
        center = (low + high) / 2
        x, y, z = center.T
        ivy = (x > -4.55) & (x < 2.96) & (y > 1.14) & (y < 1.88) & (z > 0.20) & (z < 4.0)
        stems = ivy & (high[:, 2] - low[:, 2] > 1.35)
        if stems.sum() != 4:
            raise ValueError("Expected four ivy stems in the exported garden.")
        self.leaves = ivy[groups] & ~stems[groups]
        self.roots = center[groups[self.leaves]].astype(np.float32)
        self.leaf_times = wave(self.roots[:, 0], self.roots[:, 2]) + 14
        self.stems = []
        for stem in np.flatnonzero(stems):
            indices = np.flatnonzero(groups == stem)
            start = wave(x[stem], 0) + 10
            self.stems.append((indices, start))

    def grow(self, t):
        if t >= self.finished:
            return self.plants
        current = self.plants.copy()
        for indices, start in self.stems:
            ceiling = max(0, (t - start) / 12.7)
            current[indices, 2] = np.minimum(self.plants[indices, 2], ceiling)
        progress = smooth((t - self.leaf_times) / 4.5)[:, None]
        current[self.leaves] = self.roots + progress * (current[self.leaves] - self.roots)
        return current

    def lay(self, t):
        if t >= self.finished:
            return self.stones
        progress = smooth((t - self.when) / 1.85)
        progress[self.cores] = (t > self.when[self.cores]).astype(float)
        current = self.stones.copy()
        # Degenerate triangles are invisible. Leave the vertex and face
        # order intact so the finish restores the exact exported geometry.
        current[progress[self.parts] == 0] = 0.0
        moving = (progress > 0) & (progress < 1)
        mask = moving[self.parts]
        ids = self.parts[mask]
        amount = 1.0 - progress[ids]
        scale = amount[:, None] * (0.09, 0.09, 0.85)
        current[mask] -= (current[mask] - self.pivots[ids]) * scale
        current[mask, 2] -= 0.022 * amount
        return current

    def place(self, frame, count):
        t = self.duration * (frame - 1) / (count - 1)
        if self.complete and t >= self.finished:
            return
        self.complete = t >= self.finished
        for model, xyz in ((self.cloister, self.lay(t)), (self.grove, self.grow(t))):
            model.data.vertices.foreach_set("co", xyz.ravel())
            model.data.update()
        height = float(smooth((t - self.arrival) / 5.2))
        self.seat.hide_render = self.insert.hide_render = height == 0
        self.insert.scale = (height, height, height)


def configure_cycles(scene, samples):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1
    scene.cycles.sample_clamp_indirect = 3
    scene.render.use_persistent_data = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if sys.platform == "darwin":
        prefs.compute_device_type = "METAL"
        prefs.refresh_devices()
        if any(d.type == "METAL" for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == "METAL"
            scene.cycles.device = "GPU"
            scene.cycles.denoising_use_gpu = True


def lighting(scene):
    scene.world = bpy.data.worlds.new("Sky")
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.36, 0.685, 1.0, 1.0)
    background.inputs["Strength"].default_value = 0.55
    bearing, elevation = math.radians(125), math.radians(41)
    to_sun = Vector(
        (
            math.sin(bearing) * math.cos(elevation),
            math.cos(bearing) * math.cos(elevation),
            math.sin(elevation),
        )
    )
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 7.4
    sun.data.angle = math.radians(5.5)
    sun.data.color = (1.0, 0.76, 0.405)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.48


def track_camera(scene, count):
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    scene.camera = camera
    camera.data.lens = 38.0
    camera.data.dof.use_dof = True
    camera.data.dof.aperture_fstop = 0.27
    camera.data.dof.aperture_blades = 8
    for frame in range(-1, count + 3):
        t = (frame - 1) / (count - 1)
        t -= 0.034 * math.sin(math.tau * t)
        angle = math.radians(27 - 37 * t)
        reach = 14.35 - 4.8 * t
        eye = Vector((reach * math.sin(angle), -reach * math.cos(angle), 8.35 - 6.1 * t))
        height = 1.20 + 1.1 * float(smooth((t - 0.075) / 0.52)) + 0.31 * t
        target = Vector((-0.08 - 0.27 * t, 1.0 + 0.8 * t, height))
        camera.location = eye
        camera.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
        camera.data.dof.focus_distance = (target - eye).length + 0.5 * (1 - t)
        camera.keyframe_insert("location", frame=frame)
        camera.keyframe_insert("rotation_euler", frame=frame)
        camera.data.dof.keyframe_insert("focus_distance", frame=frame)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--frames", type=int, default=96)
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--preview", nargs="+", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.frames < 2 or args.samples < 1 or args.width <= 0 or args.width % 16:
        parser.error("Use at least two frames, positive samples and a width divisible by 16.")
    if args.preview and any(not 1 <= f <= args.frames for f in args.preview):
        parser.error("Preview frame numbers must lie within the shot.")
    args.output.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
    scene = bpy.context.scene
    configure_cycles(scene, args.samples)
    lighting(scene)
    track_camera(scene, args.frames)
    assembly = Assembly()
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.width * 9 // 16
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.38
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 16
    for frame in args.preview or range(1, args.frames + 1):
        scene.frame_set(frame)
        assembly.place(frame, args.frames)
        scene.render.filepath = str(args.output.resolve() / f"{frame:04d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
