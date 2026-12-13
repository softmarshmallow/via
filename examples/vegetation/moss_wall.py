"""Render a fixed sandstone wall with independent patina and attached moss."""

import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SEED = 173
TARGET = (-0.23, 0.0, 1.03)
CAMERA = (1.89, -3.24, 1.60)
LENS = 49
OPENING = (0.62, 1.35, 0.79, 1.88)
RESERVED = (-0.385, -0.065, 1.26, 1.413)
COURSE_RAY_START_M = 0.805
COURSE_RAY_REACH_M = 0.069
VARIANTS = {"bare": (0, False), "patina": (1, False), "moss": (0, True), "both": (1, True)}
PALETTE = (
    (0.39, 0.27, 0.157), (0.31, 0.225, 0.13), (0.414, 0.303, 0.185),
    (0.31, 0.247, 0.177), (0.36, 0.276, 0.189), (0.39, 0.295, 0.196),
)


def inside(x, z, rectangle, margin=0):
    a, b, c, d = rectangle
    return a - margin < x < b + margin and c - margin < z < d + margin


def host_mesh(Mesh, stone):
    rng = random.Random(SEED)
    walls = Mesh()
    rows = (0, 0.37, 0.79, 1.15, 1.51, 1.88, 2.28, 2.7)
    for row, (bottom, top) in enumerate(zip(rows, rows[1:])):
        if row == 1:
            limits = ((-2.5, 0.51), (1.46, 2.0))
        elif 2 <= row <= 4:
            limits = ((-2.5, 0.62), (1.35, 2.0))
        elif row == 5:
            limits = ((-2.5, 0.49), (1.49, 2.0))
        else:
            limits = ((-2.5, 2.0),)
        for left, right in limits:
            cuts = (-2.07, -1.44, -0.84, -0.08, 0.76, 1.42)
            shift = (0.0, 0.31, -0.1, 0.4, -0.06, 0.2, -0.19)[row]
            bonds = [left, *(x + shift + rng.uniform(-0.038, 0.038) for x in cuts
                             if left + 0.21 < x + shift < right - 0.21), right]
            for col, (a, b) in enumerate(zip(bonds, bonds[1:])):
                walls.feature = f"ashlar-{row}-{left:g}-{col}"
                face = rng.uniform(-0.016, 0.018)
                if row == 1:
                    face -= 0.096
                stone(walls, (a + 0.006, face, bottom + 0.009),
                      (b - 0.006, 0.53, top - 0.008), rng.choice(PALETTE),
                      rng, bevel=rng.uniform(0.012, 0.024))
    for name, low, high, color in (
        ("Window lintel", (0.496, -0.048, 1.882), (1.484, 0.54, 2.095), PALETTE[2]),
        ("Stone above lintel", (0.496, 0.016, 2.103), (1.484, 0.53, 2.272), PALETTE[1]),
        ("Window sill", (0.516, -0.144, 0.667), (1.454, 0.55, 0.783), PALETTE[3]),
        ("Sill bed stone", (0.516, -0.057, 0.379), (1.454, 0.53, 0.659), PALETTE[2]),
    ):
        walls.feature = name
        stone(walls, low, high, color, rng, bevel=0.018)
    return walls


def streams(mesh):
    """The Via stream stores glTF coordinates and linear RGB bytes."""
    for (name, kind), (positions, _, colors) in mesh.streams.items():
        vertices = [(x, -z, y) for x, y, z in zip(*[iter(positions)] * 3)]
        yield name, kind, vertices, bytes(colors)


def make_object(name, vertices, colors, material):
    geometry = bpy.data.meshes.new(name)
    geometry.from_pydata(vertices, [], [(i, i + 1, i + 2) for i in range(0, len(vertices), 3)])
    geometry.update()
    attr = geometry.color_attributes.new(name="Surface pigment", type="FLOAT_COLOR", domain="POINT")
    values = [
        value for r, g, b in zip(*[iter(colors)] * 3) for value in (r / 255, g / 255, b / 255, 1)
    ]
    attr.data.foreach_set("color", values)
    geometry.materials.append(material)
    obj = bpy.data.objects.new(name, geometry)
    bpy.context.collection.objects.link(obj)
    return obj


def nodetree(name, roughness):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    shader = tree.nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = roughness
    position = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    color = tree.nodes.new("ShaderNodeVertexColor")
    color.layer_name = "Surface pigment"
    return material, tree, shader, position, color.outputs["Color"]


def set_input(tree, node, index, value):
    if isinstance(value, bpy.types.NodeSocket):
        tree.links.new(value, node.inputs[index])
    else:
        node.inputs[index].default_value = value


def noise(tree, vector, scale, detail, roughness=0.7):
    node = tree.nodes.new("ShaderNodeTexNoise")
    set_input(tree, node, "Vector", vector)
    node.inputs["Scale"].default_value = scale
    node.inputs["Detail"].default_value = detail
    node.inputs["Roughness"].default_value = roughness
    return node.outputs["Fac"]


def ramp(tree, value, stops):
    node = tree.nodes.new("ShaderNodeValToRGB")
    for i, (at, color) in enumerate(stops):
        stop = node.color_ramp.elements[i] if i < 2 else node.color_ramp.elements.new(at)
        stop.position, stop.color = at, (*color, 1)
    set_input(tree, node, 0, value)
    return node.outputs["Color"]


def math_node(tree, operation, a, b):
    node = tree.nodes.new("ShaderNodeMath")
    node.operation = operation
    set_input(tree, node, 0, a)
    set_input(tree, node, 1, b)
    return node.outputs[0]


def multiply_vector(tree, source, values):
    node = tree.nodes.new("ShaderNodeVectorMath")
    node.operation = "MULTIPLY"
    set_input(tree, node, 0, source)
    node.inputs[1].default_value = values
    return node.outputs["Vector"]


def mix_color(tree, mode, weight, a, b):
    node = tree.nodes.new("ShaderNodeMixRGB")
    node.blend_type = mode
    for i, value in enumerate((weight, a, b)):
        set_input(tree, node, i, value)
    return node.outputs[0]


def bump(tree, shader, texture, distance, strength, normal=None):
    node = tree.nodes.new("ShaderNodeBump")
    node.inputs["Strength"].default_value = strength
    node.inputs["Distance"].default_value = distance
    set_input(tree, node, "Height", texture)
    if normal is not None:
        set_input(tree, node, "Normal", normal)
    set_input(tree, shader, "Normal", node.outputs["Normal"])
    return node.outputs["Normal"]


def sandstone():
    material, tree, shader, position, pigment = nodetree("Dressed sandstone", 0.91)
    sediment = multiply_vector(tree, position, (1.1, 1.5, 5.9))
    stratum = noise(tree, sediment, 5, 3)
    grain = noise(tree, position, 142, 2)
    spall = noise(tree, position, 37, 4)
    strata_color = ramp(tree, stratum, (
        (0.20, (0.53, 0.48, 0.42)), (0.76, (1.19, 1.17, 1.08)),
        (0.47, (0.91, 0.84, 0.73)),
    ))
    color = mix_color(tree, "MULTIPLY", 0.88, pigment, strata_color)
    dust = ramp(tree, spall, ((0.29, (0.62, 0.54, 0.46)), (0.65, (1.11, 1.09, 1.05))))
    color = mix_color(tree, "MULTIPLY", 0.53, color, dust)
    runnel = multiply_vector(tree, position, (5.7, 3.0, 0.73))
    flow = noise(tree, runnel, 2.45, 4)
    scale = ramp(tree, flow, (
        (0.34, (0.0, 0.0, 0.0)), (0.69, (0.88, 0.88, 0.88)),
        (0.52, (0.29, 0.29, 0.29)),
    ))
    spots = noise(tree, position, 15, 3)
    iron = ramp(tree, spots, (
        (0.27, (0.09, 0.031, 0.011)), (0.72, (0.54, 0.219, 0.076)),
        (0.46, (0.31, 0.094, 0.031)),
    ))
    coords = tree.nodes.new("ShaderNodeSeparateXYZ")
    set_input(tree, coords, "Vector", position)
    a, b, c, d = RESERVED
    interior = (
        math_node(tree, "SUBTRACT", coords.outputs["X"], a),
        math_node(tree, "SUBTRACT", b, coords.outputs["X"]),
        math_node(tree, "SUBTRACT", coords.outputs["Z"], c),
        math_node(tree, "SUBTRACT", d, coords.outputs["Z"]),
    )
    horizontal = math_node(tree, "MINIMUM", *interior[:2])
    vertical = math_node(tree, "MINIMUM", *interior[2:])
    contour = math_node(tree, "MINIMUM", horizontal, vertical)
    edge = tree.nodes.new("ShaderNodeMapRange")
    edge.clamp = True
    edge.inputs["From Min"].default_value = -0.03
    edge.inputs["From Max"].default_value = 0
    edge.inputs["To Min"].default_value = 1
    edge.inputs["To Max"].default_value = 0
    edge.interpolation_type = "SMOOTHSTEP"
    set_input(tree, edge, "Value", contour)
    available = edge.outputs["Result"]
    enabled = tree.nodes.new("ShaderNodeValue")
    enabled.label = "Iron patina amount"
    mask = math_node(tree, "MULTIPLY", enabled.outputs[0], available)
    distribution = ramp(tree, noise(tree, position, 1.36, 2), (
        (0.24, (0.37, 0.37, 0.37)), (0.72, (1, 1, 1)),
    ))
    mask = math_node(tree, "MULTIPLY", mask, math_node(tree, "MULTIPLY", scale, distribution))
    set_input(tree, shader, "Base Color", mix_color(tree, "MIX", mask, color, iron))
    chipped = bump(tree, shader, spall, 0.017, 0.38)
    bump(tree, shader, grain, 0.0039, 0.47, chipped)
    return material, enabled.outputs[0]


def moss_material(tips):
    material, tree, shader, position, pigment = nodetree(
        "Moss shoot leaves" if tips else "Moss attached tissue", 0.84 if tips else 0.95
    )
    if tips:
        shader.inputs["Subsurface Weight"].default_value = 0.03
        set_input(tree, shader, "Base Color", pigment)
    else:
        tissue = noise(tree, position, 305, 2)
        mottling = ramp(tree, tissue, ((0.28, (0.38, 0.44, 0.31)), (0.69, (1.34, 1.3, 1.05))))
        set_input(tree, shader, "Base Color", mix_color(tree, "MULTIPLY", 1, pigment, mottling))
        bump(tree, shader, tissue, 0.0028, 0.54)
    return material


def receiving_index(walls, Triangle, cross, sub):
    indices = ({}, {})
    for name, _, vertices, _ in streams(walls):
        for i, (a, b, c) in enumerate(zip(*[iter(vertices)] * 3)):
            normal = cross(sub(b, a), sub(c, a))
            supporting = Triangle(f"{name}/{i}", a, b, c)
            for axis, eligible in ((2, normal[1] < 0), (1, normal[2] > 0)):
                if not eligible:
                    continue
                p, q, r, s = (math.floor(f(v[k] for v in (a, b, c)) * 10)
                              for f, k in ((min, 0), (max, 0), (min, axis), (max, axis)))
                for u in range(p, q + 1):
                    for v in range(r, s + 1):
                        indices[axis == 1].setdefault((u, v), []).append(supporting)
    return indices


def grow(
    walls, Mesh, Triangle, raycast, add, sub, cross, mul, unit, dot, *,
    refined_margin=False, seated_sample=None,
):
    """Grow moss, optionally visiting accepted seated triangles and their host hits."""
    indices = receiving_index(walls, Triangle, cross, sub)
    rng = random.Random(SEED + 1)
    moss = Mesh()
    counts = {"front_triangles": 0, "course_triangles": 0, "shoots": 0,
              "rejected_bases": 0, "skirt_triangles": 0, "excluded_polygons": 0}
    if refined_margin:
        counts.update(contour_triangles=0, feather_leaves=0, fringe_shoots=0)
    receivers = set()
    relief_min, relief_max = math.inf, 0
    def contact(u, v, top):
        if top:
            origin, direction = (u, v, COURSE_RAY_START_M), (0, 0, -1)
            reach = COURSE_RAY_REACH_M
        else:
            if inside(u, v, OPENING, 0.013) or inside(u, v, RESERVED, 0.013):
                return None
            origin, direction, reach = (u, -0.23, v), (0, 1, 0), 0.275
        hit = raycast(origin, direction,
                      indices[top].get((math.floor(u * 10), math.floor(v * 10)), ()), reach)
        if top and hit is not None:
            receiver = host(hit)
            if not (receiver.startswith("ashlar-1-") or receiver == "Window sill"):
                return None
        return hit

    def projected(p, top):
        return p[0], p[1 if top else 2]

    def host(hit):
        return hit.host_id.rsplit("/", 1)[0]

    def tone(u, v, h, phase, light=False):
        corr = 0.46 + 0.24 * math.sin(55 * u + 41 * v + phase) * math.cos(68 * v - 25 * u)
        corr += 0.16 * math.sin(u * 112 - v * 96 + phase)
        t = max(0, min(1, corr + h * 14 + rng.uniform(-0.16, 0.16)))
        a, b = (((0.049, 0.073, 0.011), (0.386, 0.466, 0.106)) if light
                else ((0.023, 0.034, 0.006), (0.131, 0.17, 0.024)))
        return tuple(lo + t * (hi - lo) for lo, hi in zip(a, b))

    def emit(points, pigment):
        for a, b, c, d in (OPENING, RESERVED):
            # Conservative overlap check on the whole projected polygon, including its edges.
            xs, _, zs = zip(*points)
            if min(xs) < b and max(xs) > a and min(zs) < d and max(zs) > c:
                counts["excluded_polygons"] += 1
                return False
        moss.face(points, pigment)
        return True

    def shoot(root, normal, shade, top):
        # A bent stem and two rows of forked leaves, in the host's tangent plane.
        east = unit(cross((0, 0, 1) if not top else (0, 1, 0), normal))
        north = unit(cross(normal, east))
        angle = rng.random() * math.tau
        heading = add(mul(east, math.cos(angle)), mul(north, math.sin(angle)))
        lateral = unit(cross(normal, heading))
        length = rng.uniform(0.004, 0.011)
        lift = rng.uniform(0.0015, 0.0051)
        bend = add(root, add(mul(heading, length * 0.48), mul(normal, lift * 0.72)))
        end = add(root, add(mul(heading, length), mul(normal, lift)))
        for limb in (bend, end):
            if not top and any(inside(*projected(limb, top), area) for area in (OPENING, RESERVED)):
                return
        width = rng.uniform(0.00055, 0.00125)
        for a, b, size in ((root, bend, width), (bend, end, width * 0.72)):
            left, right = add(a, mul(lateral, size)), sub(a, mul(lateral, size))
            moss.feature = "Moss tips"
            emit((left, right, b), shade)
            for side in (-1, 1):
                tip = add(b, add(mul(lateral, 2.15 * size * side), mul(normal, 0.00065)))
                emit((a, tip, b), shade)
        counts["shoots"] += 1

    def feather(root, normal, shade, top, rng, scale=1):
        u, v = projected(root, top)
        east = unit(cross((0, 0, 1) if not top else (0, 1, 0), normal))
        north = unit(cross(normal, east))
        # Nearby stems follow a shared direction, with curl and slight individual turns.
        angle = -1.1 + 0.91 * math.sin(47 * u + 21 * v) + rng.uniform(-0.28, 0.28)
        heading = add(mul(east, math.cos(angle)), mul(north, math.sin(angle)))
        lateral = unit(cross(normal, heading))
        length = scale * rng.uniform(0.0046, 0.0079)
        lift = scale * rng.uniform(0.0016, 0.0034)
        curl = rng.uniform(-0.0010, 0.0010)

        def stem(t):
            return add(root, add(mul(heading, length * t),
                                 add(mul(lateral, curl * t * t),
                                     mul(normal, lift * t * (1.9 - 0.9 * t)))))

        dark = tuple(c * f for c, f in zip(shade, (0.53, 0.64, 0.58), strict=True))
        middle = tuple(c * f for c, f in zip(shade, (0.78, 0.86, 0.77), strict=True))
        light = tuple(c * f for c, f in zip(shade, (0.95, 0.97, 0.89), strict=True))
        moss.feature = "Moss tips"
        for t in (0.28, 0.58, 0.88):
            a, b = stem(t - 0.29), stem(t)
            width = 0.000115 * (1 - t * 0.62)
            emit((add(a, mul(lateral, width)), sub(a, mul(lateral, width)),
                  sub(b, mul(lateral, width * 0.65)), add(b, mul(lateral, width * 0.65))), dark)
        for index in range(8):
            t = 0.11 + index * 0.103
            a = stem(t)
            side = -1 if index % 2 else 1
            blade_length = (scale * rng.uniform(0.00112, 0.00174)
                            * (0.82 + 0.32 * math.sin(math.pi * t)))
            blade = add(mul(heading, 0.64 + 0.22 * t), mul(lateral, side * (0.72 - 0.21 * t)))
            spine = unit(blade)
            across = unit(cross(normal, spine))
            neck = add(a, add(mul(spine, blade_length * 0.42), mul(normal, 0.00012)))
            tip = add(a, add(mul(spine, blade_length), mul(normal, rng.uniform(0.00012, 0.00038))))
            width = rng.uniform(0.00016, 0.00028) * (1 - 0.36 * t)
            left, right = add(neck, mul(across, width)), sub(neck, mul(across, width))
            if emit((a, right, left), dark if t < 0.4 else middle):
                counts["feather_leaves"] += 1
                emit((left, right, tip), middle if t < 0.65 else light)
        counts["shoots"] += 1

    # The available front and lip are independent of the patina signal.
    colonies = (
        # Main winding colony, running from the open ashlar face down the projecting course.
        (-0.79, 0.68, 0.55, 0.24, False), (-0.47, 0.76, 0.34, 0.16, False),
        (-0.61, 0.92, 0.28, 0.12, False), (-0.36, 0.98, 0.26, 0.11, False),
        (-0.17, 1.08, 0.17, 0.07, False), (-0.99, 0.46, 0.35, 0.14, False),
        (-1.18, 0.41, 0.16, 0.094, False), (-0.19, 0.64, 0.24, 0.077, False),
        (0.06, 0.69, 0.18, 0.047, False), (0.40, 0.738, 0.12, 0.041, False),
        (-0.84, -0.064, 0.49, 0.038, True), (-0.31, -0.059, 0.32, 0.032, True),
        (0.09, -0.061, 0.17, 0.027, True),
        # Smaller field patches stay separated by exposed stone.
        (-1.48, 1.39, 0.21, 0.064, False), (-1.22, 1.36, 0.10, 0.059, False),
        (0.49, 0.956, 0.17, 0.087, False), (0.56, 1.10, 0.065, 0.086, False),
        (-0.33, 0.253, 0.29, 0.10, False), (0.07, 0.231, 0.11, 0.06, False),
        (0.57, 0.48, 0.11, 0.046, False), (1.48, 0.557, 0.12, 0.052, False),
    )
    def course_colony(colony, x, y, rx, ry):
        seeds = random.Random(SEED * 167 + colony)
        lobes = [(x, y, rx, ry, seeds.uniform(-0.032, 0.032))]
        for i in range(15):
            u = (i + seeds.uniform(0.15, 0.85)) / 15 * 1.9 - 0.95
            v = math.sqrt(1 - u * u)
            lobes.append((x + u * rx, y + ry * v * seeds.uniform(0.55, 1.07),
                          seeds.uniform(0.018, 0.060), seeds.uniform(0.006, 0.017),
                          seeds.uniform(-0.27, 0.27)))
            if seeds.random() < 0.42:
                lobes.append((x + u * rx, y + ry * v * seeds.uniform(1.35, 1.61),
                              seeds.uniform(0.004, 0.012), seeds.uniform(0.003, 0.007),
                              seeds.uniform(-0.53, 0.53)))
        holes = [(x + seeds.uniform(-0.86, 0.86) * rx, y + seeds.uniform(-0.30, 0.82) * ry,
                  seeds.uniform(0.005, 0.016), seeds.uniform(0.003, 0.008),
                  seeds.uniform(-0.48, 0.48)) for _ in range(12)]
        # Store the aperture's tangent and prefilter by its conservative x span.
        def shape(ellipses):
            return [(a, b, w, h, math.cos(tilt), math.sin(tilt), math.hypot(w, h))
                    for a, b, w, h, tilt in ellipses]

        return shape(lobes), shape(holes)

    def course_fraction(u, v, shapes, phase):
        def radius(ellipse):
            x, y, rx, ry, along, across, _ = ellipse
            du, dv = u - x, v - y
            return math.hypot((du * along + dv * across) / rx,
                              (dv * along - du * across) / ry)

        lobes, holes = shapes
        raggedness = (0.052 * math.sin(283 * u + 396 * v + phase)
                      * math.cos(337 * u - 263 * v)
                      + 0.021 * math.sin(643 * u - 529 * v + phase))
        spread = min((radius(ellipse) for ellipse in lobes
                      if abs(u - ellipse[0]) < ellipse[-1] * 1.15), default=2.0)
        void = min((radius(ellipse) for ellipse in holes
                    if abs(u - ellipse[0]) < ellipse[-1] * 1.15), default=2.0)
        return max(spread - raggedness, 2.0 - void + raggedness)

    def tuft_density(u, v):
        return 0.5 + 0.5 * math.sin(109 * u + 84 * v) * math.cos(112 * v - 76 * u)

    def grow_colony(colony, x, y, rx, ry, top):
        nonlocal relief_min, relief_max
        phase = rng.random() * math.tau
        course_shapes = course_colony(colony, x, y, rx, ry) if top else None
        # A finer lattice follows the small islands and openings on the course.
        step = 0.0025 if top else 0.006
        nx, ny = math.ceil(rx / step), math.ceil(ry / step)
        extent_x, extent_y = nx, ny
        if top:
            # Include every rotated lobe and its fringe before following the receiver.
            lobes, _ = course_shapes
            width = max(abs(a - x) + 1.15 * math.hypot(w * c, h * s)
                        for a, _, w, h, c, s, _ in lobes)
            height = max(abs(b - y) + 1.15 * math.hypot(w * s, h * c)
                         for _, b, w, h, c, s, _ in lobes)
            extent_x, extent_y = math.ceil(width * nx / rx), math.ceil(height * ny / ry)
        grid = {}

        def seat_point(hit, lift):
            # Keep the projection fixed through changes of facet normal at a bevel.
            axis = 2 if top else 1
            return add(hit.point, mul((0, 0, 1) if top else (0, -1, 0),
                                      lift / max(0.48, abs(hit.normal[axis]))))

        def sample(i, j, receiver=None, *, fringe=False):
            u, v = i / nx, j / ny
            fu, fv = x + u * rx, y + v * ry
            if top:
                frac = course_fraction(fu, fv, course_shapes, phase)
            else:
                angle = math.atan2(v, u)
                edge = (0.81 + 0.084 * math.sin(4 * angle + phase)
                        + 0.071 * math.sin(9 * angle - phase) + 0.052 * math.cos(17 * angle + phase))
                if refined_margin:
                    # Fine, continuous lobes perturb the colony footprint in world metres.
                    edge += (0.019 * math.sin(473 * fu + 335 * fv + phase)
                             + 0.011 * math.cos(705 * fu - 539 * fv + phase))
                frac = math.hypot(u, v) / edge
            if fringe:
                width = 0.024 + 0.038 * max(0.0, math.sin(126 * fu + 153 * fv + phase))
                if not 0.978 < frac < 1 + width:
                    return None
            elif frac > 1:
                return None
            hit = contact(fu, fv, top)
            if hit is None or abs(hit.normal[2 if top else 1]) < 0.48:
                return None
            if receiver is not None and host(hit) != receiver:
                return None
            ripple = 0.74 + 0.22 * math.sin(31 * u + 25 * v) * math.cos(15 * v - 28 * u)
            if refined_margin:
                tuft = tuft_density(fu, fv)
                lift = 0.00007 + (0.00125 + 0.0031 * tuft) * max(0, 1 - frac) ** 0.82 * ripple
                return seat_point(hit, lift), hit, lift
            else:
                lift = 0.00022 + 0.0061 * (1 - frac) ** 0.64 * ripple
            return add(hit.point, mul(hit.normal, lift)), hit, lift

        for j in range(-extent_y, extent_y + 1):
            for i in range(-extent_x, extent_x + 1):
                node = sample(i, j)
                if node is not None:
                    grid[i, j] = node
        origins = grid
        contour = {}
        shoot_rng = random.Random(SEED * 131 + colony)
        if refined_margin:
            origins = dict.fromkeys((i + di, j + dj) for i, j in grid
                                    for di, dj in ((0, 0), (-1, 0), (0, -1), (-1, -1)))

        def edge_point(inside_key, outside_key, receiver):
            edge_key = inside_key, outside_key, receiver
            if edge_key not in contour:
                a, b = inside_key, outside_key
                best = grid[a]
                # Find the last point satisfying both the growth field and receiver constraint.
                for _ in range(8):
                    m = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                    node = sample(*m, receiver)
                    if node is None:
                        b = m
                    else:
                        a, best = m, node
                contour[edge_key] = best
            return contour[edge_key]

        def seated(triangle, depth=0):
            pts, hits, _ = zip(*triangle, strict=True)
            if depth < 3 and any(dot(hits[n].normal, hits[n - 1].normal) < 0.976 for n in range(3)):
                # Follow a change of slope along a bevel without moving the coarse grid.
                midpoints = []
                for index, (a, ah, al) in enumerate(triangle):
                    b, bh, bl = triangle[index - 1]
                    p = mul(add(a, b), 0.5)
                    lift = (al + bl) / 2
                    hit = contact(*projected(p, top), top)
                    if hit is None or host(hit) != host(ah):
                        break
                    if dot(ah.normal, bh.normal) < 0.976:
                        p = seat_point(hit, lift)
                    midpoints.append((p, hit, lift))
                if len(midpoints) == 3:
                    ab, bc, ca = midpoints[1], midpoints[2], midpoints[0]
                    a, b, c = triangle
                    for part in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)):
                        yield from seated(part, depth + 1)
                    return
            p = tuple(sum(vs) / 3 for vs in zip(*pts, strict=True))
            center = contact(*projected(p, top), top)
            if center is None or host(center) != host(hits[0]):
                return
            above = dot(sub(p, center.point), center.normal)
            if -0.0004 <= above <= 0.008:
                yield pts, p, center, above

        boundary = {}
        for i, j in origins:
            for offsets in (((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 1), (0, 1))):
                keys = [(i + a, j + b) for a, b in offsets]
                nodes = [grid.get(key) for key in keys]
                if refined_margin:
                    by_receiver = {}
                    for key, node in zip(keys, nodes, strict=True):
                        if node is not None:
                            by_receiver.setdefault(host(node[1]), set()).add(key)
                    polygons = []
                    for receiver, inside_keys in by_receiver.items():
                        polygon = []
                        for index, key in enumerate(keys):
                            previous = keys[index - 1]
                            if key in inside_keys:
                                if previous not in inside_keys:
                                    polygon.append(edge_point(key, previous, receiver))
                                polygon.append(grid[key])
                            elif previous in inside_keys:
                                polygon.append(edge_point(previous, key, receiver))
                        polygons.extend((polygon[0], polygon[n], polygon[n + 1])
                                        for n in range(1, len(polygon) - 1))
                else:
                    polygons = [] if any(node is None for node in nodes) else [nodes]
                for nodes in polygons:
                    pts, hits, _ = zip(*nodes, strict=True)
                    if len({host(hit) for hit in hits}) != 1 or max(
                            math.dist(pts[m], pts[m - 1]) for m in range(3)) > 0.014:
                        counts["rejected_bases"] += 1
                        continue
                    if refined_margin:
                        supported = list(seated(nodes))
                        if not supported:
                            counts["rejected_bases"] += 1
                    else:
                        p = tuple(sum(vs) / 3 for vs in zip(*pts, strict=True))
                        center = contact(*projected(p, top), top)
                        if center is None or host(center) != host(hits[0]):
                            counts["rejected_bases"] += 1
                            continue
                        above = dot(sub(p, center.point), center.normal)
                        if above < -0.0004 or above > 0.008:
                            counts["rejected_bases"] += 1
                            continue
                        supported = [(pts, p, center, above)]
                    for pts, p, center, above in supported:
                        relief_min, relief_max = min(relief_min, above), max(relief_max, above)
                        moss.feature = "Moss seated layer"
                        u, v = projected(p, top)
                        pigment = tone(u, v, above, phase)
                        if refined_margin:
                            tuft = tuft_density(u, v)
                            pigment = tuple(c * (0.37 + 0.8 * tuft) for c in pigment)
                        if not emit(pts, pigment):
                            continue
                        if seated_sample is not None:
                            seated_sample(top, pts, center)
                        if refined_margin:
                            counts["course_triangles" if top else "front_triangles"] += 1
                            receivers.add(host(center))
                            if any(node is None or host(node[1]) != host(center)
                                   for node in (grid.get(key) for key in keys)):
                                counts["contour_triangles"] += 1
                            density = 0.30 + 0.59 * tuft
                            # The texture remains visible between small, overlapping colonies.
                            if shoot_rng.random() < density and math.hypot(*cross(
                                    sub(pts[1], pts[0]), sub(pts[2], pts[0]))) > 0.000008:
                                shade = tuple(c * f for c, f in zip(
                                    tone(u, v, above, phase, True), (0.72, 0.83, 0.54), strict=True))
                                root = add(p, mul(center.normal, 0.00008))
                                feather(root, center.normal, shade, top, shoot_rng)
                                if tuft > 0.7:
                                    feather(root, center.normal, shade, top, shoot_rng, scale=0.76)
                            continue
                        for n, a in enumerate(keys):
                            b = keys[n - 1]
                            edge = tuple(sorted((a, b)))
                            if edge in boundary:
                                del boundary[edge]
                            else:
                                boundary[edge] = a, b, pigment
                        counts["course_triangles" if top else "front_triangles"] += 1
                        receivers.add(host(center))
                        # Tapered pale shoots extend the silhouette around a darker seated base.
                        if rng.random() < 0.79:
                            shoot(p, center.normal, tone(u, v, above, phase, True), top)
        if refined_margin:
            # Sparse runners use the same receiver query just beyond the seated contour.
            fringe_rng = random.Random(SEED * 191 + colony)
            for j in range(-extent_y - 1, extent_y + 2):
                for i in range(-extent_x - 1, extent_x + 2):
                    if fringe_rng.random() > 0.36:
                        continue
                    node = sample(i + fringe_rng.uniform(-0.48, 0.48),
                                  j + fringe_rng.uniform(-0.48, 0.48), fringe=True)
                    if node is None:
                        continue
                    root, hit, lift = node
                    u, v = projected(root, top)
                    shade = tuple(c * f for c, f in zip(tone(u, v, lift, phase, True),
                                                       (0.64, 0.72, 0.49), strict=True))
                    feather(root, hit.normal, shade, top, fringe_rng, scale=0.83)
                    counts["fringe_shoots"] += 1
        moss.feature = "Moss seated layer"
        for a, b, pigment in boundary.values():
            ap, ah, _ = grid[a]
            bp, bh, _ = grid[b]
            underside = (sub(bh.point, mul(bh.normal, 0.0002)),
                         sub(ah.point, mul(ah.normal, 0.0002)))
            if emit((ap, bp, *underside), pigment):
                counts["skirt_triangles"] += 2
    for colony, bounds in enumerate(colonies):
        grow_colony(colony, *bounds)
    counts.update(receivers=sorted(receivers), seated_centroid_clearance_m=[relief_min, relief_max])
    return moss, counts


def backdrop():
    material, tree, shader, position, _ = nodetree("Distant garden", 1)
    fog = noise(tree, position, 0.62, 4)
    color = ramp(tree, fog, ((0.28, (0.023, 0.039, 0.020)), (0.68, (0.174, 0.205, 0.098))))
    set_input(tree, shader, "Base Color", color)
    bpy.ops.mesh.primitive_plane_add(size=15, location=(0, 3.3, 2.0), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.name = "Distant garden backdrop"
    bpy.context.object.data.materials.append(material)


def mortar():
    material, tree, shader, position, _ = nodetree("Recessed lime mortar", 0.97)
    aggregate = noise(tree, position, 79, 3)
    color = ramp(tree, aggregate, ((0.24, (0.033, 0.025, 0.015)), (0.79, (0.229, 0.177, 0.123))))
    set_input(tree, shader, "Base Color", color)
    bump(tree, shader, aggregate, 0.013, 0.62)
    blocks = (
        ((-2.493, 0.10, 0.005), (0.62, 0.49, 2.695)),
        ((1.35, 0.10, 0.005), (1.993, 0.49, 2.695)),
        ((0.62, 0.10, 0.005), (1.35, 0.49, 0.785)),
        ((0.62, 0.10, 1.886), (1.35, 0.49, 2.695)),
    )
    for a, b in blocks:
        bpy.ops.mesh.primitive_cube_add(size=1, location=tuple((x + y) / 2 for x, y in zip(a, b)))
        bpy.context.object.name = "Recessed lime mortar"
        bpy.context.object.dimensions = tuple(y - x for x, y in zip(a, b))
        bpy.context.object.data.materials.append(material)
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, -0.04))
    bpy.context.object.name = "Foreground earth"
    bpy.context.object.data.materials.append(material)


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def setup_render(size, samples):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.24

    world = bpy.data.worlds.new("Open shade")
    world.use_nodes = True
    world.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.59, 0.65, 0.75, 1)
    world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.42
    scene.world = world

    sun_data = bpy.data.lights.new("Raking daylight", "SUN")
    sun_data.energy = 2.4
    sun_data.angle = math.radians(6)
    sun_data.color = (1, 0.94, 0.83)
    sun = bpy.data.objects.new("Raking daylight", sun_data)
    scene.collection.objects.link(sun)
    sun.location = (-4.9, -4.2, 6.8)
    aim(sun, TARGET)

    camera_data = bpy.data.cameras.new("Wall review camera")
    camera_data.lens = LENS
    camera_data.clip_start = 0.035
    camera = bpy.data.objects.new("Wall review camera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = CAMERA
    aim(camera, TARGET)
    scene.camera = camera
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--via-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--size", nargs=2, type=int, default=(1440, 1050))
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--variant", action="append", choices=VARIANTS)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if min(args.size) <= 0 or args.samples <= 0:
        parser.error("Resolution and samples must be positive.")
    root = args.via_root.resolve()
    sys.path[:0] = [str(root / "lib"), str(root / "examples" / "vegetation")]
    from mesh import Mesh, add, cross, dot, mul, stone, sub, unit
    from vegetation.growth import Triangle, raycast

    bpy.ops.wm.read_factory_settings(use_empty=True)
    wall = host_mesh(Mesh, stone)
    material, patina = sandstone()
    for name, _, vertices, colors in streams(wall):
        make_object(name, vertices, colors, material)
    mortar()
    backdrop()
    moss, checks = grow(wall, Mesh, Triangle, raycast, add, sub, cross, mul, unit, dot)
    if not checks["front_triangles"] or not checks["course_triangles"]:
        raise RuntimeError("The wall fixture requires seated moss on its face and projecting course.")
    matt, shoots = moss_material(tips=False), moss_material(tips=True)
    moss_objects = [
        make_object(name, vertices, colors, shoots if name == "Moss tips" else matt)
        for name, _, vertices, colors in streams(moss)
    ]
    scene = setup_render(args.size, args.samples)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    variants = args.variant or list(VARIANTS)
    moss_digest = hashlib.sha256(b"".join(
        positions.tobytes() for positions, _, _ in moss.streams.values()
    )).hexdigest()
    wall_digest = hashlib.sha256(b"".join(
        positions.tobytes() for positions, _, _ in wall.streams.values()
    )).hexdigest()
    for name in variants:
        amount, visible = VARIANTS[name]
        patina.default_value = amount
        for obj in moss_objects:
            obj.hide_render = not visible
        scene.render.filepath = str(out / f"wall-{name}.png")
        bpy.ops.render.render(write_still=True)
    receipt = {
        "seed": SEED,
        "frame": "metres, Z up, wall front facing -Y",
        "renderer": f"Blender {bpy.app.version_string} Cycles",
        "camera": {"location_m": CAMERA, "target_m": TARGET, "lens_mm": LENS,
                   "horizontal_fov_degrees": math.degrees(scene.camera.data.angle_x)},
        "light": {"position_m": (-4.9, -4.2, 6.8), "sun_energy": 2.4, "sun_angle_degrees": 6,
                  "world_strength": 0.42, "exposure": 0.24, "view_transform": "AgX"},
        "resolution": args.size,
        "samples": args.samples,
        "opening_xz_m": OPENING,
        "reserved_xz_m": RESERVED,
        "moss_geometry": checks,
        "wall_geometry_sha256": wall_digest,
        "variants": {name: {"patina_amount": VARIANTS[name][0],
                            "moss_visible": VARIANTS[name][1],
                            "moss_geometry_sha256": moss_digest if VARIANTS[name][1] else None,
                            "image": f"wall-{name}.png"} for name in variants},
    }
    (out / "wall-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
