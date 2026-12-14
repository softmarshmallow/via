"""Waterfront occupations, bearings, breakwater and working boats."""

from math import cos, pi, sin

from fronts import window
from kit import crate, lamp
from stone import bracket, capstone, compass
from workshops import cradle


def mooring(f):
    f.post("base", "iron", 0, 0, 0, 0.27, 0.09)
    f.post("neck", "iron", 0, 0, 0.09, 0.148, 0.46, True)
    f.post("head", "iron", 0, 0, 0.48, 0.21, 0.11)
    for k in range(3):
        f.post(f"coil{k}", "timber", 0, 0, 0.13 + 0.073 * k, 0.19, 0.069)


def boat(f, paint="oxide", sail=True):
    # The lower bilge narrows towards the keel. At each rib the sheer and
    # half-breadth are shared by all planks, rails, thwarts and hardware.
    stations = [
        (-5.2, 0.105, 0.62),
        (-4.69, 0.59, 0.43),
        (-3.75, 1.03, 0.24),
        (-2.64, 1.332, 0.11),
        (-1.45, 1.507, 0.04),
        (0, 1.57, 0),
        (1.62, 1.52, 0.034),
        (2.92, 1.331, 0.11),
        (4.18, 0.946, 0.232),
        (4.97, 0.492, 0.41),
        (5.24, 0.13, 0.533),
    ]
    for j, (x, b, h) in enumerate(stations):
        if 1 < j < 9:
            f.box(
                f"thwart{j}", "timber", (x, 0, 0.774 + h), (0.34, 2 * b - 0.05, 0.109)
            )
        for sign in (-1, 1):
            f.beam(
                f"rib{j}_{sign}",
                "oak",
                (x, sign * b * 0.74, h - 0.04),
                (x, sign * b, h + 1.08),
                0.11,
            )
        if j == 0:
            continue
        px, pb, ph = stations[j - 1]
        u = (x + px) / 2
        g = f.child(f"bay{j}", 0, 0)
        g.box(
            "sole",
            "oak",
            (u, 0, (ph + h) * 0.5 + 0.061),
            (x - px, min(b, pb) * 1.67, 0.677),
        )
        g.prism(
            "floor",
            "timber",
            [(px, -pb * 0.91), (x, -b * 0.91), (x, b * 0.91), (px, pb * 0.91)],
            0.079,
            (ph + h) * 0.5 + 0.42,
            flat=True,
        )
        for sign in (-1, 1):
            for k, (z, r, d, t, m) in enumerate(
                (
                    (-0.08, 0.78, 0.193, 0.42, "oak"),
                    (0.25, 0.875, 0.175, 0.264, "oak"),
                    (0.461, 0.934, 0.148, 0.2, paint),
                    (0.663, 0.981, 0.156, 0.229, paint),
                    (0.862, 1, 0.147, 0.17, paint),
                    (0.989, 1, 0.217, 0.115, "buff"),
                    (1.08, 1, 0.182, 0.091, "oak"),
                )
            ):
                g.beam(
                    f"strake{sign}_{k}",
                    m,
                    (px, sign * pb * r, ph + z),
                    (x, sign * b * r, h + z),
                    d,
                    t,
                )
            g.box(
                "pin" + str(sign),
                "brass",
                (x, b * sign, 1.138 + h),
                (0.066, 0.065, 0.035),
                shape="nut",
            )
    for side in (-1, 1):
        f.post(f"end{side}", "oak", 5.19 * side, 0, 0.31, 0.14, 1.61)
        f.post(f"collar{side}", "brass", 5.19 * side, 0, 1.73, 0.172, 0.097)
        for k in (-1, 1):
            f.box(
                f"cleat{side}_{k}",
                "timber",
                (side * 3.26, k * 1.16, 1.352),
                (0.55, 0.12, 0.14),
            )
            if sail:
                f.rope(
                    f"shroud{side}_{k}",
                    "oak",
                    (side * 3.26, k * 1.16, 1.438),
                    (-0.3, 0, 8.06),
                    0.11,
                    0.034,
                )
    if sail:
        f.post("mast", "timber", -0.3, 0, 0.57, 0.112, 12.3)
        f.beam("boom", "oak", (-5, 0, 4), (4, 0, 11.67), 0.146)
        f.prism(
            "canvas", "cream", [(-4.8, 3.97), (3.96, 2.34), (3.96, 11.42)], 0.05, -0.19
        )
        for i in range(5):
            f.beam(
                f"stitch{i}",
                "sand",
                (-3 + i * 1.45, -0.24, 3.6 - i * 0.27),
                (-3 + i * 1.45, -0.24, 5.44 + i * 1.24),
                0.043,
            )
        f.box("pennant", "red", (0.68, 0, 12.54), (1.91, 0.055, 0.58))
        f.rope("stay", "oak", (-5.08, 0, 1.9), (-0.3, 0, 12.15), 0.34, 0.054)
        f.rope("aft", "oak", (5.08, 0, 1.94), (-0.3, 0, 12.15), 0.37, 0.058)
    else:
        for j in range(3):
            crate(f.child(f"load{j}", j - 1, 0), 0, 0, 0.87)


def beacon(f):
    for i in range(4):
        f.post(
            f"stage{i}",
            "travertine" if i % 2 == 0 else "rust",
            0,
            0,
            i * 4,
            3.48 - i * 0.39,
            4,
            True,
        )
        f.post(f"belt{i}", "sand", 0, 0, 3.76 + i * 4, 3.57 - i * 0.39, 0.23)
        window(
            f.child(f"light{i}", 0, 3.42 - i * 0.39, 1 + i * 4, 180),
            0.7,
            1.5,
            "pine",
            False,
        )
    g = f.child("finish", 0, 0, 0, -90)
    g.box("door", "navy", (0, -3.42, 1.34), (1.52, 0.249, 2.68))
    for i in range(7):
        g.box(
            "board" + str(i),
            "pine",
            (0.194 * (i - 3), -3.557, 1.31),
            (0.177, 0.047, 2.59),
        )
    for i in (-1, 1):
        g.box(f"jamb{i}", "cut", (i * 0.864, -3.36, 1.293), (0.241, 0.68, 2.586))
        g.box(
            f"strap{i}", "brass", (0, -3.599, 1.279 + i * 0.891), (1.48, 0.062, 0.092)
        )
        lamp(g.child(f"sconce{i}", i * 1.43, -3.124), 0, -0.549, 2.214)
    g.box("lintel", "buff", (0, -3.43, 2.791), (2.19, 0.764, 0.339))
    compass(g.child("rose", 0, -3.591, 1.635), 0.31)
    for j in range(12):
        a = g.child("post" + str(j), 0, 0, 0, j * 30)
        bracket(a.child("brace", 0, -2.225, 14.83), 0.327, 0.9, 1.049, "gunmetal")
        a.post("stay", "brass", 0, -3, 16.28, 0.046, 1.15)
        if j in (0, 3, 6):
            for k in (1, 2, 3):
                window(
                    a.child("light" + str(k), 0, -3.48 + k * 0.39, 4 * k + 1),
                    0.719,
                    1.48,
                    "navy",
                    False,
                )
    f.post("catwalk", "iron", 0, 0, 16, 3.25, 0.32)
    f.post("lamp", "glow", 0, 0, 16.3, 1.65, 2.8)
    f.post("hood", "copper", 0, 0, 19.1, 2.73, 3.3, shape="spire")
    f.post("finial", "gold", 0, 0, 22.1, 0.27, 1)
    for i in range(12):
        a, b = i * pi / 6, (i + 1) * pi / 6
        f.post(str(i), "iron", 1.69 * cos(a), 1.69 * sin(a), 16.3, 0.074, 2.8)
        f.rail(
            "deck" + str(i),
            (3 * cos(a), 3 * sin(a), 16.24),
            (3 * cos(b), 3 * sin(b), 16.24),
            posts=False,
        )
    f.light((0, 2, 17.8), 7)


def bridge(s, positions):
    x, y, z, _ = positions["west_bank"]
    end, by, bz, _ = positions["east_bank"]
    if by != y or bz != z or end - x < 16:
        raise ValueError(
            "footbridge: align the abutments on the quay and span the channel"
        )
    f = s.at("footbridge", x, y, z)
    length = end - x
    n = round(length / 0.32)
    for i in range(n):
        f.box(
            f"plank{i}",
            "timber" if i % 6 else "oak",
            ((i + 0.5) * length / n, 0, 3.52),
            (length / n - 0.008, 2.74, 0.16),
        )
    f.box("walk", "proxy", (length / 2, 0, 3.51), (length, 2.7, 0.18), True)
    for j in (-1, 1):
        v = j * 1.18
        f.box(f"girder{j}", "oak", (length / 2, v, 3.245), (length + 0.42, 0.28, 0.39))
        f.rail(f"bar{j}", (0, v, 3.6), (length, v, 3.6), "timber", spacing=0.84)
        for i, u in enumerate((0, 4.65, length - 3.45, length)):
            g = f.child(f"bent{j}_{i}", u, v)
            g.box("post", "oak", (0, 0, 1.46), (0.34, 0.34, 3.18), True)
            g.box("shoe", "iron", (0, 0, 0.17), (0.48, 0.46, 0.36))
            g.box("cap", "timber", (0, 0, 2.985), (0.98, 0.42, 0.13))
            for k in (-1, 1):
                iron = g.child(f"finish/strap{k}", k * 0.318, j * 0.236)
                iron.box("band", "gunmetal", (0, 0, 3.257), (0.176, 0.083, 0.616))
                for h in (3.084, 3.418):
                    iron.box(
                        str(h),
                        "brass",
                        (0, 0.052 * j, h),
                        (0.074, 0.074, 0.061),
                        pitch=90,
                        shape="nut",
                    )
                g.beam(str(k), "oak", (0, 0, 2.22), (k * 0.88, 0, 3.04), 0.16)
    f.child("west", -7, 0, 0, -90).stairs("steps", 0, 0, 0, 2.62, 7, 3.6, 21)
    f.child("east", length + 7, 0, 0, 90).stairs("steps", 0, 0, 0, 2.62, 7, 3.6, 21)
    f.sign("C U S T O M S", (1, -1.34, 3.24), 0.19)


def shipyard(s):
    f = s.at("slip", 91, 4, 2)
    # The shed is an open line of ribs. Clerestory and crane are separate frames.
    for i in range(8):
        g = f.child(f"frame{i}", 0, i * 4 - 17)
        for side in (-1, 1):
            x = side * 9
            g.box(f"base{side}", "brick", (x, 0, 1.25), (0.99, 0.94, 2.5), True)
            g.box(f"iron{side}", "iron", (x, 0, 5.5), (0.41, 0.41, 6), True)
            flange = g.child(f"finish/flange{side}", x, 0, 2.5)
            flange.box("bed", "gunmetal", (0, 0, 0.064), (0.921, 0.902, 0.128))
            for k in (-1, 1):
                plate = flange.child(str(k), 0, k * 0.234, 0)
                plate.box("strap", "oxide", (0, 0, 0.412), (0.626, 0.067, 0.598))
                for r in (-1, 1):
                    flange.post(
                        f"stud{k}_{r}",
                        "brass",
                        0.362 * r,
                        0.367 * k,
                        0.129,
                        0.056,
                        0.089,
                        shape="nut",
                    )
                    for u in (0, 1):
                        plate.box(
                            f"bolt{r}_{u}",
                            "brass",
                            (0.172 * r, 0.044 * k, 0.239 + 0.341 * u),
                            (0.066, 0.066, 0.052),
                            pitch=90,
                            shape="nut",
                        )
            g.beam(f"brace{side}", "rust", (x, 0, 5.5), (x * 0.64, 0, 8.37), 0.3)
            g.beam(f"ridge{side}", "timber", (x, 0, 8.34), (0, 0, 12.54), 0.35, 0.49)
            g.beam(f"strut{side}", "iron", (0, 0, 8.39), (x * 0.53, 0, 10.35), 0.19)
        g.box("tie", "oak", (0, 0, 8.25), (18, 0.31, 0.37))
        g.post("hanger", "iron", 0, 0, 8.34, 0.11, 4.2)
        lamp(g.child("lamp", 0, 0), 0, 0, 7.68)
    for side in (-1, 1):
        for i in range(12):
            f.box(
                f"skin{side}_{i}",
                "slate",
                (side * 5.17, i * 2.45 - 16.7, 10.38),
                (9.52, 2.44, 0.16),
                roll=-side * 25,
            )
        f.box(f"slip{side}", "iron", (side * 2, -10, 0.086), (0.2, 29, 0.17))
        f.box(f"drain{side}", "iron", (side * 9.36, -3, 8.24), (0.24, 29, 0.25))
        for i in range(10):
            # A hull on stocks, open at both ends.
            y = i * 1.52 - 9.1
            x = side * (3.4 - abs(i - 4.5) * 0.32)
            if side == 1 and i in (0, 2, 4, 6, 8, 9):
                cradle(f.child(f"finish/stocks{i}", 0, y), x)
            if i:
                prev = side * (3.4 - abs(i - 5.5) * 0.32)
                for k in range(3 if i <= 5 or side > 0 else 1):
                    t = 0.11 + 0.123 * k
                    f.beam(
                        f"strake{side}_{i}_{k}",
                        "timber" if k else "oxide",
                        (
                            prev * (1 + t * 0.24) + side * 0.173,
                            y - 1.52,
                            1.73 + 2.78 * t,
                        ),
                        (x * (1 + t * 0.24) + side * 0.173, y, 1.73 + 2.78 * t),
                        0.12,
                        0.295,
                    )
            f.beam(f"rib{side}_{i}", "timber", (0, y, 0.56), (x, y, 1.73), 0.26)
            f.beam(f"rib_end{side}_{i}", "oak", (x, y, 1.73), (x * 1.24, y, 4.51), 0.28)
    f.box("keel", "oak", (0, -2.3, 0.46), (0.63, 15.3, 0.88), True)
    for j in range(3):
        f.post(f"tank{j}", "rust", 13 + j * 3.6, 4, 0, 1.5, 4.7, True)
        f.post(f"cap{j}", "iron", 13 + j * 3.6, 4, 4.7, 1.65, 0.32)
        f.beam(
            f"pipe{j}", "iron", (13 + j * 3.6, 4, 5.02), (13 + j * 3.6, 4, 6.55), 0.22
        )
        g = f.child("tank" + str(j), 13 + j * 3.6, 4)
        g.post("seat", "brick", 0, 0, 0, 1.73, 0.47)
        for k in range(4):
            g.post("band" + str(k), "iron", 0, 0, 0.59 + 1.29 * k, 1.54, 0.12)
        for k in range(2):
            g.post(
                "ladder" + str(k), "iron", -1.02 + k * 0.56, -1.53, 0.22, 0.036, 5.37
            )
            g.box(
                "lug" + str(k),
                "iron",
                (-0.77, -1.37, 0.62 + k * 3.86),
                (0.73, 0.49, 0.1),
            )
        for k in range(14):
            g.box(
                "step" + str(k),
                "gold",
                (-0.74, -1.53, 0.46 + k * 0.353),
                (0.61, 0.078, 0.066),
            )
        g.box("plate", "cream", (0.21, -1.49, 3.82), (0.97, 0.19, 0.66))
        g.sign("P   0" + str(j + 1), (0.21, -1.59, 3.82), 0.24, "navy")
        g.box("tap", "iron", (0.14, -1.64, 1.25), (0.25, 0.53, 0.24))
        g.post("valve", "gold", 0.14, -1.88, 1.24, 0.063, 0.34)
        g.post("wheel", "red", 0.14, -1.88, 1.57, 0.188, 0.065)
        g.post("tube", "iron", 0.14, -1.83, 0.39, 0.122, 0.84)
    f.beam("main", "iron", (13, 4, 6.55), (23, 4, 6.55), 0.24)
    f.beam("riser", "rust", (23, 4, 6.55), (23, 4, 0), 0.23)
    f.box("board", "navy", (0, -17.29, 8.38), (11, 0.29, 1.24))
    f.sign("B E L L P O R T    •    D R Y   D O C K", (0, -17.46, 8.35), 0.42)
    for side in (-1, 1):
        x = side * 6.74
        f.box("leg" + str(side), "rust", (x, -22, 4.31), (0.55, 0.56, 8.62), True)
        f.beam("knee" + str(side), "iron", (x, -22, 6), (x * 0.72, -22, 8.35), 0.31)
    f.box("gantry", "gold", (0, -22, 8.49), (15, 0.8, 0.76))
    f.box("hoist", "iron", (2, -22, 7.87), (1.45, 1.3, 0.76))
    f.post("chain", "iron", 2, -22, 3.8, 0.055, 3.83)
    f.post("hook", "gold", 2, -22, 3.4, 0.29, 0.5, shape="fruit")
    # Sloped ways down from the threshold to tide level.
    for i in range(18):
        f.box(
            f"sleep{i}",
            "timber",
            (0, -27.65 - i * 0.64, -0.105 - i * 0.142),
            (7, 0.54, 0.24),
        )
    for j in (-1, 1):
        f.beam(
            "way" + str(j),
            "iron",
            (j * 2, -27.65, 0.09),
            (j * 2, -38.65, -2.36),
            0.18,
            0.18,
        )
    for i in range(18):
        crate(
            f.child(f"stock{i}", 12 + (i % 6) * 1.09, -11 + (i // 6) * 0.83, 0, 3 * i),
            0,
            0,
            0,
        )


def port(s, positions):
    bridge(s, positions)
    shipyard(s)
    f = s.at("quay", 0, 0, 2)
    for i, (a, b) in enumerate([(-151, 8), (18, 87), (95, 154)]):
        f.box(f"sea{i}", "ashlar", ((a + b) / 2, -24, -2.56), (b - a, 0.68, 5.12), True)
        for j in range(int((b - a) // 2)):
            if abs(a + 1 + j * 2 + 96) <= 4:
                continue
            x = a + 1 + j * 2
            capstone(f.child(f"cap{i}_{x}", x, -23.9), x == -6 and s.params["fairlead"])
        # Odd-length runs end at an opening with a short return.
        f.box(f"stop{i}", "buff", (b - 0.5, -23.9, 0.1125), (0.984, 1.06, 0.225), True)
        for j in range(int((b - a) // 8)):
            x = a + 3 + j * 8
            mooring(f.child(f"cleat{i}_{j}", x, -22.77))
            if j % 4 == 1:
                crate(f.child(f"luggage{i}_{j}", x, -21), 0, 0, 0, 1.34, 1.13)
    for side in (-1, 1):
        x = 13 + side * 4.48
        f.box(str(side), "ashlar", (x, -7.65, -2.49), (0.96, 32.5, 5.1), True)
        f.rail(f"quay{side}", (x, -22, 0), (x, -1, 0))
    # The L-shaped breakwater carries both the breakwater walk and its light.
    f.box("mole", "ashlar", (-96, -49, -2.97), (8, 51, 5.94), True)
    f.box("arm", "ashlar", (-54, -73, -2.97), (76, 8, 5.94), True)
    f.rail("rim", (-92, -76.64, 0), (-22, -76.64, 0), "iron", spacing=1.16)
    for i in range(9):
        mooring(f.child("mooring" + str(i), -88 + i * 8, -70))
    beacon(s.at("beacon", -19.8, -73, 2))
    for i, (x, y, a) in enumerate(
        [
            (-61, -29, 3),
            (-34, -31, 12),
            (-11, -34, 7),
            (14, -40, -17),
            (37, -31, 2),
            (59, -35, 20),
            (-50, -59, 11),
            (114, -34, 34),
        ]
    ):
        boat(s.at(f"skiff{i}", x, y, 0, a), "navy" if i % 2 else "oxide", i != 3)
        u, v, _ = s.at(f"skiff{i}", x, y, 0, a).world((-5.08, 0, 1.36))
        # Two vessels are under way. Tie the others to individual bollards.
        if i not in (3, 6):
            mooring(f.child(f"tie{i}", x - 7, -22.55))
            f.rope(
                f"hawser{i}",
                "timber",
                (u, v, -0.64),
                (x - 7, -22.55, 0.35),
                0.43,
                0.079,
            )
    boat(s.at("lighter", 13, -1, 0, 90), "rust", False)
    # Two sets of cargo gear. The rope carries a sling above the quay.
    for i, x in enumerate((-23, 54)):
        g = f.child(f"crane{i}", x, -19)
        g.box("base", "ashlar", (0, 0, 0.8), (3, 3, 1.6), True)
        g.post("mast", "oak", 0, 0, 1.6, 0.53, 9.2, True)
        g.beam("boom", "timber", (0, 0, 6.25), (6, -6, 9.87), 0.48)
        g.beam("knee", "oak", (0, 0, 3.44), (3.3, -3.3, 8.13), 0.28)
        g.rope("cable", "iron", (0, 0, 10.5), (6, -6, 9.96), 0.12, 0.099)
        g.post("line", "iron", 6, -6, 3.1, 0.046, 6.89)
        g.post("wheel", "gold", 0, 0, 9.32, 0.64, 0.46)
        crate(g.child("cargo", 6, -6, 2), 0, 0, 0, 1.43, 1.12)
    for i in range(6):
        g = f.child(f"customs{i}", -13 - i * 1.21, -6 + (i % 2) * 0.9, 0, 7 * i)
        crate(g, 0, 0, 0, 1.14, 0.81)
        if i % 2:
            crate(g.child("top", 0, 0, 0.85), 0, 0, 0)
