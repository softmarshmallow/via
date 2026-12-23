"""Render the glTF edit sequence with Blender 5.3. Run with -- MODELS OUTPUT."""

from math import radians
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector


def scene_for(width, height, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.dither_intensity = 0
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.world = bpy.data.worlds.new("Fill")
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.data.type = "ORTHO"
    scene.camera.data.clip_start = .001
    return scene


def render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def shot(name, width, height, centre, span, frontal=False):
    """The camera targets X and Y on the long face, in mm. Keep the import untouched."""
    scene = scene_for(width, height, 24)
    scene.cycles.use_denoising = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.29, .29, .29, 1)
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

    path = root / name / "rail.gltf"
    if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str(path)):
        raise ValueError(f"Could not load {path}")
    for image in bpy.data.images:
        if image.source == "FILE" and (not Path(bpy.path.abspath(image.filepath)).is_file() or not image.size[0]):
            raise ValueError(f"Image did not load {image.filepath}")
    target = Vector((centre[0]/1000, 0, centre[1]/1000))
    # Blender imports glTF +Y up as +Z up. Look straight at the saw planes.
    direction = Vector((0, -1, 0) if frontal else (.165, -1, .09)).normalized()
    scene.camera.location = target + direction
    scene.camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.ortho_scale = span/1000 * max(width, height)/width
    path = scratch / f"{name}-{width}-{height}.png"
    render(scene, path)
    return path


def board(width, height):
    """Lay out full-size camera renders on paper with labels outside the photos."""
    scene = scene_for(width, height, 8)
    scene.cycles.pixel_filter_type = "BOX"
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.91, .89, .85, 1)
    scene.camera.location = (width/2, -height/2, 10)
    scene.camera.data.ortho_scale = max(width, height)
    return scene


def ink(colour):
    material = bpy.data.materials.new("Ink")
    graph = material.node_tree
    node = graph.nodes.new("ShaderNodeEmission")
    node.inputs[0].default_value = (*colour, 1)
    graph.links.new(node.outputs[0], graph.nodes["Material Output"].inputs[0])
    bpy.context.object.data.materials.append(material)
    return node.inputs[0]


def photo(path, x, y):
    image = bpy.data.images.load(str(path))
    w, h = image.size
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x+w/2, -y-h/2, 0))
    bpy.context.object.scale = (w, h, 1)
    colour = ink((1, 1, 1))
    graph = bpy.context.object.active_material.node_tree
    node = graph.nodes.new("ShaderNodeTexImage")
    node.image = image
    node.interpolation = "Closest"
    graph.links.new(node.outputs[0], colour)


def caption(x, y, body, size=39, accent=False, align="LEFT"):
    bpy.ops.object.text_add(location=(x, -y, 1))
    text = bpy.context.object.data
    font = Path(bpy.utils.resource_path("LOCAL")) / "datafiles/fonts/Inter.woff2"
    text.font = bpy.data.fonts.load(str(font), check_existing=True)
    text.body = body
    text.size = size
    text.align_x = align
    text.align_y = "CENTER"
    ink((.26, .088, .042) if accent else (.026, .046, .047))


def overview():
    rows = [("sawn", "01   Cut", "3 mm removed"), ("joined", "03   Close the gap", "249 mm"),
            ("restored", "04   Undo", "252 mm")]
    views = [shot(name, 944, 208, (126, 20), 274) for name, _, _ in rows]
    turn = shot("turned", 540, 800, (77, 72), 171)
    scene = board(1604, 912)
    for n, ((_, title, note), view) in enumerate(zip(rows, views)):
        y = 72 + n*292
        caption(40, y-31, title)
        caption(984, y-31, note, 32, True, "RIGHT")
        photo(view, 40, y)
    caption(1024, 41, "02   Turn 90°")
    caption(1564, 41, "Right piece", 32, True, "RIGHT")
    photo(turn, 1024, 72)
    render(scene, output / "overview.png")


def saw():
    rows = [("marked", "Three cream marks", "Before"),
            ("sawn", "3 mm removed", "100–103 mm"),
            ("joined", "Two marks survive", "Joined"),
            ("restored", "Middle mark returns", "Undo")]
    # Two separate crops at each stage. Both cover X = 86–116 mm at 24 px/mm.
    marks = [shot(name, 720, 168, (101, 20), 30, frontal=True) for name, _, _ in rows]
    grain = [shot(name, 720, 208, (101, 3.5), 30, frontal=True) for name, _, _ in rows]
    scene = board(1560, 1096)
    for i, (name, title, note) in enumerate(rows):
        x, y = 40 + (i % 2)*760, 76 + (i // 2)*538
        caption(x, y-33, title)
        caption(x+720, y-33, note, 32, True, "RIGHT")
        photo(marks[i], x, y)
        photo(grain[i], x, y+182)
        # The two cut planes coincide after closure. The tick marks sit on
        # the paper below the image, at the original or reassembled X.
        left = x + 24*(100-86)
        right = left if name == "joined" else x + 24*(103-86)
        for tick in sorted({left, right}):
            bpy.ops.mesh.primitive_plane_add(size=1, location=(tick, -y-410, 0))
            bpy.context.object.scale = (3, 40, 1)
            ink((.26, .088, .042))
        caption(x, y+416, "In 42 mm tile", 29)
        caption(left-14, y+416, "16 mm", 32, True, "RIGHT")
        caption(right+14, y+416, "19 mm", 32, True)
    render(scene, output / "saw.png")


def history():
    rows = [("edge", 252, "Before · 252 mm", "3 mm rule on"),
            ("trim", 210, "Cut · 210 mm", "No rule"),
            ("worn", 210, "Cut · 210 mm", "3 mm rule on"),
            ("former", 210, "Saved patch", "6 mm"),
            ("moved", 210, "No history", "No patch"),
            ("saved", 210, "Saved history", "2 mm left")]
    views = [shot(name, 480, 418, (end-19, 21), 57) for name, end, _, _ in rows]
    seated = shot("seated", 316, 320, (211, 22), 34)
    full = shot("former", 1156, 320, (126, 19), 274)
    scene = board(1584, 1460)
    for i, ((_, _, title, note), view) in enumerate(zip(rows, views)):
        x, y = 40 + (i % 3)*512, 75 + (i // 3)*924
        caption(x, y-32, title, 37)
        caption(x+480, y-32, note, 30, True, "RIGHT")
        photo(view, x, y)
    caption(40, 553, "Brass at 211 mm", 37)
    caption(388, 553, "Move to 80 mm", 37)
    caption(1544, 553, "The saved patch stays at 208–214 mm", 32, True, "RIGHT")
    photo(seated, 40, 586)
    photo(full, 388, 586)
    render(scene, output / "history.png")


root, output = [Path(s).resolve() for s in sys.argv[sys.argv.index("--") + 1:]]
output.mkdir(parents=True, exist_ok=True)
with TemporaryDirectory() as folder:
    scratch = Path(folder)
    overview()
    saw()
    history()
