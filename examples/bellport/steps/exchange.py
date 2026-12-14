"""Guild stonework and shop fittings above the old public arcade."""

from math import cos, pi, sin

from stone import acanthus, archivolt, bracket, compass, cornice


def rail_light(g, x, z):
    # Pairs of lancets share a mullion. The oculus closes the triangle over them.
    f = g.child("pair", x, 0, z)
    for sign in (-1, 1):
        u = sign * 0.575
        f.prism(
            "pane" + str(sign),
            "glass",
            [
                (u - 0.53, 0),
                (u + 0.53, 0),
                (u + 0.53, 2.68),
                (u + 0.397, 3),
                (u, 3.497),
                (u - 0.397, 3),
                (u - 0.53, 2.68),
            ],
            0.11,
            -0.124,
        )
        for k in (-1, 0, 1):
            f.box(
                f"cames{sign}_{k}",
                "gunmetal",
                (u + 0.29 * k, -0.191, 1.37),
                (0.036, 0.048, 2.74),
            )
        for k in range(1, 4):
            f.box(
                f"bar{sign}_{k}", "brass", (u, -0.205, k * 0.68), (1.08, 0.062, 0.047)
            )
        for k in (-1, 1):
            f.beam(
                f"spring{sign}_{k}",
                "chalk",
                (u + 0.54 * k, -0.245, 2.67),
                (u + 0.413 * k, -0.245, 3.03),
                0.131,
                0.1,
            )
            f.beam(
                f"point{sign}_{k}",
                "chalk",
                (u + 0.413 * k, -0.245, 3.03),
                (u, -0.245, 3.55),
                0.141,
                0.114,
            )
        archivolt(
            f.child("foil" + str(sign), u, -0.236),
            0.214,
            2.83,
            0.131,
            0.083,
            7,
            joint=0.006,
        )
        f.box(
            "stile" + str(sign), "cut", (sign * 1.2, -0.16, 1.406), (0.18, 0.268, 2.89)
        )
    f.box("pier", "chalk", (0, -0.244, 1.42), (0.136, 0.234, 2.84))
    for k in (-1, 0, 1):
        f.box("neck" + str(k), "buff", (k * 1.19, -0.277, 2.696), (0.244, 0.24, 0.139))
        f.box("plinth" + str(k), "cut", (k * 1.19, -0.253, 0.178), (0.267, 0.29, 0.36))
    compass(f.child("rose", 0, -0.328, 3.62), 0.459, "indigo", "chalk")
    archivolt(f.child("hood", 0, -0.225), 1.297, 2.882, 0.296, 0.189, 13)
    archivolt(f.child("label", 0, -0.24), 1.488, 2.882, 0.36, 0.071, 17, "buff")


def hall_finish(f):
    cornice(f.child("eaves", 0, -0.075, 11.03), 21.55, 0.486, 0.358)
    cornice(f.child("sill", 0, -0.21, 5.06), 21.65, 0.387, 0.32)
    for i in range(7):
        x = (i - 3) * 3.56
        g = f.child("pier" + str(i), x, 0)
        acanthus(g.child("leaves", 0, 0, 2.578), 0.34)
        for j, z in enumerate((0.5, 0.63, 2.28, 2.363)):
            g.post("brace" + str(j), "iron", 0, 0, z, 0.337, 0.051)
        g.post("base", "marl", 0, 0, 0.22, 0.477, 0.092)
        for j in range(8):
            k = g.child(f"fillet{j}", 0, 0, 0, 45 * j)
            k.box("fillet", "buff", (0, -0.3, 1.426), (0.044, 0.044, 1.54))
        bracket(g.child("bracket", 0, -0.23, 4.24), 0.46, 0.516, 0.724)
        if i in (0, 6):
            g.box("end", "cut", (0, -0.15, 8.38), (0.422, 0.41, 5.88))
            for j in range(5):
                g.box(
                    f"corner{j}",
                    "buff",
                    (0, -0.225, 5.99 + j * 1.097),
                    (0.64, 0.343, 0.49),
                )
        if i == 6:
            continue
        bay = f.child("bay" + str(i), x + 1.78, 0)
        archivolt(bay.child("return", 0, -0.328), 1.434, 3.14, 0.222, 0.126, 13)
        archivolt(bay.child("facing", 0, -0.381), 1.566, 3.14, 0.176, 0.145, 17, "buff")
        rail_light(bay, 0, 6.17)
        for sign in (-1, 1):
            bracket(
                bay.child("foot" + str(sign), sign * 1.034, -0.242, 5.6),
                0.191,
                0.356,
                0.172,
            )
            bay.box(
                "pier" + str(sign),
                "buff",
                (1.414 * sign, -0.103, 7.86),
                (0.146, 0.27, 4.356),
            )
            bay.box(
                "groove" + str(sign),
                "chalk",
                (1.414 * sign, -0.266, 7.886),
                (0.066, 0.067, 4.156),
            )
        bay.box("awning_pin", "brass", (1.62, -0.528, 9.24), (0.85, 0.095, 0.088))
        bay.prism(
            "tail", "madder", [(1.31, 5.49), (1.62, 5.04), (1.93, 5.49)], 0.08, -0.45
        )
        compass(bay.child("company", 1.62, -0.507, 6.367), 0.233, "oxide", "cream")
        # The raised freight doors and position of the lamps remain independent.
        for k in (-1, 1):
            for j in range(4):
                bay.box(
                    f"board{k}_{j}",
                    "timber",
                    (k * (0.154 + 0.287 * j), 3.57, 1.28),
                    (0.276, 0.122, 2.56),
                )
            for j in range(3):
                bay.box(
                    f"hinge{k}_{j}",
                    "iron",
                    (0.582 * k, 3.477, 0.34 + j * 0.93),
                    (1.11, 0.074, 0.116),
                )
        bay.box("stone", "buff", (0, 3.31, 0.097), (2.74, 0.54, 0.194))
        bay.box("hood", "oak", (0, 3.404, 3.357), (3.45, 0.55, 0.188))
        for j in range(5):
            bay.box(
                "screen" + str(j),
                "timber",
                (0, 3.554, 3.571 + j * 0.266),
                (3.37, 0.23, 0.098),
                pitch=-26,
            )


def bell_finish(f, w, h, clock):
    for j in range(4):
        g = f.child(f"axis{j}", 0, 0, 0, j * 90).child("face", 0, -w / 2)
        if clock:
            dial = g.child("dial", 0, -0.284, h - 2.72)
            dial.box(
                "pin",
                "brass",
                (0, -0.155, 0),
                (0.353, 0.353, 0.17),
                pitch=90,
                shape="round",
            )
            for i in range(60):
                a = i * pi / 30
                if i % 5:
                    dial.box(
                        f"minute{i}",
                        "brass",
                        (1.484 * cos(a), -0.034, 1.484 * sin(a)),
                        (0.087, 0.054, 0.045),
                        roll=i * 6,
                    )
            for sign in (-1, 1):
                for k in (-1, 1):
                    compass(
                        dial.child(
                            f"spandrel{sign}_{k}", sign * 1.645, 0.084, k * 1.784
                        ),
                        0.316,
                    )
                g.box(
                    f"groove{sign}",
                    "buff",
                    (sign * 1.93, -0.056, h - 7.67),
                    (0.197, 0.36, 4.388),
                )
                g.box(
                    f"slot{sign}",
                    "navy",
                    (sign * 0.54, -0.067, h - 7.34),
                    (0.59, 0.176, 2.99),
                )
                for i in range(7):
                    g.box(
                        f"louvre{sign}_{i}",
                        "timber",
                        (sign * 0.54, -0.171, h - 8.614 + i * 0.41),
                        (0.549, 0.206, 0.18),
                        pitch=25,
                    )
        else:
            g.box("blind", "buff", (0, -0.08, 8.462), (2.943, 0.216, 7.54))
            archivolt(g.child("blind_arch", 0, -0.151), 1.274, 11.54, 0.287, 0.221, 11)
            compass(g.child("star", 0, -0.211, 10.71), 0.97)
            for sign in (-1, 1):
                g.box(
                    "groove" + str(sign),
                    "cut",
                    (1.382 * sign, -0.229, 7.14),
                    (0.22, 0.246, 8.84),
                )
        for i in range(6):
            bracket(
                g.child("console" + str(i), (i - 2.5) * 0.626, -0.118, h - 0.821),
                0.264,
                0.442,
                0.544,
            )
        # The bell house gives its north and south rails both corners.
        # The cloth hall keeps its separately authored projecting mouldings.
        for name, mat, outset, level, extra, depth, height in (
            ("drip", "cut", .129, .019, .47, .68, .137),
            ("frieze", "brass", .14, 3.919, .64, .357, .095),
            ("eave", "copper", .087, 4.111, .67, .457, .131),
        ):
            length = w + extra if clock else w + 2*outset + (depth if j%2 == 0 else -depth)
            g.box(name, mat, (0, -outset, h + level), (length, depth, height))
        # Rolled seams follow the square roof to its finial.
        for i in range(-2, 3):
            f.child("seam" + str(j) + "_" + str(i), 0, 0, 0, 90 * j).beam(
                "roll",
                "copper",
                (i * 1.18, -2.543, h + 4.107),
                (0, 0, h + 8.614),
                0.094,
            )
    f.post("neck", "brass", 0, 0, h + 8.13, 0.39, 0.122)
    f.box("arm", "iron", (0, 0, h + 9.623), (2.25, 0.068, 0.081))
    f.prism(
        "vane", "brass", [(0.46, h + 9.63), (1.16, h + 9.666), (0.46, h + 10.28)], 0.095
    )
    f.box("tail", "oxide", (-0.91, 0, h + 9.644), (0.436, 0.066, 0.288))
