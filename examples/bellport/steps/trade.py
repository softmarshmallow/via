"""Trade fittings and building-specific joinery."""

from math import cos, sin

from fronts import roof, window
from kit import canopy, crate, lamp, pot


def barrel(g):
    g.post("staves", "timber", 0, 0, 0, 0.39, 0.98, True)
    for i in range(3):
        g.post(f"band{i}", "iron", 0, 0, 0.094 + 0.39 * i, 0.41, 0.063)
    g.post("plug", "oak", 0, 0, 0.98, 0.12, 0.038)


def inn(f):
    # An L plan. Shorter cross wing dies into the long wall below its eaves.
    for i, (x, y, w, d, h) in enumerate(
        ((0, 0, 17, 8, 10.5), (-5.1, 8, 6.8, 11, 7.13))
    ):
        g = f.child(f"wing{i}", x, y)
        g.box("foundation", "ashlar", (0, d / 2, 0.21), (w, d, 0.42), True)
        if not i:
            g.box(
                "front", "cream", (0, 0.18, (h + 0.42) / 2), (w, 0.36, h - 0.42), True
            )
        g.box("back", "cream", (0, d - 0.18, (h + 0.42) / 2), (w, 0.36, h - 0.42), True)
        for side in (-1, 1):
            g.box(
                str(side),
                "ochre",
                (w * 0.5 * side, d * 0.5, h / 2),
                (0.29, d - 0.1, h),
                True,
            )
            for j in range(3):
                window(
                    g.child(
                        f"return{side}_{j}",
                        side * (w * 0.5 + 0.146),
                        1.6 + j * (d - 3.2) / 2,
                        4.24,
                        90 * side,
                    )
                )
        if i:
            roof(g.child("ridge", 3.4, 5.5, h, 90), 11, 6.8, 0, 1.73)
        else:
            roof(g.child("ridge", 0, 0, h), w + 0.3, d, 0, 2.7)
            for j in range(6):
                for k in range(3):
                    if k or j not in (2, 3):
                        window(
                            g.child(f"bay{j}_{k}", (j - 2.5) * 2.71, 0, 1 + k * 3.27),
                            1.29,
                            1.76,
                            "navy",
                        )
            g.box("door", "oak", (0, -0.11, 1.56), (3.4, 0.28, 3.12))
            g.box("sill", "travertine", (0, -0.36, 0.094), (4.3, 0.93, 0.19), True)
            for side in (-1, 1):
                g.box(
                    f"jamb{side}",
                    "sand",
                    (side * 1.91, -0.14, 1.57),
                    (0.42, 0.56, 3.14),
                )
                g.box(
                    f"panel{side}",
                    "timber",
                    (side * 0.83, -0.258, 1.56),
                    (1.57, 0.04, 2.84),
                )
                g.box(
                    f"pane{side}",
                    "glass",
                    (side * 0.83, -0.285, 2.12),
                    (1.19, 0.038, 1.32),
                )
                g.box(
                    f"bar{side}",
                    "oak",
                    (side * 0.83, -0.314, 2.12),
                    (0.073, 0.047, 1.39),
                )
                g.box(
                    f"cross{side}",
                    "oak",
                    (side * 0.83, -0.315, 2.12),
                    (1.23, 0.048, 0.068),
                )
                g.post(f"handle{side}", "gold", side * 0.18, -0.357, 0.89, 0.044, 0.41)
                lamp(g.child(f"porchlight{side}", side * 2.24, 0), 0, -0.57, 2.79)
            for k in (-1, 1):
                h = g.child("table" + str(k), k * 5, -3)
                h.post("stem", "iron", 0, 0, 0, 0.142, 0.76, True)
                h.post("top", "timber", 0, 0, 0.76, 0.94, 0.13)
                h.post("bowl", "cream", 0, 0, 0.89, 0.32, 0.09)
                for j in (-1, 1):
                    h.box(str(j), "oak", (0, j * 1.23, 0.46), (1.95, 0.39, 0.12), True)
                    for v in (-1, 1):
                        h.box(
                            f"knee{j}_{v}",
                            "iron",
                            (v * 0.7, j * 1.23, 0.2),
                            (0.15, 0.31, 0.4),
                        )
            canopy(g.child("porch", 0, 0), 4.62, 2.16, 3.16)
            g.box("name", "navy", (0, -0.18, 3.84), (5.73, 0.22, 0.57))
            g.sign("THE   ANCHOR", (0, -0.3, 3.81), 0.32)
    for j in range(4):
        pot(f.child(f"porch{j}", 0, 0), -7.2 + j * 4.8, -1.37, 0, 0.31)


def details(s):
    inn(s.at("inn", -101, 0, 2))
    for i, (x, y) in enumerate(
        [
            (-10, -4),
            (-15, -19),
            (-36, -15),
            (34, -14.1),
            (68, -13),
            (79, 3),
            (100, -17),
            (-9.6, 21),
            (-6, 36),
            (32, 28),
            (32, 44),
            (-67, 39),
        ]
    ):
        f = s.at(f"cargo{i}", x, y, 2.07 if (x, y) == (32, 28) else 2)
        for j in range(3):
            barrel(f.child(f"cask{j}", (j % 2) * 0.89, j // 2 * 0.86))
        crate(f.child("box", 1.59, 0.39, 0, 8), 0, 0, 0, 0.65, 0.81)
    for i, x in enumerate((-75, -57, -36, -16, 36, 49, 69)):
        f = s.at(f"warehouse{i}", x, -17, 2)
        canopy(f.child("canvas", 0, 0), 4.56, 3.31, 2.79, "cream" if i % 3 else "red")
        for side in (-1, 1):
            for k in (0, 1):
                f.box(
                    f"leg{side}_{k}",
                    "oak",
                    (side * 2.14, -3.23 * k, 1.5),
                    (0.125, 0.125, 3),
                    True,
                )
        for k in range(6):
            crate(
                f.child(str(k), -1.38 + (k % 3) * 1.16, -1 - k // 3), 0, 0, 0, 0.98, 0.8
            )
        f.rope("loop", "oak", (-2.1, -0.01, 2.46), (2.1, -0.01, 2.46), 0.61, 0.06)
    # Join cloth to the ends of the market lines.
    f = s.at("square_joinery", 0, 0, 2)
    for j, y in enumerate((18, 27, 34)):
        z = 6.22 + 0.38 * j
        for side, x in enumerate((-13, 17)):
            g = f.child(f"finial{side}_{j}", x, y)
            if side:
                g.post("mast", "oak", 0, 0, 0, 0.095, z + 0.28, True)
            else:
                g.beam("pin", "iron", (-0.42, 0, z), (0, 0, z), 0.088)
            g.post("hook", "gold", 0, 0, z - 0.08, 0.13, 0.23)
    for side in (-1, 1):
        # Cap each line of red stalls with a striped end awning and a hanging guild board.
        f = s.at("cart" + str(side), side * 5.3, 12.57, 2)
        canopy(f.child("end", 0, 0), 3.54, 1.28, 2.16)
        for k in (-1, 1):
            f.post(f"leg{k}", "oak", k * 1.6, -1.13, 0, 0.073, 2.31, True)
        f.box("sign", "navy", (0, -0.95, 1.46), (2.32, 0.13, 0.5))
        f.sign("S P I C E" if side > 0 else "F I G S", (0, -1.026, 1.46), 0.238)
        for k in (-1, 1):
            f.post(str(k), "iron", k * 0.93, -0.95, 1.71, 0.021, 0.46)
            pot(f.child(f"planter{k}", 0, 0), k * 1.17, -1.0, 0, 0.34)
        crate(
            f.child("display", 0, -0.92),
            0,
            0,
            0,
            1.54,
            0.62,
            "gold" if side > 0 else "red",
        )
    for i in range(6):
        g = s.at(f"merchant{i}", -5 + (i - 2.5) * 3.56, 41.66, 2)
        crate(
            g.child("sales", 0, 0), 0, 0, 0, 2.4, 0.75, ("red", "olive", "gold")[i % 3]
        )
        lamp(g.child("lamp", 0, 0), 1.27, -0.28, 2.16)
    # Worked stone surrounds the otherwise blind stair base. Recessed house numbers guide the turn.
    f = s.at("alley", 12.01, 40, 2, 90)
    for j in range(4):
        window(f.child(str(j), j * 3.51 - 5.42, 0, 0.95), 1.2, 1.87, "navy")
    f.box("door", "rust", (-2.12, -0.19, 1.32), (1.5, 0.24, 2.64))
    f.sign("17", (-2.12, -0.327, 1.82), 0.26)
    for j in (-1, 1):
        f.box(str(j), "travertine", (-2.12 + 0.88 * j, -0.21, 1.42), (0.24, 0.34, 2.84))
    g = s.at("tilecourt", 28, 40.19, 2)
    for j in range(5):
        window(g.child(f"bay{j}", j * 2.79 - 6.1, 0, 4.72), 1.18, 1.72, "navy")
    for i in (0, 4):
        lamp(g.child(str(i), 0, 0), i * 2.79 - 6.1, -0.56, 3, True)
    g.box("string", "sand", (0, 0, 7.18), (17, 0.68, 0.21))
    for i in range(9):
        g.box(
            f"tile{i}",
            "tile",
            (i * 1.93 - 7.6, 0.18, 7.43),
            (1.93, 1.05, 0.22),
            pitch=13,
        )
    g = s.at("courtyard_beam", 19.2, 35.5, 2)
    for i in (-1, 1):
        g.box(f"column{i}", "oak", (0, i * 1.08, 1.93), (0.29, 0.26, 3.87), True)
        g.beam(f"corbel{i}", "oak", (0, i * 1.08, 2.62), (-0.94, i * 1.08, 3.77), 0.17)
    for i in range(6):
        g = s.at(f"lantern{i}", -16, 13.5 + i * 4.5, 2, 90)
        for k in (-1, 1):
            for j in range(3):
                for h in range(4):
                    g.post(
                        f"stock{k}{j}{h}",
                        "clay" if i % 2 else "sage",
                        k * 1.77,
                        0.96 + h * 0.68,
                        1.15 + 0.7 * j,
                        0.119,
                        0.24,
                        shape="fruit",
                    )
    # A meal on the terrace. Keep the east half of the roof free for the view.
    family = s.at("supper", 7.47, 34.75, 18.8, -18)
    family.post("foot", "oak", 0, 0, 0, 0.087, 0.67, True)
    family.post("top", "timber", 0, 0, 0.67, 0.62, 0.086)
    family.post("plate", "cream", 0.21, 0, 0.756, 0.22, 0.038)
    for j in range(5):
        family.post(
            str(j),
            "orange",
            0.21 + 0.113 * sin(1.256 * j),
            0.113 * cos(1.256 * j),
            0.795,
            0.066,
            0.121,
            shape="fruit",
        )
    family.post("jug", "clay", -0.26, 0.18, 0.756, 0.12, 0.29)
    family.post("neck", "clay", -0.26, 0.18, 1, 0.082, 0.156)
    # Drying frame and cistern below the walk from the roof.
    g = s.at("lift", 9, 34.15, 14.6)
    g.rail("lintel", (-2.36, -0.85, 0), (2.36, -0.85, 0))
    g.rope("line", "oak", (-2.58, -0.89, 2.46), (2.58, -0.89, 2.46), 0.26)
    for k in range(4):
        g.box(
            f"laundry{k}",
            ("red", "cream", "madder", "ochre")[k],
            (-1.5 + k, -0.92, 1.66),
            (0.78, 0.04, 1.34),
        )
