"""Blender worker for the A8 tag only. The ordinary path uses calibrated UVs.
The recipe evaluates retained stock positions locally, independent of the object's turn.
"""
import bpy
import json
import math
from pathlib import Path
from mathutils import Vector

WORK = Path("target/a8-maker").resolve()
states = json.loads((WORK / "states.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 48
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 1
scene.cycles.seed = 17
scene.render.resolution_x = 560
scene.render.resolution_y = 400
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.view_settings.view_transform = 'Standard'
world = bpy.data.worlds.new("Soft grey")
scene.world = world
world.use_nodes = True
world.node_tree.nodes.get("Background").inputs[0].default_value = (.65, .66, .65, 1)
bpy.ops.object.camera_add(location=(280, -290, 530))
cam = scene.camera = bpy.context.object
cam.data.type = "ORTHO"
cam.data.ortho_scale = 237
cam.data.clip_end = 2000
cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.object.light_add(type="AREA", location=(-60, -210, 330))
key = bpy.context.object
key.data.energy = 210000
key.data.shape = "DISK"
key.data.size = 220
key.rotation_euler = (-key.location).to_track_quat("-Z", "Y").to_euler()


def material(m, path, recipe, end):
    mat = bpy.data.materials.new("Section" if end else "Face")
    m.materials.append(mat)
    mat.use_nodes = True
    nodes, connect = mat.node_tree.nodes, mat.node_tree.links.new
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(path))
    tex.extension = "EXTEND"
    bsdf = nodes.get("Principled BSDF")
    connect(tex.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = .64
    if recipe:
        stock = nodes.new("ShaderNodeTexCoord")
        axes = nodes.new("ShaderNodeSeparateXYZ")
        combine = nodes.new("ShaderNodeCombineXYZ")
        connect(stock.outputs["Object"], axes.inputs[0])
        for i, (component, span, offset) in enumerate(
                [(1, 84, .5), (2, 16, .5)] if end else [(0, 168, 0), (1, 84, .5)]):
            scale = nodes.new("ShaderNodeMath")
            scale.operation = 'MULTIPLY_ADD'
            connect(axes.outputs[component], scale.inputs[0])
            scale.inputs[1].default_value = 1 / span
            scale.inputs[2].default_value = offset
            connect(scale.outputs[0], combine.inputs[i])
        connect(combine.outputs[0], tex.inputs[0])
    else:
        connect(nodes.new("ShaderNodeTexCoord").outputs["UV"], tex.inputs[0])


def tag(name, length, turn, route):
    # Rays out from the eye give corresponding vertices on hole and outside.
    outline = [(0,-16), (26,-42), (length,-42), (length,42), (26,42), (0,16)]
    rays = sorted(set([i * math.tau/64 for i in range(64)] +
                      [math.atan2(y, x-24) % math.tau for x, y in outline]))
    vs, fs, kinds = [], [], []
    for angle in rays:
        u, v = math.cos(angle), math.sin(angle)
        dist = min(bound / proj for bound, proj in [(length-24,u), (24,-u), (42,abs(v)),
                                                     (40, abs(v)-u)] if proj > 1.e-8)
        vs.extend((24+r*u, r*v, z) for z, r in [(8,dist), (8,8), (-8,8), (-8,dist)])
    for i in range(0,len(vs),4):
        j = (i+4)%len(vs)
        for f, k in [((i,j,j+1,i+1),0), ((i+1,j+1,j+2,i+2),2),
                     ((i+2,j+2,j+3,i+3),0), ((i+3,j+3,j,i),2)]:
            if all(abs(vs[t][0]-length)<1.e-6 for t in f):
                k = 1
            fs.append(f)
            kinds.append(k)
    mesh = bpy.data.meshes.new("Drilled tag")
    mesh.from_pydata(vs, [], fs)
    mesh.update()
    assert not mesh.validate()
    obj = bpy.data.objects.new("Ticket", mesh)
    scene.collection.objects.link(obj)
    obj.rotation_euler.z = math.radians(turn)
    obj.location = (0,84,0) if turn else (-84,0,0)
    bpy.context.view_layer.update()
    goal = Vector((0,-42,0) if turn else (42,0,0))
    grain = obj.matrix_world.to_3x3() @ Vector((42,0,0))
    assert (grain-goal).length < .0001
    for end, part in enumerate(("top", "end")):
        material(mesh, WORK/f"{name}{route}-{part}.png", route=="recipe", end)
    edge = bpy.data.materials.new("Edge")
    edge.use_nodes = True
    edge.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = tuple((c/255)**2.2 for c in colour) + (1.,)
    mesh.materials.append(edge)
    uv = mesh.uv_layers.new()
    area = 0
    for poly,k in zip(mesh.polygons,kinds):
        poly.material_index = k
        if k == 1:
            area += poly.area
        for idx in poly.loop_indices:
            x,y,z = mesh.vertices[mesh.loops[idx].vertex_index].co
            uv.data[idx].uv = (y/84 + .5,z/16 + .5) if k == 1 else (x/168,y/84 + .5)
    assert abs(area-1344) < .01
    assert max(v.co.x for v in mesh.vertices) == length
    for x,y in ((54,-6),(83,-15)):
        expected = Vector((y,84-x,8) if turn else (x-84,y,8))
        assert ((obj.matrix_world @ Vector((x,y,8))) - expected).length < 1.e-4
    return obj, dict(face_count=len(fs), end_mm2=round(area, 4), grain_world_mm=[round(v,4) for v in grain])


results = {"blender": bpy.app.version_string}
for name, length, turn, colour, _ in states:
    routes = ("plain", "recipe", "stale") if name.startswith("cut") else ("plain", "recipe")
    for route in routes:
        obj, totals = tag(name, length, turn, route)
        if name in results:
            assert results[name] == totals
        results[name] = totals
        scene.render.filepath = str(WORK / f"{name}{route}.png")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(obj,do_unlink=True)
(WORK/"geometry.json").write_text(json.dumps(results))
