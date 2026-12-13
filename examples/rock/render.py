"""Optional Blender lighting for the rock fixture, with metre-scale surface detail."""

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def _node(material, kind, label, x, y):
    node = material.node_tree.nodes.new(kind)
    node.label = label
    node.location = (x, y)
    return node


def _stone_detail(material, terrain, ravine):
    use = material.node_tree
    shader = next((n for n in use.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if shader is None:
        return
    position = _node(material, "ShaderNodeNewGeometry", "World position in metres", -940, 100)

    scale = _node(material, "ShaderNodeVectorMath", "Stretched sediment", -730, 100)
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (1.8, 1.8, 3.5) if terrain else (1.24, 1.24, 10.5)
    use.links.new(position.outputs["Position"], scale.inputs[0])

    grain = _node(material, "ShaderNodeTexNoise", "Compound grains", -720, -260)
    grain.inputs["Scale"].default_value = 35 if terrain else 45
    grain.inputs["Detail"].default_value = 4
    grain.inputs["Roughness"].default_value = .75
    use.links.new(position.outputs["Position"], grain.inputs["Vector"])

    grit = _node(material, "ShaderNodeTexNoise", "Small pits", -470, -290)
    grit.inputs["Scale"].default_value = 112
    grit.inputs["Detail"].default_value = 2
    grit.inputs["Roughness"].default_value = .74
    use.links.new(position.outputs["Position"], grit.inputs["Vector"])

    bands = _node(material, "ShaderNodeTexNoise", "Uneven silty laminae", -510, 125)
    bands.inputs["Scale"].default_value = 2.15
    bands.inputs["Detail"].default_value = 4
    bands.inputs["Roughness"].default_value = .68
    use.links.new(scale.outputs["Vector"], bands.inputs["Vector"])

    spectrum = _node(material, "ShaderNodeValToRGB", "Mineral value", -260, 145)
    spectrum.color_ramp.elements[0].position = .20
    spectrum.color_ramp.elements[0].color = (.34, .32, .28, 1)
    spectrum.color_ramp.elements[1].position = .79
    spectrum.color_ramp.elements[1].color = (1.32, 1.28, 1.19, 1)
    shoulder = spectrum.color_ramp.elements.new(.56)
    shoulder.color = (.94, .90, .80, 1)
    use.links.new(bands.outputs["Fac"], spectrum.inputs[0])

    base = shader.inputs["Base Color"]
    source = base.links[0].from_socket if base.is_linked else None
    multiply = _node(material, "ShaderNodeMixRGB", "Mineral value × surveyed color", 6, 132)
    multiply.blend_type = "MULTIPLY"
    multiply.inputs[0].default_value = 1
    if source:
        use.links.new(source, multiply.inputs[1])
    else:
        multiply.inputs[1].default_value = base.default_value
    use.links.new(spectrum.outputs[0], multiply.inputs[2])
    pigment = multiply.outputs[0]
    if ravine:
        weather = _node(material, "ShaderNodeTexNoise", "Broad weathered patches", -241, 385)
        weather.inputs["Scale"].default_value = .44 if terrain else .68
        weather.inputs["Detail"].default_value = 5
        weather.inputs["Roughness"].default_value = .72
        use.links.new(position.outputs["Position"], weather.inputs["Vector"])
        patina = _node(material, "ShaderNodeValToRGB", "Dust and iron staining", 0, 401)
        patina.color_ramp.elements[0].position = .28
        patina.color_ramp.elements[0].color = (.64, .64, .58, 1)
        patina.color_ramp.elements[1].position = .72
        patina.color_ramp.elements[1].color = (1.30, 1.22, 1.02, 1)
        use.links.new(weather.outputs["Fac"], patina.inputs[0])
        coat = _node(material, "ShaderNodeMixRGB", "Patchy stone patina", 226, 207)
        coat.blend_type = "MULTIPLY"
        coat.inputs[0].default_value = 1
        use.links.new(pigment, coat.inputs[1])
        use.links.new(patina.outputs[0], coat.inputs[2])
        pigment = coat.outputs[0]
    use.links.new(pigment, base)

    bumps = _node(material, "ShaderNodeMixRGB", "Grain and pits", -222, -210)
    bumps.blend_type = "MIX"
    bumps.inputs[0].default_value = .36
    use.links.new(grain.outputs["Fac"], bumps.inputs[1])
    use.links.new(grit.outputs["Fac"], bumps.inputs[2])

    bump = _node(material, "ShaderNodeBump", "Grain relief in metres", 48, -195)
    bump.inputs["Strength"].default_value = .49 if terrain else .38
    bump.inputs["Distance"].default_value = .020 if terrain else .013
    use.links.new(bumps.outputs["Color"], bump.inputs["Height"])
    use.links.new(bump.outputs["Normal"], shader.inputs["Normal"])

    roughness = _node(material, "ShaderNodeMapRange", "Roughness variation", 40, -422)
    roughness.inputs["To Min"].default_value = .67
    roughness.inputs["To Max"].default_value = .97
    use.links.new(grain.outputs["Fac"], roughness.inputs["Value"])
    use.links.new(roughness.outputs["Result"], shader.inputs["Roughness"])


def _look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--view", choices=("overview", "foot", "along", "ravine", "ravine_detail", "ledges", "rockfall"),
                        default="overview")
    parser.add_argument("--size", nargs=2, type=int, default=(1440, 960))
    parser.add_argument("--samples", type=int, default=32)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(args.scene.resolve()))
    rockfall = args.view == "rockfall"
    natural = args.scene.stem.endswith("-natural") and not rockfall
    ravine = args.scene.stem.startswith("ravine-")
    if natural:
        for material in bpy.data.materials:
            if material.name.startswith(("terrain_", "clast_", "rock_")):
                _stone_detail(material, material.name.startswith("terrain_"), ravine)

    scene = bpy.context.scene
    if rockfall:
        matte = bpy.data.materials.new("Neutral matte")
        matte.use_nodes = True
        shader = matte.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (.42, .42, .42, 1)
        shader.inputs["Roughness"].default_value = 1
        shader.inputs["Specular IOR Level"].default_value = 0
        bpy.context.view_layer.material_override = matte
    scene.render.engine = "CYCLES"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5

    world = bpy.data.worlds.new("Clear late-afternoon sky")
    world.use_nodes = True
    scene.world = world
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (.44, .60, .82, 1)
    background.inputs["Strength"].default_value = .56 if natural else .53

    light = bpy.data.lights.new("Raking sunlight", "SUN")
    light.energy = 2.9 if natural else 2.25
    light.color = (1.0, .89, .75) if natural else (1.0, .89, .80)
    light.angle = .095
    sun = bpy.data.objects.new("Raking sunlight", light)
    scene.collection.objects.link(sun)
    sun.location = (-24, -16, 18) if not ravine else (-32, -18, 22)
    _look_at(sun, (0, 0, 0))

    camera_data = bpy.data.cameras.new("Review camera")
    camera = bpy.data.objects.new("Review camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera_data.clip_end = 500
    location, focus, lens = {
        "overview": ((18, -69, 38), (0, 2.9, 1.9), 34),
        "foot": ((6.5, -16.8, 1.58), (-.6, 0.3, 4.7), 24),
        "along": ((-31, -15.8, 2.06), (5.4, 2.7, 5.5), 23),
        "ravine": ((-3.0, -22.0, 2.7), (.7, 11.3, 3.9), 27),
        "ravine_detail": ((-3.6, -13.2, 1.75), (4.4, 8.9, 3.7), 25),
        "ledges": ((4.6, -5.3, 1.92), (11.7, 6.4, 3.7), 23),
        "rockfall": ((0, -34, 24), (0, .3, 3.4), 34),
    }[args.view]
    if rockfall:
        camera_data.type = "ORTHO"
        camera_data.ortho_scale = 36
        background.inputs["Color"].default_value = (.50, .50, .50, 1)
        light.energy = 2.4
        light.color = (1, 1, 1)
        sun.location = (-12, 36, 23)
        _look_at(sun, (0, 0, 0))
        fill = bpy.data.lights.new("Opposite wall fill", "SUN")
        fill.energy = 1.35
        fill.angle = .12
        fill_object = bpy.data.objects.new(fill.name, fill)
        scene.collection.objects.link(fill_object)
        fill_object.location = (17, 33, 26)
        _look_at(fill_object, (0, 0, 0))
    camera.location = location
    camera_data.lens = lens
    _look_at(camera, focus)

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .17
    scene.render.resolution_x, scene.render.resolution_y = args.size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(args.out.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
