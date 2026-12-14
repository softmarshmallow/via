"""A tidal salt store, offset loading bridge and rainwater discharge."""

from math import atan, degrees, hypot

from kit import lamp

# These seats miss two mooring lines. The landing aligns with one existing cap.
# Width runs west and local depth runs south from y = -25 m.
SEATS = {
    "ne": (-4, 1),
    "keel": (0, 1),
    "nw": (4, 1),
    "east": (-4, 4),
    "west": (4, 5),
    "se": (-4, 7),
    "stern": (1, 7),
    "sw": (4, 7),
}


def store(scene, step):
    f = scene.at("salt", -46, -25, 2, 180)
    points = [f.world((x, y, 0)) for x, y in SEATS.values()]
    # Pads are under one metre wide, centred on grid vertices. The minimum
    # over the adjoining four cells bounds either choice of terrain diagonal.
    samples = [
        (round(x * 1000) + dx, round(y * 1000) + dy)
        for x, y, _ in points
        for dx in (-1000, 0, 1000)
        for dy in (-1000, 0, 1000)
    ]
    levels = step.ground(*zip(*samples))
    for i, (key, (x, y)) in enumerate(SEATS.items()):
        pile = f.child("pile/" + key, x, y)
        block = levels[9 * i : 9 * i + 9]
        bottom = round(float(block[4]) - 2, 5)
        low = round(float(min(block)) - 2 - 0.102, 5)
        if bottom >= -1:
            raise ValueError(
                f"Salt pile {key} has no seat below tide. Measure the bank."
            )
        pile.box(
            "pad",
            "rock",
            (0, 0, (bottom + 0.266 + low) / 2),
            (0.906, 0.864, bottom + 0.266 - low),
            True,
        )
        pile.box(
            "leg",
            "oak",
            (0, 0, (bottom - 0.128) / 2),
            (0.459, 0.46, -bottom - 0.66),
            True,
        )
        for i, h in enumerate((-0.66, -1.72, -2.21)):
            if h - 0.11 > bottom + 0.266:
                pile.box("hoop" + str(i), "iron", (0, 0, h), (0.488, 0.489, 0.137))
        pile.box("cap", "buff", (0, 0, -0.266), (0.732, 0.748, 0.256), True)
        pile.box("flashing", "gunmetal", (0, 0, -0.118), (0.767, 0.789, 0.04))
        pile.box("seat", "oak", (0, 0, -0.032), (0.679, 0.701, 0.132), True)
    # The three long runners sit at 34 mm above quay level.
    for k, x in enumerate((-4, 0, 4)):
        f.box("runner" + str(k), "timber", (x, 4, 0.124), (0.342, 7.661, 0.18))
    # Butt the two short ties between the three long runners.
    for side in (-1, 1):
        f.box(
            "stern_tie" + str(side), "oak", (side * 2, 7, 0.124), (3.658, 0.473, 0.18)
        )
    for side in (-1, 1):
        outer = f.child("brace" + str(side), side * 4, 0)
        for j, y in enumerate((1, 7)):
            outer.beam(str(j), "timber", (0, y, -1.964), (0, 4, 0.012), 0.241)
        f.beam(
            "knee" + str(side),
            "timber",
            (side * 4, 1, -1.386),
            (side * 4, -0.31, 0.035),
            0.226,
        )
        f.beam(
            "bow" + str(side), "oak", (0, 1, -1.605), (side * 3.957, 1, -0.097), 0.184
        )
    # Closely spaced joists support the cantilever. A single flat collision deck spans them.
    for j in range(15):
        f.box(
            "joist" + str(j),
            "oak",
            (0, -0.202 + j * 0.568, 0.283),
            (9.616, 0.166, 0.138),
        )
    f.box("deck", "proxy", (0, 3.706, 0.411), (9.562, 8.456, 0.118), True)
    for j in range(32):
        f.box(
            "plank" + str(j),
            "timber" if j % 5 else "oak",
            (0, -0.390 + j * 0.264, 0.411),
            (9.562, 0.257, 0.118),
        )
    for i in (-1, 1):
        f.rail(
            "guard" + str(i),
            (i * 4.67, -0.385, 0.47),
            (i * 4.67, 7.778, 0.47),
            h=0.94,
            spacing=0.61,
        )
        f.box("edge" + str(i), "rust", (i * 4.775, 3.694, 0.326), (0.136, 8.481, 0.221))
    f.box("waterline", "oxide", (0, -0.518, 0.26), (9.669, 0.137, 0.287))
    for j in range(15):
        f.box(
            "bolt" + str(j),
            "iron",
            ((j - 7) * 0.64, -0.603, 0.274),
            (0.087, 0.071, 0.099),
        )
    approach = f.child("loading", 0.15, 0)
    # Bridge the cap and the sill without erasing a single cap or adding a second lid.
    for i, (a, b, z) in enumerate(
        ((-1.475, -0.55, 0.309), (-2.121, -1.476, 0.283), (-2.523, -2.122, 0.135))
    ):
        approach.box(
            "step" + str(i), "oak", (0, (a + b) / 2, z - 0.063), (1.826, b - a, 0.126)
        )
        for side in (-1, 1):
            approach.box(
                f"strap{i}_{side}",
                "brass",
                (0.75 * side, (a + b) / 2, z + 0.014),
                (0.102, b - a - 0.01, 0.028),
            )
    # A physical incline carries the capsule across the raised capping.
    approach.box(
        "ramp",
        "proxy",
        (0, -1.612, 0.177),
        (1.826, hypot(2.28, 0.47), 0.121),
        True,
        pitch=degrees(atan(0.47 / 2.28)),
    )
    for side in (-1, 1):
        approach.beam(
            "string" + str(side),
            "gunmetal",
            (0.85 * side, -1.563, 0.162),
            (0.85 * side, -0.396, 0.234),
            0.12,
            0.143,
        )
    room = f.child("house", 0, 0.855, 0.47)
    for side in (-1, 1):
        room.box(
            "sill" + str(side),
            "brick",
            (2.802 * side, 3.134, 0.271),
            (2.554, 6.266, 0.542),
            True,
        )
        room.box(
            "tar" + str(side),
            "iron",
            (2.811 * side, 3.119, 0.581),
            (2.635, 6.348, 0.078),
        )
        room.box(
            "foot" + str(side),
            "gunmetal",
            (side * 0.752, -0.011, 0.212),
            (1.462, 0.105, 0.379),
        )
        room.box(
            "handle" + str(side),
            "iron",
            (side * 0.188, -0.081, 1.461),
            (0.153, 0.168, 0.442),
        )
        for j in range(3):
            room.box(
                f"hinge{side}_{j}",
                "iron",
                (side * 1.34, -0.156, 0.882 + 1.22 * j),
                (0.641, 0.115, 0.147),
            )
            room.box(
                f"stop{side}_{j}",
                "brass",
                (side * 1.087, -0.221, 0.882 + 1.22 * j),
                (0.074, 0.029, 0.076),
            )
        room.beam(
            "tie" + str(side),
            "timber",
            (side * 1.58, -0.44, 3.99),
            (-0.61, -0.44, 5.918),
            0.168,
        )
        room.beam(
            "lintel" + str(side),
            "oak",
            (side * 3.81, -0.203, 3.951),
            (side * 1.633, -0.203, 2.364),
            0.135,
        )
        room.post(
            "chain" + str(side), "iron", side * 1.401, -0.233, 4.136, 0.029, 0.766
        )
    for j in range(5):
        room.box(
            f"rear{j}", "oak", (-3.74 + j * 1.87, 6.246, 2.17), (0.187, 0.212, 4.234)
        )
        for i in range(6):
            room.box(
                f"rearvent{j}_{i}",
                "timber",
                (-3.27 + j * 1.66, 6.229, 1.88 + i * 0.213),
                (0.812, 0.194, 0.102),
                pitch=-21,
            )
    room.box("ledger", "oak", (0, 6.264, 1.598), (8.072, 0.223, 0.265))
    room.box("west_sill", "brick", (0, 6.054, 0.301), (3.05, 0.312, 0.602), True)
    room.box("end", "oxide", (0, 6.103, 2.426), (8, 0.228, 3.664), True)
    for i in (-1, 1):
        room.box(
            "wing" + str(i),
            "brick",
            (i * 2.753, 0.142, 2.421),
            (2.508, 0.284, 3.602),
            True,
        )
        room.box(
            "return" + str(i),
            "sienna",
            (i * 3.91, 3.129, 2.412),
            (0.188, 5.878, 3.584),
            True,
        )
        g = room.child("elevation" + str(i), 4 * i, 3.166, 0, i * 90)
        for j in range(6):
            u = j - 2.5
            g.box("stud" + str(j), "oak", (u, -0.082, 2.43), (0.117, 0.176, 3.776))
            g.box(
                "light" + str(j),
                "glass",
                (u + 0.47, -0.031, 2.624),
                (0.756, 0.099, 1.799),
            )
            for k in range(6):
                g.box(
                    f"blind{j}_{k}",
                    "timber",
                    (u + 0.47, -0.129, 1.925 + 0.286 * k),
                    (0.784, 0.168, 0.138),
                    pitch=26,
                )
        g.box("ledger", "oak", (0, -0.101, 1.661), (6.128, 0.203, 0.172))
        room.box(
            "shutter" + str(i),
            "navy",
            (i * 0.744, 0.197, 1.978),
            (1.479, 0.118, 3.948),
            True,
        )
        for j in range(6):
            room.box(
                f"slat{i}_{j}",
                "sage",
                (i * (0.13 + j * 0.244), 0.118, 1.794),
                (0.229, 0.081, 3.555),
            )
        for j in range(3):
            room.box(
                f"rail{i}_{j}",
                "oak",
                (i * 0.751, 0.021, 0.88 + j * 1.22),
                (1.44, 0.133, 0.136),
            )
        room.beam(
            "cross" + str(i),
            "buff",
            (i * 0.123, -0.088, 1),
            (i * 1.345, -0.088, 3.34),
            0.104,
        )
        room.box(
            "post" + str(i), "timber", (i * 1.614, -0.117, 2.096), (0.224, 0.426, 4.192)
        )
        lamp(room.child("light" + str(i), i * 2.398, -0.491), 0, 0, 2.126, True)
        # Twin roof planes meet off centre over the hoisting bay.
        width = 4.496 + i * 0.61
        room.box(
            "roof" + str(i),
            "slate",
            (-0.61 + i * width / 2, 3.016, 5.194),
            (hypot(width, 2.38), 7.294, 0.188),
            roll=-i * degrees(atan(2.38 / width)),
        )
        for j in range(15):
            y = -0.471 + j * 0.495
            room.beam(
                f"seam{i}_{j}",
                "gunmetal",
                (-0.61, y, 6.49),
                (i * 4.492, y, 4.119),
                0.08,
                0.072,
            )
        room.box("eave" + str(i), "oak", (i * 4.4, 3.016, 3.966), (0.166, 7.313, 0.211))
        room.box(
            "gutter" + str(i), "iron", (i * 4.576, 3.016, 3.942), (0.184, 7.33, 0.155)
        )
        room.post("leader" + str(i), "gunmetal", i * 4.374, 0.421, -0.716, 0.099, 4.676)
        room.beam(
            "spout" + str(i),
            "iron",
            (i * 4.374, 0.421, -0.59),
            (i * 5.19, 0.421, -0.862),
            0.178,
        )
        room.beam(
            "throat" + str(i),
            "iron",
            (i * 4.38, 0.421, 3.84),
            (i * 4.578, 0.421, 3.971),
            0.16,
        )
        room.beam(
            "fascia" + str(i),
            "cream",
            (-0.61, -0.65, 6.386),
            (i * 4.53, -0.65, 4.0),
            0.132,
            0.166,
        )
        for j in range(7):
            room.box(
                f"vent{i}_{j}",
                "oak",
                (i * 3.282, -0.057, 1.212 + 0.237 * j),
                (1.039, 0.142, 0.142),
                pitch=19,
            )
    for j, y in enumerate((0.092, 6.076)):
        room.prism(
            "gable" + str(j),
            "brick",
            [(-4.23, 4.122), (4.23, 4.122), (-0.61, 6.377)],
            0.223,
            y,
        )
    room.box("ridge", "oxide", (-0.61, 3.018, 6.463), (0.214, 7.567, 0.188))
    room.box("header", "oak", (0, -0.083, 4.044), (8.44, 0.328, 0.326))
    room.box("plate", "navy", (0, -0.251, 3.671), (3.74, 0.173, 0.612))
    room.sign("S A L T    0 4", (0, -0.351, 3.679), 0.32)
    room.box("hoist", "timber", (-0.61, -0.679, 5.39), (0.273, 3.408, 0.282))
    room.beam("prop", "oak", (-0.61, -0.27, 4.14), (-0.61, -1.936, 5.306), 0.169)
    room.box(
        "sheave",
        "brass",
        (-0.61, -2.199, 5.271),
        (0.427, 0.136, 0.427),
        roll=90,
        shape="round",
    )
    room.post("fall", "oak", -0.61, -2.318, 3.774, 0.031, 1.619)
    room.post("block", "iron", -0.61, -2.318, 3.603, 0.134, 0.249, shape="nut")
