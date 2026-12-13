"""Two matte location studies in Blender, using the exchange checked by Godot."""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def setup(exchange, width, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 0.5
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * 0.57)
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Daylight")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (0.66, 0.79, 1.0, 1)
    sky.inputs["Strength"].default_value = 0.28
    survey = exchange["survey"]
    de, dn = survey["heading"]

    def local(point):
        e, n, z = point
        dx, dy = e - survey["mouth"][0], n - survey["mouth"][1]
        return (dx * dn - dy * de, dx * de + dy * dn, z - survey["floor_z"])

    for name, data in exchange["meshes"].items():
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([local(v) for v in data["vertices"]], [], data["triangles"])
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        key = name.lower()
        surface = bpy.data.materials.new(name)
        surface.use_nodes = True
        nodes = surface.node_tree.nodes
        shader = nodes.get("Principled BSDF")
        rgba = data.get("albedo") or (0.33, 0.31, 0.28, 1)
        shader.inputs["Roughness"].default_value = 0.94
        shader.inputs["Base Color"].default_value = rgba
        if data.get("colors"):
            attribute = mesh.color_attributes.new(
                name="Limestone", type="FLOAT_COLOR", domain="POINT"
            )
            attribute.data.foreach_set(
                "color", [v for row in data["colors"] for v in (*row, 1)]
            )
            vertex = nodes.new("ShaderNodeVertexColor")
            vertex.layer_name = attribute.name
            mix = nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1
            mix.inputs[1].default_value = rgba
            surface.node_tree.links.new(vertex.outputs["Color"], mix.inputs[2])
            surface.node_tree.links.new(mix.outputs[0], shader.inputs["Base Color"])
        obj.data.materials.append(surface)
        if any(
            s in key
            for s in (
                "shaft",
                "vault",
                "throat",
                "closure",
                "flowstone",
                "drapery",
                "runnel",
                "pier",
                "fluted",
                "ceiling",
                "buttress",
                "bed",
                "calcite",
                "rimstone",
                "fan",
                "plinth",
            )
        ):
            mesh.set_sharp_from_angle(angle=0.84)
            for face in mesh.polygons:
                face.use_smooth = True

    def lamp(name, kind, pos, target, energy, color, size):
        light = bpy.data.lights.new(name, kind)
        light.energy = energy
        light.color = color
        if kind == "SUN":
            light.angle = size
        else:
            light.shape = "DISK"
            light.size = size
        obj = bpy.data.objects.new(name, light)
        scene.collection.objects.link(obj)
        obj.location = pos
        obj.rotation_euler = (
            (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        )

    aperture = (-3.7, 25.55, 13.2)
    landing = (0.8, 30.2, 0.05)
    lamp(
        "Shaft sunlight",
        "SUN",
        (-4.5, 26.0, 22.0),
        (1.5, 28.0, 0.0),
        4.2,
        (0.82, 0.91, 1.0),
        0.052,
    )
    lamp(
        "Aperture skylight",
        "AREA",
        aperture,
        landing,
        1000,
        (0.95, 0.97, 1.0),
        1.4,
    )
    lamp(
        "Beach skylight",
        "AREA",
        (0, -1, 2.1),
        (0, 12, 2.3),
        520,
        (0.73, 0.83, 0.97),
        3.0,
    )
    lamp(
        "Daylight returned from the east landing",
        "AREA",
        (1.5, 28.8, 1.7),
        (6.5, 27.5, 8.9),
        170,
        (1.0, 0.87, 0.72),
        5.0,
    )
    lamp(
        "Warm bounce onto exposed vault",
        "AREA",
        (2.1, 25.5, 2.1),
        (3.0, 26.7, 10.6),
        135,
        (1.0, 0.86, 0.73),
        5.0,
    )
    lamp(
        "Rim bounce into west shelf",
        "AREA",
        (4.4, 20.7, 7.4),
        (-4.6, 26.6, 3.4),
        115,
        (1.0, 0.92, 0.82),
        5.0,
    )
    lamp(
        "Cool spill into rear recess",
        "AREA",
        (1.5, 29.1, 8.8),
        (1.8, 38.0, 3.1),
        115,
        (0.72, 0.83, 0.96),
        5.0,
    )
    lamp(
        "Cool return on the west beds",
        "AREA",
        (0.0, 25.2, 9.9),
        (-5.5, 26.0, 3.1),
        100,
        (0.75, 0.85, 0.97),
        4.0,
    )
    shaft_haze(aperture, landing)
    camera_data = bpy.data.cameras.new("Cavern studies")
    cam = bpy.data.objects.new("Cavern studies", camera_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return scene, cam


def shaft_haze(aperture, landing):
    """Keep most scattering below the skylight and let it thin toward the floor."""
    top, bottom = Vector(aperture), Vector(landing)
    bpy.ops.mesh.primitive_cube_add(size=1, location=top.lerp(bottom, 0.5))
    air = bpy.context.object
    air.name = "Water droplets below the aperture"
    air.dimensions = (6.0, 6.0, (top - bottom).length)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    air.rotation_euler = (top - bottom).to_track_quat("Z", "Y").to_euler()

    material = bpy.data.materials.new("Aperture haze")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.remove(nodes.get("Principled BSDF"))
    coordinates = nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    components = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coordinates, components.inputs[0])

    def math(operation, a, b):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        for socket, value in zip(node.inputs, (a, b), strict=False):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                links.new(value, socket)
        return node.outputs[0]

    # Measure the cross section in local XY, then taper it with height.
    xy = nodes.new("ShaderNodeVectorMath")
    xy.operation = "MULTIPLY"
    links.new(coordinates, xy.inputs[0])
    xy.inputs[1].default_value = (1, 1, 0)
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    links.new(xy.outputs["Vector"], distance.inputs[0])
    distance.inputs[1].default_value = (0.5, 0.5, 0)
    height = components.outputs["Z"]
    radius = math("SUBTRACT", 0.37, math("MULTIPLY", height, 0.275))

    def fade(value, start, end):
        node = nodes.new("ShaderNodeMapRange")
        node.interpolation_type = "SMOOTHSTEP"
        links.new(value, node.inputs["Value"])
        node.inputs["From Min"].default_value = start
        node.inputs["From Max"].default_value = end
        return node.outputs["Result"]

    radial_fraction = math("DIVIDE", distance.outputs["Value"], radius)
    edge = math("SUBTRACT", 1.0, fade(radial_fraction, 0.46, 1.0))
    base = fade(height, 0.0, 0.12)
    crown = math("SUBTRACT", 1.0, fade(height, 0.965, 1.0))
    density = math("ADD", 0.014, math("MULTIPLY", 0.105, math("POWER", height, 1.8)))
    wings = math("MULTIPLY", edge, math("MULTIPLY", base, crown))

    scatter = nodes.new("ShaderNodeVolumeScatter")
    scatter.inputs["Color"].default_value = (0.91, 0.95, 1.0, 1.0)
    scatter.inputs["Anisotropy"].default_value = 0.12
    links.new(math("MULTIPLY", density, wings), scatter.inputs["Density"])
    links.new(scatter.outputs[0], nodes.get("Material Output").inputs["Volume"])
    air.data.materials.append(material)


VIEWS = {
    "lower": ((0.65, 9.5, 1.69), (-1.6, 25.0, 6.1), 19),
    "upper": ((5.30, 28.5, 6.64), (-3.60, 25.9, 3.1), 21),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--width", type=int, default=1440)
    parser.add_argument("--samples", type=int, default=128)
    parser.add_argument("--views", nargs="+", choices=VIEWS, default=["lower", "upper"])
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.out.mkdir(parents=True, exist_ok=True)
    scene, cam = setup(json.loads(args.mesh.read_text()), args.width, args.samples)
    for view in args.views:
        pos, target, lens = VIEWS[view]
        cam.location = pos
        cam.rotation_euler = (
            (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        )
        cam.data.lens = lens
        scene.render.filepath = str((args.out / f"{view}.png").resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
