"""One Blender 5.3 studio study. Only the four PNGs per density enter the shaders."""
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

feed, out = [Path(p).resolve() for p in sys.argv[sys.argv.index("--") + 1:]]
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = .001
scene.unit_settings.length_unit = 'MILLIMETERS'
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 1
scene.cycles.use_denoising = False
scene.cycles.use_adaptive_sampling = False
scene.cycles.seed = 0
scene.cycles.max_bounces = 0
scene.render.resolution_percentage = 100
scene.render.filter_size = .01
scene.render.use_file_extension = True
scene.render.image_settings.file_format = 'OPEN_EXR'
scene.render.image_settings.color_depth = '32'
scene.render.image_settings.color_mode = 'RGB'
scene.render.threads_mode = 'FIXED'
scene.render.threads = 3
bpy.context.preferences.filepaths.save_version = 0


def add(name, data, loc):
    obj = bpy.data.objects.new(name, data(name))
    scene.collection.objects.link(obj)
    obj.location = loc
    return obj


def panel(side, pos):
    obj = add('Face ' + side, bpy.data.meshes.new, (pos, 0, 0))
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    obj.data.from_pydata([(160*u-80, 120*v-60, 0) for u, v in uv], [], [(0, 1, 2, 3)])
    layer = obj.data.uv_layers.new(name='Cut')
    for i, coord in enumerate(uv):
        layer.data[i].uv = coord
    return obj


points = [(-77.23, -46.13), (-40.74, 52.85), (0, 0), (50, 0), (53, 0),
          (26.125, -38.625), (52.11, 32.11), (4, 42.125), (24, 42.125),
          (4.1, 42.125), (72, 44.125), (53.85, .18)]


def strip(side, pos):
    """Constant UV on each quad to ask the same physical questions at both densities."""
    obj = add('Probe ' + side, bpy.data.meshes.new, (pos, 0, 0))
    vertices, faces, uvs = [], [], []
    for k, (x, y) in enumerate(points):
        lo, hi = 160*k/len(points)-80, 160*(k+1)/len(points)-80
        vertices.extend([(lo, -60, 0), (hi, -60, 0), (hi, 60, 0), (lo, 60, 0)])
        faces.append(tuple(4*k+i for i in range(4)))
        uvs.extend([((x+80)/160, (y+60)/120)] * 4)
    obj.data.from_pydata(vertices, [], faces)
    layer = obj.data.uv_layers.new(name='Cut')
    for i, coord in enumerate(uvs):
        layer.data[i].uv = coord
    return obj


def make_material(side, density):
    mat = bpy.data.materials.new('Amber ash ' + side + ' ' + str(density))
    graph = mat.node_tree
    if graph is None:
        mat.use_nodes = True
        graph = mat.node_tree
    graph.nodes.clear()

    def node(kind, title, x, y):
        n = graph.nodes.new('ShaderNode' + kind)
        n.label = title
        n.location = x, y
        n.width = 180
        return n

    def wire(port, source):
        if isinstance(source, bpy.types.NodeSocket):
            graph.links.new(source, port)
        else:
            port.default_value = source

    def mathop(label, x, y, operation, *args):
        n = node('Math', label, x, y)
        n.operation = operation
        for k, arg in enumerate(args):
            wire(n.inputs[k], arg)
        return n.outputs[0]

    def vector(label, x, y, operation, *args):
        n = node('VectorMath', label, x, y)
        n.operation = operation
        for k, arg in enumerate(args):
            wire(n.inputs[k], arg)
        return n.outputs['Value' if operation in ('DOT_PRODUCT', 'LENGTH') else 'Vector']

    def xyz(name, x, y, *args):
        n = node('CombineXYZ', name, x, y)
        for k, arg in enumerate(args):
            wire(n.inputs[k], arg)
        return n.outputs[0]

    uv = node('UVMap', 'Cut UV', -1550, 30)
    uv.uv_map = 'Cut'

    def read(stem, y):
        n = node('TexImage', stem, -1320, y)
        n.width = 245
        n.image = bpy.data.images.load(str(feed / f'{density}x' / f'{stem}.png'), check_existing=True)
        assert tuple(n.image.size) == (160*density, 120*density)
        n.image.colorspace_settings.name = 'Non-Color'
        n.interpolation = 'Closest'
        n.extension = 'EXTEND'
        wire(n.inputs['Vector'], uv.outputs[0])
        if stem.startswith('end-'):
            return n.outputs['Color']
        red = node('SeparateColor', 'Red data', -1030, y)
        wire(red.inputs[0], n.outputs['Color'])
        return red.outputs[0]

    raw = read('end-' + side, 640)
    v = read('visibility', 80)
    encoded = read('distance', -360)
    stock = vector('Stock in mm', -1000, 640, 'MULTIPLY_ADD', raw,
                   (100, 160, 120), (0, -80, -60))
    u = vector('Grain tilt U', -770, 800, 'DOT_PRODUCT', stock, (.28, 1, 0))
    w = vector('Grain tilt W', -770, 500, 'DOT_PRODUCT', stock, (-.09, 0, 1))
    a = mathop('Heart U', -550, 800, 'ADD', u, 11)
    b = mathop('Heart W', -550, 500, 'ADD', w, 8)
    cross = xyz('Cross-section', -330, 660, a, b, 0)
    radius = vector('Radius in mm', -100, 660, 'LENGTH', cross)
    angle = mathop('6 mm period', 120, 660, 'MULTIPLY', radius, 1.0471975512)
    wave = mathop('Rings', 340, 660, 'COSINE', angle)
    tone = mathop('Half range', 560, 660, 'MULTIPLY_ADD', wave, .5, .5)
    grain = mathop('Narrow lines', 780, 660, 'POWER', tone, 3)
    tint = node('MixRGB', 'Honey and burnt umber', 1000, 660)
    wire(tint.inputs[0], grain)
    wire(tint.inputs[1], (.66, .31, .107, 1))
    wire(tint.inputs[2], (.24, .067, .021, 1))
    distance = mathop('Signed distance in mm', -790, -360, 'MULTIPLY_ADD', encoded, 100, -40)
    allow = mathop('Leave 3 mm clear', -550, -360, 'GREATER_THAN',
                   distance, {1: 3.71, 2: 3.36}[density])
    amount = mathop('Open and unprotected', -510, 10, 'MULTIPLY', v, allow)
    roughness = mathop('Satin to gloss', -280, 10, 'MULTIPLY_ADD', amount, -.49, .73)
    shader = node('BsdfPrincipled', 'Studio finish', 1250, 320)
    wire(shader.inputs['Base Color'], tint.outputs[0])
    wire(shader.inputs['Roughness'], roughness)
    surface = node('OutputMaterial', 'Surface', 1510, 320)
    wire(surface.inputs['Surface'], shader.outputs[0])

    # Temporary readback branches. Keep the probes out of the artist's file.
    keep = set(graph.nodes)
    positive = vector('Positive stock', 0, 0, 'ADD', stock, (0, 90, 70))
    offset = mathop('Positive distance', 0, 0, 'ADD', distance, 40)
    fields = xyz('Data', 0, 0, v, offset, roughness)
    colour = tint.outputs[0]
    emission = node('Emission', 'Readback', 0, 0)
    wire(surface.inputs['Surface'], emission.outputs[0])

    def readback(layer):
        if layer is None:
            wire(surface.inputs['Surface'], shader.outputs[0])
            for n in set(graph.nodes) - keep:
                graph.nodes.remove(n)
        else:
            wire(emission.inputs['Color'], [positive, fields, colour][layer])

    return mat, readback


def measure(width, height, path):
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path))
    image.colorspace_settings.name = 'Non-Color'
    pixels = np.empty(width*height*4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    return pixels.reshape(height, width, 4)[:, :, :3]


camera = add('Orthographic', bpy.data.cameras.new, (0, 0, 300))
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 320
scene.camera = camera
faces = [panel('A', -80), panel('B', 80)]
strips = [strip('A', -80), strip('B', 80)]
(out / 'queries.json').write_text(json.dumps(points))
for density in [1, 2]:
    start = time.monotonic()
    taps = []
    for face, sample, side in zip(faces, strips, 'ab'):
        face.data.materials.clear()
        sample.data.materials.clear()
        mat, tap = make_material(side, density)
        face.data.materials.append(mat)
        sample.data.materials.append(mat)
        taps.append(tap)
    W, H = 160*density, 120*density
    outputs, queries = [], []
    for layer in [0, 1, 2, None]:
        for tap in taps:
            tap(layer)
        if layer is None:
            break
        for face, sample in zip(faces, strips):
            face.hide_render, sample.hide_render = False, True
        outputs.append(measure(2*W, H, out / f'{density}x-layer-{layer}.exr'))
        for face, sample in zip(faces, strips):
            face.hide_render, sample.hide_render = True, False
        queries.append(measure(8*len(points), 4, out / f'{density}x-queries-{layer}.exr')[2, 2::4])
    for name, values in [('', outputs), ('-queries', queries)]:
        data = np.concatenate(values, axis=-1)
        data -= [0, 90, 70, 0, 40, 0, 0, 0, 0]
        np.save(out / f'{density}x{name}.npy', data)
    print('MEASURED', density, time.monotonic() - start, flush=True)

# Save just the final two panels, their editable material nodes, light and camera.
for face, pos in zip(faces, [-84, 84]):
    face.hide_render = False
    face.location.x = pos
for sample in strips:
    bpy.data.meshes.remove(sample.data, do_unlink=True)
for mat in list(bpy.data.materials):
    if mat.users == 0:
        bpy.data.materials.remove(mat)
for img in bpy.data.images:
    if img.users and img.source == 'FILE':
        img.pack()
        img.filepath = '//' + Path(img.filepath).name
camera.data.ortho_scale = 344
scene.world = bpy.data.worlds.new('Studio grey')
scene.world.color = (.14, .14, .14)
lamp = add('Soft strip', lambda name: bpy.data.lights.new(name, 'AREA'), (0, 50, 200))
lamp.rotation_euler = (Vector((0, 0, 0)) - lamp.location).to_track_quat('-Z', 'Y').to_euler()
lamp.data.shape = 'RECTANGLE'
lamp.data.size, lamp.data.size_y = 320, 26
lamp.data.energy = 160000
scene.render.resolution_x, scene.render.resolution_y = 1100, 440
scene.render.filter_size = 1.5
scene.cycles.samples = 24
scene.cycles.max_bounces = 2
scene.cycles.use_denoising = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_depth = '8'
scene.render.filepath = '//'
bpy.context.view_layer.objects.active = faces[0]
faces[0].select_set(True)
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_perspective = 'CAMERA'
        area.spaces.active.overlay.show_overlays = False
bpy.ops.wm.save_as_mainfile(filepath=str(out / 'studio.blend'), compress=True)
scene.render.filepath = str(out / 'studio.png')
bpy.ops.render.render(write_still=True)
