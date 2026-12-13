"""Authored limestone enclosure for the coast example.

Local coordinates are right of the cave bearing, metres inside the mouth,
and metres above the sill. Meshes returned by build_shell use Via world axes.
"""

from itertools import pairwise
from math import atan2, cos, exp, hypot, pi, sin

# Forward distance, west/east toe, crown height, vertical springline height.
# The crest rises first on the west at the turn into the chamber.
PROFILE = (
    (0.0, 2.0, 2.0, 3.22, 2.17),
    (1.2, 2.05, 2.08, 3.11, 2.14),
    (3.5, 2.21, 2.10, 3.18, 2.19),
    (6.0, 2.46, 2.22, 3.34, 2.24),
    (8.0, 2.82, 2.75, 3.65, 2.46),
    (10.0, 4.61, 4.08, 5.15, 3.10),
    (12.0, 7.83, 6.35, 8.89, 5.60),
    (15.0, 11.10, 11.73, 11.10, 7.62),
    (18.0, 13.17, 13.34, 12.22, 9.26),
    (22.0, 12.55, 13.55, 13.54, 10.14),
    (25.0, 13.48, 13.15, 14.48, 10.42),
    (28.0, 12.28, 13.36, 13.94, 10.31),
    (31.0, 10.89, 13.80, 13.00, 9.21),
    (34.0, 10.72, 13.73, 12.38, 8.89),
    (37.0, 9.70, 12.10, 10.35, 7.62),
    (40.0, 8.07, 9.43, 8.18, 5.63),
)

WALL_LAYERS = (
    0.0,
    0.10,
    0.18,
    0.25,
    0.34,
    0.41,
    0.49,
    0.56,
    0.65,
    0.73,
    0.82,
    0.91,
    1.0,
)
CROWN_STEPS = 16
CROWN_FIRST = len(WALL_LAYERS) - 1
CROWN_LAST = CROWN_FIRST + CROWN_STEPS
SKYLIGHT_CENTER = (-3.05, 26.25)
SKYLIGHT_FRONT = 20.0
SKYLIGHT_BACK = 32.0


def _profile(forward):
    for left, right in pairwise(PROFILE):
        if forward <= right[0]:
            weight = (forward - left[0]) / (right[0] - left[0])
            return tuple(
                a + (b - a) * weight for a, b in zip(left[1:], right[1:], strict=True)
            )
    return PROFILE[-1][1:]


def _width_scale(forward, width):
    return (width / 4 - 1) * max(0.0, 1 - forward / 12)


def floor_edges(forward, width=4.0):
    """Return the local wall toes so a floor mesh can overlap the shell."""
    west, east, _, _ = _profile(forward)
    blend = 1.0 + _width_scale(forward, width)
    return -west * blend, east * blend


def _relief(forward, layer, phase):
    # Large recesses alternate with ribs as the wall follows two oblique beds.
    # A sharp wave shoulder and its wider trough suggest a ledge with an eroded lip.
    oblique = layer - 0.012 * (forward - 17.0) + phase * 0.035
    ledge = 0.50 * sin(oblique * 26.0) + 0.21 * sin(oblique * 51.0 + 1.2)
    bed_pockets = (
        1.7 * exp(-(((forward - 17.0 - phase * 4.4 - layer * 1.9) / 2.9) ** 2))
        + 1.2 * exp(-(((forward - 30.4 + phase * 3.1 - layer * 2.6) / 2.8) ** 2))
    ) * sin(pi * layer) ** 1.6
    scouring = (
        0.52 * sin(2.15 * forward - 3.6 * layer + phase)
        + 0.18 * sin(4.0 * forward + 8.9 * layer - phase)
    ) * exp(-(((forward - 24.0 + phase * 2.5) / 8.5) ** 2))
    weathering = 0.10 * sin(forward * 3.8 + layer * 9.1 - phase)
    if phase == 0.0:
        # The west wall swells just beyond the entrance turn, exposing a low
        # bench and a high undercut. Its foot remains tied to the lower floor.
        shoulder = -2.40 * exp(-(((forward - 12.9 + 1.1 * layer) / 1.45) ** 2))
        ledge += shoulder * (
            0.55 * exp(-(((layer - 0.27) / 0.13) ** 2))
            + 0.9 * exp(-(((layer - 0.72) / 0.18) ** 2))
        )
    else:
        # Past the landing, the east bed runs out in broad angular shelves.
        terminal = -2.16 * exp(-(((forward - 38.4) / 2.15) ** 2))
        ledge += terminal * sin(pi * layer) ** 1.2
    # Across a joint, one bed shears in and the adjoining face holds its line.
    # The paired crests and offset joints stay coherent across several rows.
    joint = 0.5 + 0.5 * sin(1.48 * forward + 2.1 * layer + phase)
    bedding = 0.5 + 0.5 * cos(38 * oblique - 0.8 * sin(forward * 0.88))
    broken_bed = 0.78 * (bedding**6 - 0.3) * (0.35 + 0.65 * joint)
    fracture = -0.62 * joint**11 * sin(pi * layer) ** 1.2
    return (ledge + bed_pockets + scouring + weathering + broken_bed + fracture) * sin(
        pi * layer / 2
    )


def _wall(forward, toe, spring, side):
    scale = min(1.0, max(0.0, forward - 6) / 7)
    points = []
    for layer in WALL_LAYERS:
        shoulder = 0.14 * layer**3
        if side > 0:
            shoulder *= 0.63
        width = abs(toe) * (1 - shoulder)
        width += scale * _relief(forward, layer, 0.0 if side < 0 else 2.3)
        z = -0.34 + (spring + 0.34) * layer
        z += scale * 0.36 * sin(forward * 0.48 + side * 1.3 + layer * 4.1) * layer
        points.append((side * width, forward, z))
    return points


def _section(forward, width):
    west, east = floor_edges(forward, width)
    crown, spring = _profile(forward)[2:]
    left = _wall(forward, west, spring, -1)
    right = _wall(forward, east, spring, 1)
    scale = min(1.0, max(0.0, forward - 7) / 7)
    cap = []
    for col in range(1, CROWN_STEPS):
        fraction = col / CROWN_STEPS
        wave = sin(pi * fraction) ** 0.66
        x = left[-1][0] + (right[-1][0] - left[-1][0]) * fraction
        spring_z = left[-1][2] + (right[-1][2] - left[-1][2]) * fraction
        z = spring_z + (crown - spring) * wave
        z += (
            scale
            * wave
            * (
                0.68 * sin(7.4 * fraction + forward * 0.34)
                + 0.39 * sin(18.0 * fraction - forward * 0.51)
                + 0.24 * sin(41.9 * fraction + forward * 1.8)
                - 0.57
                * (0.5 + 0.5 * sin(2.4 * forward + fraction * 30)) ** 5
                * sin(pi * fraction)
                - 2.15
                * exp(-(((forward - 12.5 - 5.8 * fraction) / 2.7) ** 2))
                * exp(-(((fraction - 0.20) / 0.25) ** 2))
                - 1.18
                * exp(-(((forward - 15.0 + fraction * 6.0) / 2.1) ** 2))
                * exp(-(((fraction - 0.32) / 0.21) ** 2))
                - 0.92
                * exp(-(((forward - 35.1 - fraction * 4.0) / 1.2) ** 2))
                * sin(pi * fraction) ** 1.5
            )
        )
        cap.append((x, forward, z))
    return left + cap + right[::-1]


def _quad(faces, a, b, c, d, alternate):
    if alternate:
        faces.extend(((a, b, d), (b, c, d)))
    else:
        faces.extend(((a, b, c), (a, c, d)))


def _skin(rows, loop=False, reverse=False):
    """Join successive rows, with shared edges and alternating diagonals."""
    stride = len(rows[0])
    faces = []
    columns = range(stride if loop else stride - 1)
    for row in range(len(rows) - 1):
        for col in columns:
            start = row * stride + col
            end = row * stride + (col + 1) % stride
            _quad(faces, start, end, end + stride, start + stride, (row + col) % 2)
    if reverse:
        faces = [(a, c, b) for a, b, c in faces]
    return [point for row in rows for point in row], faces


def _shell(width):
    stations = sorted(
        {row[0] for row in PROFILE}
        | {SKYLIGHT_FRONT, SKYLIGHT_BACK}
        | {step * 0.625 for step in range(65)}
    )
    sections = [_section(forward, width) for forward in stations]
    # Inward winding. Separate groups let callers give the throat and vault
    # different matte values without duplicating coincident surfaces.
    throat = []
    sidewalls = []
    ceiling = []
    for row in range(len(stations) - 1):
        bounds_skylight = SKYLIGHT_FRONT <= stations[row] < SKYLIGHT_BACK
        for col in range(len(sections[0]) - 1):
            on_crown = CROWN_FIRST <= col < CROWN_LAST
            if on_crown and bounds_skylight:
                continue
            if stations[row] < 10:
                faces = throat
            elif on_crown:
                faces = ceiling
            else:
                faces = sidewalls
            stride = len(sections[0])
            a = row * stride + col
            _quad(faces, a, a + stride, a + stride + 1, a + 1, (row + col) % 2)

    front = stations.index(SKYLIGHT_FRONT)
    back = stations.index(SKYLIGHT_BACK)
    rim = (
        sections[front][CROWN_FIRST:CROWN_LAST]
        + [section[CROWN_LAST] for section in sections[front:back]]
        + sections[back][CROWN_FIRST + 1 : CROWN_LAST + 1][::-1]
        + [section[CROWN_FIRST] for section in sections[front + 1 : back + 1]][::-1]
    )
    points = [point for section in sections for point in section]
    return (
        sections,
        rim,
        {
            "Coast Throat": (points, throat),
            "Fluted Chamber Walls": (points, sidewalls),
            "Chamber Vault": (points, ceiling),
        },
    )


def _aperture(rim, cliff_top):
    center_x, center_y = SKYLIGHT_CENTER
    angles = [atan2(y - center_y, x - center_x) for x, y, _ in rim]
    roof_rows = [rim]
    # The underside breaks on a diagonal plane into the shaft. The rising
    # western lip and steep eastern back wall are visible from the throat.
    for fraction in (0.19, 0.37, 0.56, 0.74, 0.89, 1.0):
        row = []
        for (x, y, z), angle in zip(rim, angles, strict=True):
            gain = 1 + 0.12 * sin(3 * angle + 0.3) + 0.075 * sin(7 * angle - 0.5)
            ragged = 1 + 0.13 * sin(5 * angle + 0.4) + 0.06 * sin(13 * angle)
            east = cos(angle)
            lip_x = center_x + (4.64 - 0.83 * max(0.0, east)) * gain * ragged * east
            lip_y = center_y + 3.63 * gain * sin(angle) + 1.05 * cos(angle)
            lip_z = (
                12.48
                + 2.55 * cos(angle)
                + 0.66 * sin(2 * angle + 0.2)
                + 0.31 * sin(7 * angle)
                + 0.17 * sin(17 * angle)
            )
            fracture = sin(pi * fraction) * (
                0.42 * sin(5 * angle + fraction * 7)
                + 0.38 * sin(15 * angle - fraction * 5)
            )
            row.append(
                (
                    x + (lip_x - x) * fraction,
                    y + (lip_y - y) * fraction,
                    z + (lip_z - z) * fraction + fracture,
                )
            )
        roof_rows.append(row)

    shaft_rows = [roof_rows[-1]]
    for fraction in (0.12, 0.29, 0.46, 0.60, 0.73, 0.85, 0.93, 1.0):
        row = []
        for (x, y, z), angle in zip(roof_rows[-1], angles, strict=True):
            # Preserve the surveyed terrain seam while excavating the lower
            # throat of the shaft into a broad, oblique collapse.
            gain = 1 + 0.12 * sin(3 * angle + 0.3) + 0.075 * sin(7 * angle - 0.5)
            flare = 1 + 0.44 * sin(3 * angle + 2)
            rim_x = center_x + (2.96 * gain + flare) * cos(angle) + 0.59
            rim_y = center_y + (3.24 * gain + flare) * sin(angle) + 0.58
            rim_z = cliff_top + 0.40 + 0.41 * sin(3 * angle)
            scar = sin(pi * fraction) * (
                0.59 * sin(5 * angle + fraction * 2.7)
                + 0.19 * sin(16 * angle + fraction * 3.3)
                - 0.30 * (0.5 + 0.5 * sin(19 * fraction - 2.3 * angle)) ** 5
            )
            row.append(
                (
                    x + (rim_x - x) * fraction + scar * cos(angle),
                    y + (rim_y - y) * fraction + scar * sin(angle),
                    z + (rim_z - z) * fraction,
                )
            )
        shaft_rows.append(row)
    return (
        _skin(roof_rows, loop=True, reverse=True),
        _skin(shaft_rows, loop=True, reverse=True),
        shaft_rows[-1],
    )


def _rear(section):
    # An irregular, slanted backwall: diagonal ribs along the fractured west
    # face and a dark recess behind the last east ledge.
    rows = [section]
    for fraction in (0.14, 0.31, 0.46, 0.66, 0.84):
        row = []
        for x, y, z in section:
            inward = sin(pi * fraction) ** 0.7
            x_back = x * (1 - fraction) - 0.7 * fraction
            z_back = -0.34 + (z + 0.34) * (1 - fraction)
            bed = sin(z_back * 3.5 - x_back * 0.44 + fraction * 1.2)
            rib = 0.91 * sin(x_back * 0.71 + z_back * 0.58)
            rib += 0.46 * sin(x_back * 1.36 - z_back * 0.75)
            pocket = 1.40 * exp(
                -(((x_back - 2.8) / 2.35) ** 2) - ((z_back - 4.3) / 1.85) ** 2
            )
            row.append(
                (
                    x_back + 0.27 * inward * sin(z_back * 1.78 - x_back * 0.58),
                    y + fraction * 2.5 + inward * (0.38 * bed + rib + pocket),
                    z_back + inward * 0.17 * sin(x_back * 0.87 - z_back * 1.33),
                )
            )
        rows.append(row)
    points, triangles = _skin(rows, reverse=True)
    cap = len(points)
    points.append((-0.7, 42.7, -0.34))
    last = cap - len(section)
    triangles.extend(
        (last + index, cap, last + index + 1) for index in range(len(section) - 1)
    )
    return points, triangles


def _collar(section, width, cliff_top):
    # A face between the jambs restores the missing cliff above the opening.
    # Slight cross-bedding changes direction as the existing coastal scars meet.
    rows = [section]
    for fraction in (0.075, 0.19, 0.34, 0.52, 0.71, 0.86, 1.0):
        row = []
        for index, (x, _, z) in enumerate(section):
            if index < CROWN_FIRST:
                target_x = -width / 2 - 0.13
                target_z = cliff_top * index / CROWN_FIRST
            elif index > CROWN_LAST:
                target_x = width / 2 + 0.13
                target_z = cliff_top * (len(section) - 1 - index) / CROWN_FIRST
            else:
                target_x = x * (width / 2 + 0.13) / abs(section[CROWN_LAST][0])
                target_z = cliff_top + 0.17 * sin(index * 0.3)
            target_x += 0.02 * sin(target_z * 1.2)
            y = fraction * (
                0.22 + 0.15 * sin(target_z * 0.8) - 0.18 * sin(target_z * 2.1)
            )
            y *= sin(pi * index / (len(section) - 1))
            row.append(
                (
                    x + (target_x - x) * fraction,
                    y,
                    z + (target_z - z) * fraction,
                )
            )
        rows.append(row)
    return _skin(rows)


def _formation(center, contours, lobes, phase, count=29):
    """Loft a limestone mass through individually authored cross sections."""
    rows = []
    for height, width, depth, drift_x, drift_y in contours:
        row = []
        for index in range(count):
            angle = 2 * pi * index / count
            ridge = 1 + 0.15 * sin(lobes * angle + phase + height * 0.14)
            ridge += 0.10 * sin((lobes + 4) * angle - phase + height * 0.11)
            ridge += 0.12 * sin(3 * angle + height * 0.28)
            row.append(
                (
                    center[0] + drift_x + width * ridge * cos(angle),
                    center[1] + drift_y + depth * ridge * sin(angle),
                    height + min(width, depth) * 0.11 * sin(3 * angle + phase),
                )
            )
        rows.append(row)
    return _skin(rows, loop=True)


def _join_formations(*patches):
    points = []
    faces = []
    for vertices, triangles in patches:
        first = len(points)
        points.extend(vertices)
        faces.extend((a + first, b + first, c + first) for a, b, c in triangles)
    return points, faces


def _fluted_calcite(center, height, radii, lean, phase, root=0.0, hanging=False):
    """Grow a calcite finger along a tilted drip line with sharply creased flutes."""
    direction = -1 if hanging else 1
    rows = []
    for ring in range(28):
        t = ring / 28
        if hanging:
            taper = (1 - t) ** 0.83
        else:
            taper = (1 - t**2.1) ** 0.50
        foot = 0.62 * exp(-12 * t)
        rows.append([])
        for i in range(31):
            angle = 2 * pi * i / 31
            flute_phase = 6 * angle + phase + 1.2 * t + 0.26 * sin(3 * angle + 4 * t)
            channels = (0.5 + 0.5 * cos(flute_phase)) ** 0.23
            ridge = 0.73 + 0.35 * channels + 0.15 * sin(3 * angle + phase)
            lamina = 0.06 * sin(85 * t + 1.8 * sin(2 * angle + phase))
            radius = 0.008 + taper * (ridge + lamina + foot)
            x = center[0] + radii[0] * radius * cos(angle) + lean[0] * t**1.35
            y = center[1] + radii[1] * radius * sin(angle) + lean[1] * t**1.35
            z = root + direction * (
                height * t + min(radii) * taper * 0.11 * sin(angle + phase)
            )
            rows[-1].append((x, y, z))
    points, faces = _skin(rows, loop=True, reverse=hanging)
    tip = len(points)
    points.append((center[0] + lean[0], center[1] + lean[1], root + direction * height))
    last = tip - 31
    cap = [(last + i, last + (i + 1) % 31, tip) for i in range(31)]
    faces.extend([(a, c, b) for a, b, c in cap] if hanging else cap)
    return points, faces


def _fractured_limestone(center, outline, beds, pitch, *, cleave=False):
    """Follow persistent vertical joints through layers of a displaced limestone block."""
    rows = []
    for height, width, depth, drift_x, drift_y in beds:
        row = []
        for i, (x, y, joint) in enumerate(outline):
            bend = 0.092 * sin(height * 2.7 + i * 2.5)
            local_x = width * x + drift_x + joint * bend
            local_y = depth * y + drift_y + joint * bend * 0.55
            face_offset = 0.0
            if cleave:
                # A rotated cap overhangs the far face. Oblique joints break
                # the exposed wall into broad panels with a narrow dropped edge.
                lip = min(1.0, max(0.0, (height - 4.13) / 0.44))
                local_x += lip * (0.52 + 0.89 * y) + 0.31 * joint
                local_y += lip * (0.57 * x - 0.32) - 0.33 * joint
                local_y += (1 - lip) * (0.51 * x + 0.30 * y)
                face_offset = 0.28 * y + 0.38 * joint * (1 - 0.36 * lip)
                face_offset += 0.24 * lip * max(0.0, x + y)
                # The exposed north-east cap is snapped off at a deep joint.
                # The intermediate bed peters out into this recessed face.
                snap = 1.0 if i == 3 else 0.45 if i == 4 else 0.0
                joint_foot = exp(-(((height - 3.12) / 1.12) ** 2))
                local_x -= snap * (1.12 * lip + 0.84 * joint_foot)
                local_y += snap * (0.36 * lip + 0.38 * joint_foot)
                face_offset -= snap * (0.57 * lip + 0.28 * joint_foot)
                bed_end = exp(-(((height - 1.96) / 0.34) ** 2)) * max(0.0, y)
                local_x -= 0.71 * bed_end
                face_offset -= 0.38 * bed_end

            row.append(
                (
                    center[0] + local_x,
                    center[1] + local_y,
                    height
                    + pitch[0] * local_x
                    + pitch[1] * local_y
                    + joint * 0.073
                    + face_offset,
                )
            )
        rows.append(row)
    points, faces = _skin(rows, loop=True)
    offset = len(points) - len(outline)
    cap = len(points)
    points.append(
        tuple(sum(point[i] for point in rows[-1]) / len(outline) for i in range(3))
    )
    faces.extend(
        (offset + i, offset + (i + 1) % len(outline), cap) for i in range(len(outline))
    )
    return points, faces


def _skylight_flowstone():
    # Offset cap over one high joint face. The outline carries long flat breaks
    # and short setbacks, with skirts confined to the slumped western foot.
    outline = (
        (0.93, -0.29, -0.23),
        (0.97, -0.10, 0.15),
        (0.75, 0.04, -0.83),
        (0.77, 0.48, 0.32),
        (0.72, 0.79, -0.20),
        (0.41, 0.97, 0.15),
        (-0.51, 0.91, -0.57),
        (-0.91, 0.49, 0.30),
        (-0.97, -0.06, 0.17),
        (-0.73, -0.70, -0.24),
        (-0.22, -0.88, 0.34),
        (0.26, -0.83, -0.47),
        (0.62, -0.63, 0.22),
        (0.73, -0.41, -0.45),
    )
    capstone = _fractured_limestone(
        (-6.25, 28.00),
        outline,
        (
            (-0.50, 3.1, 3.7, -0.12, -0.10),
            (0.35, 3.2, 3.8, -0.21, -0.14),
            (0.63, 3.08, 3.57, -0.18, -0.11),
            (1.26, 2.52, 3.12, -0.31, -0.13),
            (1.70, 2.51, 2.95, -0.18, -0.12),
            (1.96, 2.53, 2.92, -0.05, -0.07),
            (2.18, 2.27, 2.63, -0.05, 0.17),
            (2.80, 2.12, 2.57, -0.16, 0.24),
            (3.37, 2.24, 2.69, -0.31, 0.16),
            (3.85, 2.37, 2.87, -0.26, 0.12),
            (4.09, 2.43, 2.93, -0.21, 0.15),
            (4.28, 2.58, 3.02, 0.02, 0.02),
            (4.46, 2.93, 3.30, 0.17, 0.00),
            (4.83, 2.87, 3.31, 0.23, 0.03),
            (4.89, 2.72, 3.22, 0.12, 0.04),
        ),
        (-0.065, 0.105),
        cleave=True,
    )
    apron = _fractured_limestone(
        (-8.70, 23.93),
        outline,
        (
            (-0.45, 2.70, 2.60, 0.12, -0.45),
            (0.38, 2.71, 2.66, 0.18, -0.33),
            (0.65, 2.80, 2.60, 0.16, -0.26),
            (0.81, 2.47, 2.44, 0.09, -0.12),
            (1.02, 2.14, 2.05, 0.11, 0.05),
            (1.36, 2.17, 1.96, 0.06, 0.10),
            (1.63, 1.97, 1.84, 0.00, 0.21),
            (1.79, 1.79, 1.21, -0.07, 0.26),
            (2.04, 1.71, 1.16, -0.11, 0.60),
            (2.24, 1.37, 1.05, -0.22, 0.80),
        ),
        (-0.18, 0.10),
    )
    spall = _fractured_limestone(
        (-4.16, 24.80),
        outline[3:] + outline[:3],
        (
            (-0.39, 1.20, 1.17, 0.10, -0.12),
            (0.25, 1.27, 1.17, 0.10, -0.10),
            (0.79, 1.02, 1.08, -0.10, -0.07),
            (1.03, 0.86, 0.88, -0.25, 0.16),
            (1.18, 0.52, 0.79, -0.46, 0.23),
        ),
        (0.23, -0.21),
    )
    chips = [
        _fractured_limestone(
            (x, y),
            outline[index:] + outline[:index],
            (
                (-0.22, width * 0.81, depth * 0.89, 0.0, 0.0),
                (0.15, width, depth, -0.08, -0.09),
                (height * 0.76, width * 0.88, depth * 0.79, -0.09, 0.11),
                (height, width * 0.52, depth * 0.65, -0.22, 0.17),
            ),
            pitch,
        )
        for x, y, width, depth, height, index, pitch in (
            (-7.06, 21.92, 1.41, 0.77, 0.53, 7, (-0.28, 0.04)),
            (-8.17, 21.28, 0.74, 0.63, 0.37, 3, (0.12, 0.10)),
            (-5.85, 22.21, 0.84, 0.57, 0.47, 5, (-0.13, -0.25)),
        )
    ]
    return _join_formations(capstone, apron, spall, *chips)


def _roof_at(east, forward, width):
    section = _section(forward, width)
    crown = section[CROWN_FIRST : CROWN_LAST + 1]
    for left, right in pairwise(crown):
        if left[0] <= east <= right[0]:
            t = (east - left[0]) / (right[0] - left[0])
            return left[2] + (right[2] - left[2]) * t
    return min(crown[0][2], crown[-1][2])


def _ceiling_ribbon(center, length, angle, depth, phase, width):
    """A thin folded drapery hanging from a meandering seam in the rock roof."""
    rows = []
    for strip in range(41):
        s = strip / 40
        along = length * (s - 0.5)
        fold = 0.12 * sin(16 * s + phase) + 0.045 * sin(38 * s - phase)
        x = center[0] + along * cos(angle) - fold * sin(angle)
        y = center[1] + along * sin(angle) + fold * cos(angle)
        roof = _roof_at(x, y, width) + 0.23
        drop = (
            depth
            * (0.045 + 0.955 * sin(pi * s) ** 0.6)
            * (
                0.48
                + 0.48 * (0.5 + 0.5 * sin(15 * s + phase)) ** 1.4
                + 0.15 * sin(32 * s + phase)
            )
        )

        section = []
        for weight, side in (
            (0.0, 0.042),
            (0.48, 0.036),
            (0.84, 0.025),
            (1.0, 0.0),
            (0.84, -0.025),
            (0.48, -0.036),
            (0.0, -0.042),
        ):
            fold_drift = 0.11 * weight * sin(19 * s + phase) + side
            section.append(
                (
                    x - fold_drift * sin(angle),
                    y + fold_drift * cos(angle),
                    roof - weight * drop,
                )
            )
        rows.append(section)
    return _skin(rows, loop=True)


def _lip_calcite(width):
    ribbons = (
        ((-2.17, 11.66), 2.25, 0.13, 1.17, 0.53),
        ((-2.90, 12.20), 2.96, 0.39, 1.67, 3.61),
        ((-5.38, 14.37), 3.47, 0.50, 2.05, 2.19),
        ((3.44, 12.32), 2.04, -0.55, 1.11, 2.48),
        ((5.86, 14.25), 3.46, -0.28, 1.54, 1.03),
        ((-7.0, 23.60), 2.68, 0.54, 2.24, 0.05),
    )
    pendants = (
        ((-3.48, 12.45), 1.46, (0.21, 0.21), (0.19, 0.26), 0.61),
        ((-3.89, 12.93), 1.07, (0.16, 0.18), (-0.14, 0.29), 2.52),
        ((-4.33, 13.25), 1.94, (0.21, 0.24), (0.04, -0.41), 1.69),
        ((-4.82, 13.95), 1.39, (0.19, 0.18), (0.25, 0.14), 3.17),
        ((-5.28, 14.45), 0.84, (0.13, 0.16), (0.06, 0.17), 3.85),
        ((3.87, 13.06), 1.16, (0.18, 0.21), (-0.20, 0.14), 0.63),
        ((4.39, 13.14), 1.42, (0.13, 0.17), (0.15, -0.27), 2.01),
        ((4.79, 13.83), 0.83, (0.23, 0.21), (0.25, 0.02), 3.34),
        ((-7.62, 23.38), 2.52, (0.32, 0.28), (0.42, 0.32), 1.52),
        ((-7.98, 24.07), 1.74, (0.18, 0.26), (0.36, 0.04), 4.21),
    )
    panels = [_ceiling_ribbon(*panel, width) for panel in ribbons]
    for center, height, radii, lean, phase in pendants:
        root = _roof_at(*center, width) + 0.22
        panels.append(
            _fluted_calcite(center, height, radii, lean, phase, root, hanging=True)
        )
    return _join_formations(*panels)


def _formations():
    return {
        "Skylight Flowstone": _skylight_flowstone(),
        "West Scoured Piers": _formation(
            (-10.2, 16.5),
            (
                (-0.38, 2.06, 2.71, 0.0, -0.20),
                (1.30, 2.30, 2.62, -0.29, -0.08),
                (2.60, 1.82, 2.83, -0.70, 0.0),
                (3.52, 1.59, 2.12, -0.72, 0.42),
                (4.66, 1.17, 1.53, -0.72, 0.63),
                (5.59, 1.34, 1.62, -0.57, 0.88),
                (6.87, 1.47, 1.81, -0.69, 0.91),
                (8.13, 1.66, 1.58, -0.66, 0.95),
                (9.50, 2.23, 1.74, -0.62, 1.0),
                (11.32, 2.54, 1.67, -0.60, 1.0),
            ),
            6,
            2.4,
        ),
        "Hanging Stone Drapery": _formation(
            (-8.65, 30.6),
            (
                (5.73, 0.03, 0.04, 0.78, -0.20),
                (6.02, 0.29, 0.35, 0.75, -0.31),
                (6.55, 0.51, 0.51, 0.61, -0.32),
                (7.83, 0.59, 0.88, 0.50, -0.26),
                (8.48, 0.78, 1.37, 0.38, -0.18),
                (9.04, 0.93, 1.80, 0.31, -0.10),
                (9.71, 1.30, 2.16, 0.28, 0.0),
                (10.86, 1.58, 2.57, 0.10, 0.06),
                (12.05, 1.91, 2.79, 0.03, 0.18),
                (13.82, 2.16, 2.71, -0.21, 0.24),
            ),
            5,
            4.1,
        ),
        "Rear Water Table Mass": _formation(
            (-7.30, 36.4),
            (
                (-0.35, 2.43, 3.26, -0.40, 0.0),
                (0.77, 2.77, 2.70, -0.36, 0.0),
                (1.02, 2.89, 2.66, -0.33, 0.20),
                (1.36, 2.48, 2.17, -0.50, 0.52),
                (2.18, 2.10, 1.96, -0.61, 0.71),
                (2.44, 1.77, 1.70, -0.66, 0.79),
                (3.12, 1.83, 1.42, -0.80, 0.92),
                (3.31, 1.53, 1.39, -0.82, 1.03),
                (4.18, 1.12, 1.16, -0.95, 1.03),
                (4.31, 0.12, 0.08, -0.98, 1.26),
            ),
            5,
            1.81,
        ),
    }


def _world(point, survey):
    east, north = survey["heading"]
    length = hypot(east, north)
    east, north = east / length, north / length
    origin_x, origin_y = survey["mouth"]
    x, forward, z = point
    return (
        origin_x + north * x + east * forward,
        origin_y - east * x + north * forward,
        survey["floor_z"] + z,
    )


def _compact(points, triangles, survey):
    """Remove vertices belonging to other material groups in the same shell."""
    indices = sorted({index for triangle in triangles for index in triangle})
    remap = {source: target for target, source in enumerate(indices)}
    return (
        [_world(points[index], survey) for index in indices],
        [tuple(remap[index] for index in triangle) for triangle in triangles],
    )


def skylight_rim(survey):
    """Return the upper rim in Via world axes for authoring the terrain cut."""
    _, bound, _ = _shell(survey.get("width", 4.0))
    _, _, rim = _aperture(bound, survey.get("cliff_top_z", 21.5) - survey["floor_z"])
    return [_world(point, survey) for point in rim]


def build_shell(survey):
    """Return named collision meshes as (world vertices, triangle indices)."""
    width = survey.get("width", 4.0)
    cliff_top = survey.get("cliff_top_z", 21.5) - survey["floor_z"]
    sections, bound, surfaces = _shell(width)
    vault, shaft, _ = _aperture(bound, cliff_top)
    surfaces.update(
        {
            "Scoured Skylight Vault": vault,
            "Open Solution Shaft": shaft,
            "Rear Bedding Closure": _rear(sections[-1]),
            "Coastal Cliff Collar": _collar(sections[0], width, cliff_top),
        }
    )
    surfaces.update(_formations())
    surfaces["Hanging Stone Drapery"] = _join_formations(
        surfaces["Hanging Stone Drapery"], _lip_calcite(width)
    )
    return {
        name: _compact(points, triangles, survey)
        for name, (points, triangles) in surfaces.items()
    }
