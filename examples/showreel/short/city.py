"""Film the compiled Breakwater waterfront, crossing, avenue and skyline."""

import argparse
import math
from itertools import product
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "breakwater"), str(HERE.parents[1] / "sunspire")]
import landscape
import towers
import midtown
import avenues
import causeway


def city(scene):
    def palette(colours):
        # The importer stores linear GLB colours in an sRGB byte attribute.
        # The round trip can shift each channel by one byte.
        return {
            tuple(round(255 * c) + d for c, d in zip(rgb, delta))
            for rgb in colours
            for delta in product((-1, 0, 1), repeat=3)
        }

    glass = palette([*towers.GLASS, *midtown.GLASS, avenues.GLASS, avenues.SKY])
    shop_glass = palette([midtown.REEF, midtown.SKY])
    lamps = palette([*towers.LIGHTS, midtown.HONEY, avenues.LENS])
    cars = set(avenues.PAINTS)
    street = {"road", "stop", "bridge", "junction", "block", "light"}
    for name in {*towers.TOWERS, *midtown.MIDTOWN, *cars, *street}:
        mesh = bpy.data.meshes.get(name)
        if not mesh or not mesh.color_attributes:
            continue
        luminous = (
            palette(avenues.SIGNAL_LIGHTS)
            if name == "junction"
            else palette([avenues.BRAKE]) | lamps
            if name in cars
            else lamps
        )
        colours = mesh.color_attributes[0]
        values = np.empty(len(colours.data) * 4, dtype=np.float32)
        colours.data.foreach_get("color", values)
        colours_rgb = np.rint(values.reshape(-1, 4)[:, :3] * 255).astype(int)
        mat = mesh.materials[0]
        link = mat.node_tree.links.new
        new = mat.node_tree.nodes.new
        shader = mat.node_tree.nodes.get("Principled BSDF")
        if shader is None:
            continue
        masks = {}
        for group, channel, slot, strength in [
            (glass, "glass", "Metallic", 0.73),
            (
                luminous,
                "lit",
                "Emission Strength",
                7.5 if name == "junction" else 3 if name in cars or name == "light" else 0.98,
            ),
        ]:
            field = mesh.attributes.new(name=channel, type="FLOAT", domain=colours.domain)
            weights = np.array(
                [strength if tuple(row) in group else 0 for row in colours_rgb], dtype=np.float32
            )
            field.data.foreach_set("value", weights)
            value = new("ShaderNodeAttribute")
            value.attribute_name = channel
            masks[channel] = value.outputs["Fac"]
            link(masks[channel], shader.inputs[slot])
        if name in midtown.MIDTOWN:
            # Light only the display panes on the ground floor.
            storefront = mesh.attributes.new(name="storefront", type="FLOAT", domain=colours.domain)
            panes = np.array([tuple(row) in shop_glass for row in colours_rgb], dtype=np.float32)
            storefront.data.foreach_set("value", panes)
            display = new("ShaderNodeAttribute")
            display.attribute_name = "storefront"
            xyz = new("ShaderNodeSeparateXYZ")
            link(new("ShaderNodeNewGeometry").outputs["Position"], xyz.inputs[0])
            floor = new("ShaderNodeMath")
            floor.operation = "LESS_THAN"
            floor.inputs[1].default_value = 3.08
            link(xyz.outputs["Z"], floor.inputs[0])
            spill = new("ShaderNodeMath")
            spill.operation = "MULTIPLY_ADD"
            link(floor.outputs[0], spill.inputs[0])
            link(display.outputs["Fac"], spill.inputs[1])
            link(masks["lit"], spill.inputs[2])
            link(spill.outputs[0], shader.inputs["Emission Strength"])
        shader.inputs["Emission Color"].default_value = (3.1, 1.37, 0.38, 1)
        shader.inputs["Roughness"].default_value = (
            0.29 if name in cars else 0.52 if name in street else 0.19
        )
        socket = shader.inputs["Base Color"]
        source = socket.links[0].from_socket
        if name == "junction" or name in cars:
            link(source, shader.inputs["Emission Color"])
        pos = new("ShaderNodeNewGeometry").outputs["Position"]
        noise = new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 0.16 if name in street else 0.072
        noise.inputs["Detail"].default_value = 6
        noise.inputs["Roughness"].default_value = 0.72
        link(pos, noise.inputs[0])
        variation = new("ShaderNodeMapRange")
        variation.inputs[1].default_value = 0.32
        variation.inputs[2].default_value = 0.68
        variation.inputs[3].default_value = 0.22 if name in street else 0.45
        variation.inputs[4].default_value = 0.98
        link(noise.outputs["Fac"], variation.inputs[0])
        tint = new("ShaderNodeMixRGB")
        tint.blend_type = "MULTIPLY"
        tint.inputs[0].default_value = 1.0
        link(source, tint.inputs[1])
        link(variation.outputs[0], tint.inputs[2])
        link(tint.outputs[0], socket)
        if name in street:
            grain = new("ShaderNodeTexNoise")
            grain.inputs["Scale"].default_value = 9.0
            grain.inputs["Detail"].default_value = 3
            link(pos, grain.inputs[0])
            bump = new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.45
            bump.inputs["Distance"].default_value = 0.013
            link(grain.outputs[0], bump.inputs["Height"])
            link(bump.outputs[0], shader.inputs["Normal"])
    # Break up the bare sand and folded hills with the same grazing light.
    ground = bpy.data.materials["ground_painted"]
    new = ground.node_tree.nodes.new
    link = ground.node_tree.links.new
    socket = ground.node_tree.nodes.get("Principled BSDF").inputs["Base Color"]
    source = socket.links[0].from_socket
    sand = new("ShaderNodeTexNoise")
    sand.inputs["Scale"].default_value = 0.054
    sand.inputs["Detail"].default_value = 7
    sand.inputs["Roughness"].default_value = 0.74
    link(new("ShaderNodeNewGeometry").outputs["Position"], sand.inputs[0])
    weather = new("ShaderNodeValToRGB")
    weather.color_ramp.elements[0].position = 0.30
    weather.color_ramp.elements[0].color = (0.24, 0.18, 0.16, 1)
    weather.color_ramp.elements[1].position = 0.71
    link(sand.outputs["Fac"], weather.inputs[0])
    patina = new("ShaderNodeMixRGB")
    patina.blend_type = "MULTIPLY"
    patina.inputs[0].default_value = 0.78
    link(source, patina.inputs[1])
    link(weather.outputs[0], patina.inputs[2])
    link(patina.outputs[0], socket)
    landscape.air(scene)
    scene.camera.data.clip_end = 9200
    sun = next(o for o in scene.objects if o.type == "LIGHT")
    sun.rotation_euler = Vector((0.93, 0.27, -0.172)).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 7.2
    sun.data.angle = math.radians(1.1)
    sun.data.color = (1.0, 0.403, 0.161)
    scene.view_settings.exposure = 0.18
    tree = scene.world.node_tree
    sky = tree.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(9.8)
    sky.sun_rotation = math.radians(108)
    sky.air_density = 1.1
    sky.aerosol_density = 1.1
    sky.ozone_density = 1.45
    tree.links.new(sky.outputs[0], tree.nodes["Background"].inputs[0])
    tree.nodes["Background"].inputs[1].default_value = 0.145
    for mat in bpy.data.materials:
        if mat.node_tree:
            for node in mat.node_tree.nodes:
                if node.type == "MAP_RANGE" and node.inputs[2].default_value > 1000:
                    node.inputs[2].default_value = 6100
                elif node.type == "EMISSION":
                    node.inputs[0].default_value = (0.37, 0.385, 0.50, 1)


def cars(scene):
    """Cache roots of the exported GLB instances, all in Blender's Z-up frame."""
    for obj in scene.objects:
        data = obj.get("via")
        if not data or data.get("asset") not in avenues.PAINTS:
            continue
        x, y, z = obj.location
        if abs(z - 18) < 0.01:
            if y > -330:
                lane, s = -x, causeway.BEND + y + 330
            elif x < -440:
                lane, s = y + 770, x + 1800
            else:
                a = math.atan2(x + 440, -330 - y)
                lane = 440 - math.hypot(x + 440, y + 330)
                s = causeway.WEST + 440 * a
            if 60 < s < causeway.LENGTH - 60:
                yield obj, s, lane, True
        elif data["face"] in (0, 180000) and abs(x) < 1090:
            yield obj, x, 1 if data["face"] == 0 else -1, False


def drive(vehicles, t):
    """Animate the through lanes during an east-west green light."""
    for obj, start, lane, raised in vehicles:
        if raised:
            s = start + (46 if lane < 0 else -46) * t
            obj.location = causeway.at(s, lane)
            heading = min(math.pi / 2, max(0, (s - causeway.WEST) / causeway.RADIUS))
            obj.rotation_mode = "XYZ"
            obj.rotation_euler.z = heading + (math.pi if lane > 0 else 0)
        else:
            obj.location.x = start + 19 * t * lane


# Each take lasts two seconds. The camera keeps moving through each cut.
def view(shot, t):
    if shot == 0:
        return (
            (-347 + 141 * t, -638 + 46 * t, 78 + 61 * t),
            (165 - 29 * t, 310 - 35 * t, 79 - 12 * t),
            43 - 2 * t,
        )
    if shot == 1:
        return ((-3 + 6 * t, -379 + 81 * t, 24 + 6 * t), (45, 207, 112), 28 - 3 * t)
    if shot == 2:
        return ((204.6, 146 + 12 * t, 2.9), (198, 418, 83 - 7 * t), 19.8)
    return ((-74 + 44 * t, 3 + 114 * t, 52 + 15 * t), (131, 459, 107 - 6 * t), 30 - 4 * t)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--width", type=int, default=1344)
    parser.add_argument("--samples", type=int, default=13)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--still", action="store_true", help="Preview the start of each shot")
    modes.add_argument("--overview", action="store_true", help="Take a fixed skyline comparison")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.out.mkdir(parents=True, exist_ok=True)
    scene = landscape.setup(args.build, args.samples, False, city=True)
    city(scene)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.fps = 24
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.width * 9 // 16
    scene.render.resolution_percentage = 100
    cam = scene.camera
    traffic = list(cars(scene))
    if not traffic:
        raise RuntimeError("No traffic found in the city export")
    print(f"Animating {len(traffic)} vehicles", flush=True)
    frames = [0, 48, 96, 144] if args.still else range(192)
    for i in [0] if args.overview else frames:
        shot, frame = divmod(i, 48)
        t = frame / 47
        drive(traffic, t)
        eye, aim, lens = view(shot, t)
        if args.overview:
            eye, aim, lens = (-390, -1190, 205), (-54, 295, 73), 43
        cam.location = eye
        cam.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        scene.render.filepath = str(args.out.resolve() / f"{i:04d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
