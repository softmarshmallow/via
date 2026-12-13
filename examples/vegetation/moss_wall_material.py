"""Photogrammetric finish for the moss wall's seated layer."""

import bpy

from vegetation.appearance.materials import MATERIAL_DIR, MOSS_COLOR, MOSS_NORMAL, MOSS_REPEAT_M

UV_LAYER = "Moss scan"
TILE_METRES = MOSS_REPEAT_M
COLOR_MAP = f"{MOSS_COLOR}.png"
NORMAL_MAP = f"{MOSS_NORMAL}.png"


def apply_moss_uv(obj, *, tile_m=TILE_METRES):
    """Project in metres along each triangle's dominant surface plane."""
    if tile_m <= 0:
        raise ValueError("Moss tile size must be positive.")
    mesh = obj.data
    layer = mesh.uv_layers.new(name=UV_LAYER)
    uv = [0.0] * (len(mesh.loops) * 2)
    for polygon in mesh.polygons:
        normal = polygon.normal
        # Cyclic axis pairs keep U × V pointing along the signed dominant axis.
        # Swap U and V on a wall face so the wall and course share the X axis.
        axis = max(range(3), key=lambda index: abs(normal[index]))
        horizontal, vertical = ((1, 2), (0, 2), (0, 1))[axis]
        facing = -normal.y if axis == 1 else normal[axis]
        direction = 1 if facing >= 0 else -1
        for index in polygon.loop_indices:
            point = mesh.vertices[mesh.loops[index].vertex_index].co
            uv[2 * index] = point[horizontal] / tile_m
            uv[2 * index + 1] = direction * point[vertical] / tile_m
    layer.uv.foreach_set("vector", uv)


def _image_node(tree, vector, filename, colorspace):
    node = tree.nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(str(MATERIAL_DIR / filename), check_existing=True)
    node.image.colorspace_settings.name = colorspace
    node.extension = "REPEAT"
    tree.links.new(vector, node.inputs["Vector"])
    return node.outputs["Color"]


def scanned_moss_material(fixture, *, use_normal, color_influence=1.0, normal_strength=0.5):
    """Retain the wall material's roughness and bump and add the scanned maps."""
    material = fixture.moss_material(tips=False)
    material.name = "Moss scan color + normal" if use_normal else "Moss scan color"
    tree = material.node_tree
    shader = tree.nodes.get("Principled BSDF")
    uv = tree.nodes.new("ShaderNodeUVMap")
    uv.uv_map = UV_LAYER
    base_color = shader.inputs["Base Color"]
    original = base_color.links[0].from_socket
    color = _image_node(tree, uv.outputs["UV"], COLOR_MAP, "sRGB")
    tree.links.new(fixture.mix_color(tree, "MIX", color_influence, original, color), base_color)
    if use_normal:
        normal = tree.nodes.new("ShaderNodeNormalMap")
        normal.space = "TANGENT"
        normal.uv_map = UV_LAYER
        normal.inputs["Strength"].default_value = normal_strength
        normal_color = _image_node(tree, uv.outputs["UV"], NORMAL_MAP, "Non-Color")
        tree.links.new(normal_color, normal.inputs["Color"])
        bump = shader.inputs["Normal"].links[0].from_node
        tree.links.new(normal.outputs["Normal"], bump.inputs["Normal"])
    return material
