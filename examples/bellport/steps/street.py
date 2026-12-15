"""Quay furniture, shady streets, cloth trade and planting anchored to the final terrain."""

from math import cos, sin

from kit import canopy, crate, lamp, pot
from workshops import nursery, trailing


def tree(g, scale, slender=False):
    h = scale
    g.post("trunk", "oak", 0, 0, -0.23, 0.16 * h, 2.84 * h, True)
    if slender:
        for i in range(3):
            g.post(
                f"crown{i}",
                ("pine", "leaf", "pine")[i],
                0,
                0,
                (0.87 + i * 1.12) * h,
                (0.87 - 0.16 * i) * h,
                4.51 * h,
                shape="fruit",
            )
        return
    for j in range(8):
        a = j * 2.4
        x, y = 1.36 * h * cos(a), 1.36 * h * sin(a)
        z = (3.27 + 0.55 * sin(4 * j)) * h
        g.beam(f"branch{j}", "oak", (0, 0, 1.78 * h), (x, y, z), 0.12 * h)
        g.box(
            f"branch_leaf{j}",
            ("pine", "leaf", "leaf", "olive")[j % 4],
            (x, y, z + 0.46 * h),
            (h * 2.39, h * 1.91, h * 2.27),
            turn=j * 21,
            roll=13,
            shape="fruit",
        )
    g.post("crown", "leaf", 0, 0, 3 * h, 1.91 * h, 2.68 * h, shape="fruit")


def bench(g):
    for j in (-1, 1):
        g.box(f"foot{j}", "sand", (j * 0.86, 0, 0.235), (0.22, 0.61, 0.47), True)
        g.box(f"iron{j}", "iron", (j * 0.86, 0.22, 0.61), (0.09, 0.09, 0.87))
    for j in range(4):
        g.box(str(j), "timber", (0, 0.156 * j - 0.23, 0.49), (2.32, 0.148, 0.086), True)
    g.box("back", "oak", (0, 0.22, 0.87), (2.29, 0.1, 0.24), True)


def street(s, step):
    # R23. Sample in one batch, including the islands of higher ground beyond the last gate.
    starts = [
        (-10.2, 16),
        (-10.1, 30.6),
        (11.83, 16.6),
        (11.8, 23.2),
        (24, 34),
        (-22, 43),
        (-30, -2.2),
        (39, -2.27),
        (46, -2.24),
        (56, -2.23),
        (-6.31, -3.2),
        (-20, -7.4),
        (-25.5, 16),
        (-25.5, 31),
        (18.8, 46),
        (-6, 54),
        (6, 55),
        (32, 45),
        (59, 44),
        (67, 41),
    ]
    orchard = []
    for cx, cy, cols, rows in [
        (-115, 11, 5, 4),
        (83, 34, 6, 3),
        (105, 85, 4, 5),
        (-133, 71, 3, 4),
        (-111, 150, 9, 2),
        (61, 130, 8, 2),
        (-88, 111, 6, 3),
        (49, 156, 6, 2),
    ]:
        for j in range(rows):
            for i in range(cols):
                orchard.append((cx + i * 6 + sin(j + i * 7), cy + j * 6 + cos(i * 0.8)))
    ridge = [
        (switch * (138 + 3 * sin(j)), y)
        for switch in (-1, 1)
        for j, y in enumerate(range(6, 170, 9))
    ]
    ridge += [(i, 188 + sin(i) * 2) for i in range(-130, 130, 8)]
    ridge += [
        (i * side, 112)
        for side in (-1, 1)
        for i in range(6, 48, 6)
        if side > 0 or i > 23
    ]
    ridge += [(side * 7, y) for side in (-1, 1) for y in range(124, 167, 6)]
    rocks = [
        (side * (171 + j % 3 * 14), -21 + j * 4.76)
        for side in (-1, 1)
        for j in range(47)
    ]
    rocks += [(x, 206 + sin(x) * 8) for x in range(-188, 189, 6)]
    places = starts + orchard + ridge + rocks
    coords = [(round(x * 1000), round(y * 1000)) for x, y in places]
    heights = step.ground(*zip(*coords))
    for j, ((x, y), height) in enumerate(zip(coords, heights, strict=True)):
        x, y = x / 1000, y / 1000
        g = s.at(f"plant{j}", x, y, float(height))
        if j >= len(places) - len(rocks):
            # Flat bedding planes step down to the sound.
            bluff = g.child("bluff", 0, 0, -1, j * 27)
            w = 9 + 3 * cos(j)
            h = 4 + j % 6
            bluff.prism(
                "face",
                "rock" if j % 4 else "marl",
                [
                    (-w, -10),
                    (w, -10),
                    (0.71 * w, h * 0.63),
                    (0.35 * w, h),
                    (-0.78 * w, h * 0.91),
                ],
                13 + 4 * sin(j),
            )
        elif j < len(starts):
            g.box("pit", "soil", (0, 0, 0.025), (1.43, 1.43, 0.05))
            for k in range(4):
                g.child(str(k), 0, 0, 0, k * 90).box(
                    "lip", "sand", (0, -0.77, 0.07), (1.46, 0.13, 0.14), True
                )
            tree(g, 1.05 + 0.2 * sin(j))
            nursery(g.child("finish", 0, 0), 1.05 + 0.2 * sin(j), j)
        else:
            tree(g, 1.2 + 0.41 * cos(j), j >= len(starts) + len(orchard))
    for i, (x, y, a) in enumerate(
        [
            (-9.73, 18.61, 90),
            (-6.13, 33.86, 0),
            (11.81, 18.94, -90),
            (24, 36.54, 90),
            (-26, 18.48, -90),
            (-31, -3.69, 0),
        ]
    ):
        bench(s.at(f"bench{i}", x, y, 2, a))
    f = s.at("paving", 0, 0, 2)
    for side in (-1, 1):
        # Paired channels along the cart road, interrupted at junctions and doorways.
        for i in range(40):
            y = -7.5 + i
            if i in (16, 17, 18, 19, 32, 33, 34):
                continue
            g = f.child(f"channel{side}_{i}", 2.51 * side, y)
            g.box("kerb", "travertine", (0, 0, 0.065), (0.28, 0.99, 0.13), True)
            g.box("runoff", "slate", (-side * 0.26, 0, 0.012), (0.23, 0.98, 0.025))
            if i % 6 == 0:
                for k in range(7):
                    g.box(
                        str(k),
                        "iron",
                        (-side * 0.26, k * 0.092 - 0.28, 0.036),
                        (0.24, 0.038, 0.034),
                    )
    for i in range(16):
        x = sin(i * 8) * 1.8
        y = 10 + 1.47 * i
        if i in (7, 9, 11, 13):
            x = -1.47 if i in (7, 11) else 1.47
        f.box(
            f"patch{i}",
            "ashlar",
            (x, y, 0.018),
            (0.38 + i % 3 * 0.15, 0.32, 0.033),
            turn=i * 7,
        )
    for i, (x, y) in enumerate(
        [(-8, 11.5), (-8, 36), (10.7, 12.35), (-27, 38), (-29, -7), (34, 11.3)]
    ):
        g = f.child(f"pole{i}", x, y)
        g.post("shoe", "iron", 0, 0, 0, 0.24, 0.52, True)
        g.post("post", "iron", 0, 0, 0.52, 0.09, 3.85, True)
        lamp(g.child("head", 0, 0), 0, -0.52, 3.87)
        g.box("sign", "navy", (0, -0.2, 2.64), (2.16, 0.18, 0.59))
        g.sign(
            ("DYE LANE  ←", "↑  NORTH", "YARD   →", "↑   HILL", "←   LIGHT", "YARD  →")[
                i
            ],
            (0, -0.3, 2.65),
            0.22,
        )
    gardens(s)
    # The dye lane passes behind the arcade. A second, narrower passage runs between overhangs.
    for j, y in enumerate((9, 14, 19, 25, 31, 36)):
        g = s.at(f"dyer{j}", -28, y, 2)
        g.rope("line", "oak", (-3, 0, 5.92), (4, 0, 5.36), 0.68)
        for k in range(5):
            u = 0.09 + k * 0.187
            x = -3 + u * 7
            z = 5.92 - 0.56 * u - 2.72 * u * (1 - u)
            cloth = ("madder", "gold", "cream", "rust", "red")[(k + j) % 5]
            d = 1.13 + 0.36 * ((j + k) % 3)
            g.box(
                f"cloth{k}",
                cloth,
                (x, 0, z - d / 2),
                (1.03, 0.054, d),
            )
            hem = g.child(f"finish/hem{k}", x, 0, z)
            for side in (-1, 1):
                hem.box(
                    "peg" + str(side),
                    "oak",
                    (0.384 * side, 0, 0.016),
                    (0.042, 0.086, 0.174),
                    roll=side * 13,
                )
            for t in range(3):
                hem.box(
                    f"stripe{t}",
                    "canvas" if t != 1 else "gold",
                    (0, -0.037, -d + 0.077 + t * 0.058),
                    (1.031, 0.029, 0.035),
                )
            for t in range(10):
                hem.box(
                    f"tassel{t}",
                    cloth,
                    ((t - 4.5) * 0.102, 0, -d - 0.043),
                    (0.051, 0.047, 0.117),
                )
        if j % 2 == 0:
            for k in range(3):
                hoops = g.child(f"finish/baths{k}", -2.34, k * 1.34)
                for t in range(3):
                    hoops.post(
                        "hoop" + str(t), "iron", 0, 0, 0.113 + 0.311 * t, 0.603, 0.06
                    )
                hoops.beam(
                    "paddle", "oak", (-0.12, 0, 0.839), (0.462, 0.178, 1.437), 0.064
                )
                hoops.box("rack", "timber", (0, 0.287, 0.903), (1.34, 0.143, 0.071))
                g.post(f"vat{k}", "timber", -2.34, k * 1.34, 0, 0.59, 0.84, True)
                g.post(
                    f"dye{k}",
                    ("rust", "red", "navy")[k],
                    -2.34,
                    k * 1.34,
                    0.84,
                    0.51,
                    0.027,
                )
    for j in range(9):
        g = s.at(f"vine{j}", -24.33, 12.48 + j * 2.97, 2)
        if j in (3, 4):
            continue
        g.post("jar", "clay", 0, 0, 0, 0.28, 0.62)
        for k in range(3):
            trailing(
                g.child(
                    f"finish/trail{k}", -0.13, (k - 1) * 0.288, 3.49 - 0.22 * k, -90
                ),
                0.93 + sin(k) * 0.58,
                j + k,
            )
        for k in range(15):
            g.box(
                str(k),
                "pine" if k % 3 else "leaf",
                (0, 0.29 * cos(k), 0.45 + 0.23 * k),
                (0.35, 0.53, 0.52),
                roll=k * 19,
                shape="fruit",
            )
    # Back walls enclose the wash court. Brackets and barrels gather around the north entry.
    g = s.at("laundry", -24.15, 22.5, 2, -90)
    for i in (-1, 1):
        g.box(str(i), "travertine", (i * 1.88, 0, 1.64), (0.23, 0.36, 3.28))
    g.box("head", "oak", (0, 0.02, 3.42), (4.05, 0.47, 0.27))
    g.sign("C L O T H", (0, -0.24, 3.42), 0.186)
    for k in range(4):
        crate(s.at("sundries" + str(k), -26.18, 10 + k * 1.05, 2), 0, 0, 0)


def gardens(s):
    # Garden plots meet the high wall on either side of the public stair.
    for side in (-1, 1):
        f = s.at("arbour" + str(side), -59 + 11.2 * side, 75.41, 10)
        for i in range(6):
            x = (i - 2.5) * 3.8
            for k in (0, 1):
                g = f.child(f"bay{i}_{k}", x, 2.56 * k)
                g.post("socket", "sand", 0, 0, 0, 0.23, 0.47, True)
                g.post("stem", "oak", 0, 0, 0.47, 0.1, 2.28, True)
                if i:
                    g.beam("brace", "oak", (0, 0, 1.94), (-0.87, 0, 2.67), 0.11)
            f.box(f"beam{i}", "timber", (x, 1.28, 2.84), (0.16, 3.37, 0.18))
        for k in range(5):
            f.box(f"lath{k}", "oak", (0, k * 0.7, 2.66), (19.68, 0.126, 0.165))
        for j in range(52):
            x = -9.8 + (j % 26) * 0.77
            y = 0.63 + 1.48 * (j // 26)
            h = 0.39 + 0.12 * sin(j)
            f.box(
                "vine" + str(j),
                "pine" if j % 3 else "leaf",
                (x, y, 2.96 + h * 0.17),
                (1.67, 2.08, h * 1.7),
                turn=j * 12,
                shape="fruit",
            )
            if j % 3:
                f.box(
                    "grape" + str(j),
                    "navy",
                    (x, y - 0.87, 2.63),
                    (0.25, 0.25, 0.56),
                    shape="fruit",
                )
        for j in range(4):
            g = f.child(f"bed{j}", j * 4.87 - 7.34, 5.69)
            g.box("bed", "brick", (0, 0, 0.21), (4.42, 2.87, 0.42), True)
            g.box("soil", "soil", (0, 0, 0.424), (4.08, 2.56, 0.04))
            for k in range(9):
                g.post(
                    str(k),
                    "olive" if k % 3 else "sage",
                    k * 0.43 - 1.72,
                    0.58 * cos(k),
                    0.39,
                    0.41,
                    0.66,
                    shape="fruit",
                )
    # Screen the olive groves from the cart road. Short piers mark the entrance to each.
    for i, (x, y, z) in enumerate(
        [(-129, 8, 2), (-127, 68, 2), (97, 33, 2), (-75, 108, 10), (81, 126, 10)]
    ):
        for side in (-1, 1):
            g = s.at(f"orchard{i}_{side}", x + side * 6.8, y, z)
            g.box("wall", "ashlar", (0, 0, 0.62), (10.5, 0.62, 1.24), True)
            g.box("stone", "sand", (0, 0, 1.31), (10.8, 0.79, 0.16))
            g.box(
                "pier", "travertine", (-5.27 * side, 0, 0.97), (0.83, 0.83, 1.94), True
            )
            g.post("round", "sand", -5.27 * side, 0, 1.94, 0.38, 0.74, shape="fruit")
            if i % 2:
                pot(g.child("fruit", 0, 0), -4.1 * side, -0.04, 1.39, 0.33)
    for i, (x, y, a) in enumerate(
        [(-46, 44, 0), (45, 37, 180), (-81, 48, 180), (-105, 58, 0)]
    ):
        f = s.at(f"clay{i}", x, y, 2, a)
        for j in range(3):
            f.post(str(j), "clay", 2.1 * j, 0, 0, 0.79, 1.86, True, shape="fruit")
            f.post(f"rim{j}", "rust", 2.1 * j, 0, 1.57, 0.64, 0.3)
            f.post(f"cover{j}", "timber", 2.1 * j, 0, 1.87, 0.68, 0.11)
        for k in range(4):
            f.post(
                f"post{k}",
                "oak",
                (k % 2) * 6.93 - 1.38,
                (k // 2) * 2.8 - 1.4,
                0,
                0.092,
                3.11,
                True,
            )
        canopy(f.child("shade", 2.07, 1.43), 7.26, 3, 2.78, "cream")
        f.rope("cord", "oak", (-1.38, -1.43, 2.34), (5.55, -1.43, 2.34), 0.32)
