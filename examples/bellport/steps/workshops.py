"""Branch details shared by the port workshops. All dimensions are metres."""

from math import cos, pi, sin

from kit import pot
from stone import acanthus, bracket, compass, course

# Spend the small moving shadows along the close walk and opposite the rooftop.
CLOSE = (
    "plots#loggia_",
    "plots#dyes_",
    "plots#candle_",
    "plots#ferry_",
    "court/",
    "exchange/",
    "inn/",
    "abbey/",
    "tilecourt/",
    "alley/",
)


def blind(f, x, w, h, paint):
    """A pair of louvred panels held by the three existing crosspieces."""
    for side in (-1, 1):
        f.box(
            "stile" + str(side),
            paint,
            (x + side * (w / 2 - 0.019), -0.194, h / 2),
            (0.038, 0.066, h - 0.05),
        )
    for k in range(2):
        for j in range(4):
            f.box(
                f"blade{k}_{j}",
                paint,
                (x, -0.205, (0.15 + k * 0.4 + j * 0.1) * h),
                (w - 0.076, 0.047, h * 0.084),
                pitch=-31,
            )
        f.box(
            f"hinge{k}",
            "iron",
            (x, -0.234, h * (0.1 + 0.8 * k)),
            (w + 0.035, 0.025, 0.039),
        )
        f.box(
            f"pin{k}",
            "brass",
            (x, -0.259, h * (0.1 + 0.8 * k)),
            (0.053, 0.053, 0.045),
            shape="nut",
            pitch=90,
        )


def roof_tiles(f, w, d, z, rise, mat):
    # Round cover tiles ride the joints. Seat their crests beneath the ridge.
    n = round(w / 0.349)
    half = d / 2 + 0.28
    foot = z - 0.28 * 2 * rise / d
    for side in (-1, 1):
        y = d / 2 + side * half
        for i in range(n):
            x = w * ((i + 0.5) / n - 0.5)
            roll = f.child(f"roll{side}_{i}", x, y, foot)
            roll.beam(
                "back",
                ("oxide", "clay", "tile", "clay", "clay")[i % 5]
                if mat == "tile"
                else "gunmetal",
                (0, 0, 0.093),
                (0, -side * half, z + rise - foot + 0.093),
                0.115,
                0.094,
            )
            roll.box(
                "nose",
                "soot",
                (0, side * 0.012, 0.078),
                (0.119, 0.119, 0.055),
                pitch=90,
                shape="round",
            )
    count = round(w / 0.61)
    for j in range(count):
        x = w * ((j + 0.5) / count - 0.5)
        f.box(
            f"cap{j}",
            "oxide" if j % 4 == 2 else "clay",
            (x, d / 2, z + rise + 0.114),
            (0.376, 0.376, w / count - 0.01),
            roll=90,
            shape="round",
        )
    for side in (-1, 1):
        f.post(
            "stop" + str(side),
            "clay",
            side * (w / 2 - 0.165),
            d / 2,
            z + rise + 0.16,
            0.118,
            0.29,
            shape="fruit",
        )


def pots(f):
    f.box("soot", "soot", (0, 0, 0.115), (0.69, 0.71, 0.082))
    for i in (-1, 1):
        x = 0.191 * i
        for j, (z, r, h, m) in enumerate(
            (
                (0.155, 0.146, 0.39, "clay"),
                (0.47, 0.175, 0.103, "oxide"),
                (0.574, 0.129, 0.01, "iron"),
            )
        ):
            f.post(f"pot{i}_{j}", m, x, 0, z, r, h)


def arcade(f, w, i):
    # Each shop owns the pavement up to the joint. Border follows the entire walk.
    pigment = ("oxide", "pine", "indigo", "oxide", "navy", "pine")[i]
    for y in (-0.83, -2.57):
        f.box("listel" + str(y), pigment, (0, y, 0.016), (w, 0.127, 0.032))
        f.box("line" + str(y), "chalk", (0, y + 0.095, 0.016), (w, 0.052, 0.032))
    for j in range(5):
        x = (j - 2) * w / 5
        g = f.child("tile" + str(j), x, -1.664)
        g.box("field", pigment, (0, 0, 0.015), (0.535, 0.535, 0.03), turn=45)
        g.box("rose", "cut", (0, 0, 0.033), (0.308, 0.308, 0.009), turn=45)
        g.box("dot", "oxide", (0, 0, 0.041), (0.136, 0.136, 0.008))
        for s in (-1, 1):
            g.box(
                "tip" + str(s),
                pigment,
                (0, s * 0.555, 0.014),
                (0.151, 0.151, 0.028),
                turn=45,
            )
        f.box("joist" + str(j), "oak", (x, -1.446, 3.734), (0.152, 2.56, 0.193))
        f.box("inlay" + str(j), "buff", (x, -1.446, 3.632), (0.046, 2.27, 0.015))
    for s in (-1, 1):
        g = f.child("fold" + str(s), s * (w * 0.5 - 0.53), 0.014)
        for j in range(4):
            g.box(
                f"slat{j}",
                "timber",
                (-s * 0.069 * j, 0, 1.599),
                (0.058, 0.396, 3.198),
                turn=18 * s * (-1) ** j,
            )
        for k in range(3):
            for d in (-1, 1):
                g.beam(
                    f"scissor{k}_{d}",
                    "iron",
                    (-s * 0.262, -0.234, 0.535 + k * 1.054 + 0.489 * d),
                    (0.056, -0.234, 0.535 + k * 1.054 - 0.489 * d),
                    0.036,
                )
            g.box(
                f"pin{k}",
                "gold",
                (-0.103 * s, -0.262, 0.535 + k * 1.054),
                (0.066, 0.066, 0.035),
                shape="nut",
                pitch=90,
            )
        f.box(
            f"nail{s}",
            "brass",
            (s * 1.544, -0.184, 3.58),
            (0.091, 0.091, 0.043),
            pitch=90,
            shape="round",
        )
    for s in [-1, 1] if i == 5 else [-1]:
        acanthus(f.child("capital" + str(s), s * w / 2, -2.96, 2.94), 0.246)
    g = f.child("badge", w * 0.25, -3.73, 2.348, 90)
    g.box("beam", "oak", (0.036, 0, 0.71), (1.28, 0.099, 0.128))
    for s in (-1, 1):
        g.post("drop" + str(s), "iron", s * 0.183, 0, 0.262, 0.017, 0.423)
    for j, (r, m) in enumerate(
        ((0.364, "brass"), (0.319, pigment), (0.23, "canvas"), (0.158, pigment))
    ):
        g.box(
            str(j),
            m,
            (0, 0, 0),
            (r * 2, r * 2, 0.101 + j * 0.014),
            pitch=90,
            shape="round",
        )
    for k in range(i + 1):
        y = 0.079
        g.box(
            "pip" + str(k),
            "brass",
            (0.103 * sin(2 * pi * k / (i + 1)), 0, 0.103 * cos(2 * pi * k / (i + 1))),
            (0.061, 0.061, y * 2),
            pitch=90,
            shape="nut",
        )


def iron_link(f):
    # End shoes on the returns, transverse ties beneath the public walk.
    for j in range(8):
        x = 12 + j
        f.box("tie" + str(j), "gunmetal", (x, 35.42, 3.83), (0.116, 2.21, 0.193))
        for side in (-1, 1):
            g = f.child(
                f"web{j}_{side}", x, 35.42 + side * 1.12, 3.84, 180 if side == 1 else 0
            )
            g.box("plate", "gunmetal", (0, -0.109, 0), (0.298, 0.06, 0.303))
            g.box("tab", "iron", (0, -0.126, 0.18), (0.125, 0.066, 0.56))
            for k in (-1, 1):
                for m in (-1, 1):
                    g.box(
                        f"bolt{k}_{m}",
                        "brass",
                        (0.093 * k, -0.152, 0.09 * m),
                        (0.043, 0.043, 0.043),
                        pitch=90,
                        shape="nut",
                    )
            if j in (0, 7):
                g.box("shoe", "oxide", (0, 0, -0.21), (0.59, 0.53, 0.154))
                g.box("pad", "cut", (0, 0, -0.365), (0.66, 0.58, 0.166))
    for side in (-1, 1):
        f.box(
            "flange" + str(side),
            "oxide",
            (15.5, 35.42 + side * 1.12, 3.985),
            (7.38, 0.263, 0.058),
        )


def stair_front(f):
    # West elevation of the return. The gallery entrance stays open on the east.
    g = f.child("base", 6, 40.5, 0, -90)
    course(g.child("string", 0, 0, 3.87), 15, 0.48, 0.265)
    for j in range(5):
        x = 3 * (j - 2)
        bracket(g.child(f"heel{j}", x, 0, 3.24), 0.33, 0.31, 0.54)
        if j != 3:
            g.box(f"cellar{j}", "glass", (x, -0.048, 1.876), (1.46, 0.124, 1.27))
            for k in range(6):
                g.post(
                    f"bar{j}_{k}",
                    "iron",
                    x - 0.61 + 0.244 * k,
                    -0.13,
                    1.216,
                    0.031,
                    1.33,
                )
            for k in (-1, 1):
                g.box(
                    f"sill{j}_{k}",
                    "cut",
                    (x, -0.12, 1.87 + k * 0.73),
                    (1.79, 0.274, 0.204),
                )
        else:
            g.box("door", "pine", (x, -0.033, 1.37), (1.72, 0.24, 2.74))
            for k in range(7):
                g.box(
                    "plank" + str(k),
                    "sage",
                    (x + 0.235 * (k - 3), -0.162, 1.35),
                    (0.22, 0.041, 2.7),
                )
            for k in (-1, 1):
                g.box(
                    "jamb" + str(k),
                    "buff",
                    (x + k * 0.98, -0.09, 1.36),
                    (0.24, 0.35, 2.72),
                )
                g.box(
                    "strap" + str(k),
                    "iron",
                    (x, -0.192, 1.35 + k * 0.904),
                    (1.77, 0.046, 0.075),
                )
            g.box("head", "cut", (x, -0.155, 2.867), (2.47, 0.414, 0.29))
            compass(g.child("number", x, -0.184, 1.71), 0.257)
    for z in (8.15, 12.31, 16.47):
        course(f.child(str(z), 9, 33.19, z), 6.42, 0.58, 0.286)
    for x in (6.15, 11.85):
        for j in range(3):
            acanthus(f.child(f"leaf{x}_{j}", x, 33.3, 7.88 + j * 4.19), 0.218)
    for j in range(3):
        pot(f.child("pot" + str(j), 0, 0), 6.39, 37.49 + j * 0.53, 16.8, 0.215)


def balance(f):
    """Twin pans hung from a pinned beam."""
    f.post("plinth", "oak", 0, 0, 0, 0.227, 0.095)
    f.post("stem", "brass", 0, 0, 0.095, 0.047, 0.794)
    f.post("acorn", "brass", 0, 0, 0.856, 0.084, 0.171, shape="fruit")
    f.box("beam", "gunmetal", (0, 0, 0.788), (0.79, 0.053, 0.051))
    f.box(
        "pivot",
        "brass",
        (0, -0.052, 0.788),
        (0.105, 0.105, 0.09),
        pitch=90,
        shape="nut",
    )
    for s in (-1, 1):
        x = s * 0.366
        f.post("pan" + str(s), "brass", x, 0, 0.253, 0.19, 0.041)
        for j in range(3):
            a = j * 2 * pi / 3
            f.beam(
                f"chain{s}_{j}",
                "iron",
                (x, 0, 0.79),
                (x + 0.18 * cos(a), 0.18 * sin(a), 0.284),
                0.014,
            )
        f.post(
            "weight" + str(s),
            "iron",
            x,
            0,
            0.294,
            0.06 if s > 0 else 0.103,
            0.117,
            shape="nut",
        )
        f.post("button" + str(s), "brass", x, 0, 0.411, 0.031, 0.035)


def jar(f, paint):
    for i, (z, r, h, m) in enumerate(
        (
            (0, 0.118, 0.09, paint),
            (0.044, 0.169, 0.283, paint),
            (0.185, 0.163, 0.036, "canvas"),
            (0.29, 0.091, 0.113, paint),
            (0.39, 0.118, 0.05, paint),
            (0.44, 0.079, 0.009, "soot"),
        )
    ):
        f.post(str(i), m, 0, 0, z, r, h, shape="fruit" if i == 1 else "round")


def goods(f, side, i):
    f.box("rail", "oak", (0, -1.122, 2.696), (3.62, 0.13, 0.154))
    f.box("top", "timber", (0, -0.529, 0.873), (3.36, 1.372, 0.09))
    f.box("border", "gold", (0, -1.198, 0.16), (3.19, 0.031, 0.041))
    for s in (-1, 1):
        g = f.child(str(s), 1.76 * s, -1.114)
        g.beam("arm", "oak", (0, 0, 2.04), (-0.59 * s, 0, 2.681), 0.087)
        for k in range(3):
            g.post("tie" + str(k), "brass", 0, 0, 2.025 + k * 0.035, 0.087, 0.028)
        g.box("edge", "oak", (-s * 0.202, -0.103, 0.449), (0.113, 0.139, 0.898))
    if i == 2:
        # The south-facing spice stall shares its measuring tools with the potter.
        balance(f.child("scales", -0.45, -0.796, 0.918))
        for j in range(6):
            jar(
                f.child(
                    "pot" + str(j),
                    0.361 + (j % 3) * 0.422,
                    -0.881 + j // 3 * 0.39,
                    0.918,
                ),
                ("pine", "indigo", "clay")[j % 3],
            )
        for k in range(3):
            f.post(
                "spool" + str(k),
                "oxide" if k == 1 else "saffron",
                -1.13,
                -0.905 + 0.28 * k,
                0.918,
                0.14,
                0.49 - 0.074 * k,
            )
    for j in range(7):
        x = (j - 3) * 0.39
        drop = 0.176 + 0.105 * ((j + i) % 3)
        g = f.child("rack" + str(j), x, -1.118, 2.636 - drop)
        g.post("cord", "oak", 0, 0, 0, 0.014, drop + 0.062)
        if i == 2 or i == 0 and side == 1:
            # Spun pans, blackened outsides and a rolled lip.
            g.box("handle", "brass", (0, 0, -0.065), (0.038, 0.036, 0.177))
            for k, (r, m) in enumerate(
                (
                    (0.164, "oxide"),
                    (0.147, "brass"),
                    (0.126, "soot" if j % 3 else "gunmetal"),
                )
            ):
                g.box(
                    str(k),
                    m,
                    (0, -0.031 * k, -0.286),
                    (r * 2, r * 2, 0.057),
                    pitch=90,
                    shape="round",
                )
        elif i == 1:
            g.box(
                "strip",
                ("saffron", "red", "canvas", "navy", "rose", "oxide", "sage")[j],
                (0, 0, -0.302),
                (0.316, 0.039, 0.618),
            )
            for k in range(2):
                g.box(
                    str(k),
                    "gold",
                    (0, -0.022, -0.531 - 0.041 * k),
                    (0.31, 0.019, 0.019),
                )
        else:
            for k in range(7):
                g.box(
                    str(k),
                    "red" if side < 0 else "gold",
                    (0.064 * cos(k * 2), 0.064 * sin(k * 2), -0.087 - k * 0.054),
                    (0.096, 0.119, 0.19),
                    roll=27 * (-1) ** k,
                    shape="fruit",
                )


def water(f):
    # A cut ring and cast spouts around the visible water. No second disk under the lip.
    for j, (z, r, h, m) in enumerate(
        (
            (0, 2, 0.215, "ashlar"),
            (0.215, 1.701, 0.31, "buff"),
            (0.525, 1.56, 0.088, "pool"),
            (0.613, 0.503, 0.148, "cut"),
            (0.761, 0.337, 0.696, "travertine"),
            (1.4, 0.487, 0.136, "buff"),
            (1.536, 0.738, 0.116, "cut"),
            (1.652, 0.82, 0.156, "buff"),
            (1.808, 0.749, 0.046, "pool"),
            (1.854, 0.196, 0.349, "cut"),
            (2.203, 0.187, 0.318, "brass"),
        )
    ):
        f.post(
            "course" + str(j),
            m,
            0,
            0,
            z,
            r,
            h,
            j < 2,
            shape="fruit" if j == 10 else "round",
        )
    for j in range(20):
        g = f.child(f"rim{j}", 0, 0, 0, 18 * j)
        g.prism(
            "coping",
            "cut" if j % 4 else "buff",
            [(-0.272, -1.754), (0.272, -1.754), (0.229, -1.481), (-0.229, -1.481)],
            0.234,
            0.625,
            flat=True,
        )
    for j in range(8):
        g = f.child("spout" + str(j), 0, 0, 0, 45 * j)
        g.box(
            "spout",
            "brass",
            (0, -0.808, 1.735),
            (0.133, 0.133, 0.268),
            pitch=90,
            shape="nut",
        )
        g.box(
            "mouth",
            "iron",
            (0, -0.944, 1.735),
            (0.093, 0.093, 0.019),
            pitch=90,
            shape="round",
        )
        g.post("flute", "cut", 0, -0.332, 0.755, 0.071, 0.653)

        def stream(t):
            return 0, -0.946 - 0.363 * t, 1.735 + 0.143 * t - 1.268 * t * t

        for k in range(6):
            g.beam(str(k), "pool", stream(k / 6), stream((k + 1) / 6), 0.046)
        g.post("ripple", "canvas", 0, -1.309, 0.602, 0.081, 0.036, shape="fruit")


def barrow(f):
    # An idle handcart. Its handles are propped up beside the wheel chocks.
    f.box("bed", "timber", (0, 0.24, 0.673), (1.17, 1.91, 0.126), True)
    f.box("axle", "iron", (0, 0, 0.515), (0.126, 0.126, 1.72), roll=90, shape="round")
    for side in (-1, 1):
        x = side * 0.474
        f.beam(
            "shaft" + str(side),
            "oak",
            (x, -0.69, 0.585),
            (x, 2.424, 0.537),
            0.082,
            0.113,
        )
        f.box("prop" + str(side), "oak", (x, 1.21, 0.272), (0.102, 0.091, 0.538))
        f.box(
            "chock" + str(side),
            "soot",
            (0.709 * side, -0.419, 0.088),
            (0.226, 0.136, 0.176),
        )
        for k in range(3):
            f.box(
                f"slat{side}_{k}",
                "timber",
                (0.568 * side, 0.239, 0.813 + 0.146 * k),
                (0.071, 1.896, 0.117),
            )
        for j in (-1, 1):
            f.box(
                f"post{side}_{j}",
                "oak",
                (0.609 * side, 0.237 + 0.88 * j, 0.927),
                (0.084, 0.101, 0.653),
            )
        g = f.child("wheel" + str(side), side * 0.714, 0, 0.515, side * 90)
        for j in range(12):
            t = j * pi / 6
            g.wedge(f"felloe{j}", "oak", 0, t, pi / 6, 0.418, 0.498, 0.126)
            g.wedge(f"tyre{j}", "gunmetal", 0, t, pi / 6, 0.498, 0.521, 0.139)
            g.beam(
                f"spoke{j}",
                "timber",
                (0, 0, 0),
                (0.429 * cos(t), 0, 0.429 * sin(t)),
                0.042,
            )
        for j, (r, d, m) in enumerate(
            ((0.131, 0.208, "oak"), (0.096, 0.253, "brass"), (0.06, 0.354, "gunmetal"))
        ):
            g.box(str(j), m, (0, 0, 0), (2 * r, 2 * r, d), pitch=90, shape="nut")
    for j in range(3):
        f.box(
            "tail" + str(j),
            "oxide",
            (0, -0.709, 0.813 + 0.146 * j),
            (1.055, 0.083, 0.12),
        )
    for j in range(8):
        g = f.child(
            "bolt" + str(j), -0.363 + 0.238 * (j % 4), 0.167, 0.872 + j // 4 * 0.224
        )
        g.box(
            "cloth",
            ("red", "madder", "saffron", "canvas")[j % 4],
            (0, 0, 0),
            (0.234, 0.234, 1.417),
            pitch=90,
            shape="round",
        )
        for i in (-1, 1):
            g.box(
                "tie" + str(i),
                "oak",
                (0, 0.454 * i, 0),
                (0.247, 0.247, 0.045),
                pitch=90,
                shape="round",
            )


def trailing(f, length, phase):
    """A woody runner anchored to a planter or trellis, with opposite pairs of leaves."""
    last = (0, 0, 0)
    for i in range(1, 10):
        t = i / 9
        x, y, z = 0.091 * sin(i + phase), -0.126 * t, -length * t
        f.beam("stem" + str(i), "oak", last, (x, y, z), 0.021)
        for j in (-1, 1):
            v = x + j * (0.096 + 0.036 * sin(i * 3 + phase))
            f.box(
                f"leaf{i}_{j}",
                "leaf" if (i + j) % 3 else "pine",
                (v, y, z - 0.026),
                (0.278, 0.109, 0.125),
                turn=27 * j,
                roll=j * (13 + i),
                shape="fruit",
            )
            if (i + phase + j) % 4 == 0:
                f.box(
                    f"bud{i}_{j}",
                    "red",
                    (v, y - 0.06, z),
                    (0.132, 0.105, 0.125),
                    turn=25,
                    shape="fruit",
                )
        last = x, y, z


def terrace(f):
    mat = f.child("finish/mat", 7.503, 34.947, 16.8, -9)
    mat.box("rug", "madder", (0, 0, 0.012), (2.229, 2.78, 0.024))
    for side in (-1, 1):
        for j, m in enumerate(("cream", "navy", "gold")):
            mat.box(
                f"stripe{side}_{j}",
                m,
                (0, side * (1.091 + j * 0.087), 0.028),
                (2.22, 0.053, 0.009),
            )
        for i in range(24):
            mat.box(
                f"tassel{side}_{i}",
                "canvas",
                ((i - 11.5) * 0.092, 1.435 * side, 0.014),
                (0.038, 0.127, 0.018),
            )
        stool = f.child(
            "seat" + str(side),
            7.503 + 0.155 * side,
            34.947 + 0.978 * side,
            16.826,
            13 * side - 9,
        )
        stool.post("seat", "timber", 0, 0, 0.411, 0.292, 0.091, True)
        for i in range(3):
            a = 2 * pi * i / 3
            stool.beam(
                str(i),
                "oak",
                (0.259 * cos(a), 0.259 * sin(a), 0),
                (0.161 * cos(a), 0.161 * sin(a), 0.428),
                0.067,
            )
    f = f.child("finish", 0, 0)
    f.box("spar", "oak", (7.44, 35.573, 19.254), (0.095, 3.015, 0.122), pitch=10.22)
    f.box("trellis", "oak", (7.44, 34.131, 19.022), (2.986, 0.092, 0.122))
    for i in range(6):
        x = 6.28 + 0.447 * i
        trailing(f.child(f"runner{i}", x, 34.091, 19.043), 0.402 + 0.256 * cos(i), i)
    f.box("ledge", "timber", (7.45, 33.274, 17.681), (2.359, 0.347, 0.138))
    for i in range(5):
        x = 6.561 + 0.433 * i
        pot(f.child(f"herb{i}", 0, 0), x, 33.274, 17.75, 0.191)
        trailing(f.child(f"trail{i}", x, 33.11, 17.976), 0.612 + 0.37 * sin(i), i)


def nursery(f, h, phase):
    # Main square trees only. Vary the crown outline and the light through it.
    for i in range(16):
        g = f.child("shoot" + str(i), 0, 0, 0, i * 22.5)
        y = -h * (1.99 + 0.175 * sin(phase + i))
        z = (3.03 + 0.375 * sin(i * 2.6 + phase)) * h
        g.beam("spur", "oak", (0, -0.98 * h, 2.941 * h), (0, y, z), 0.059)
        for j in range(3):
            x = 0.271 * (j - 1)
            g.box(
                str(j),
                ("pine", "leaf", "olive")[(j + i) % 3],
                (x, y, z + 0.094 * j),
                (0.584, 0.831, 0.382),
                turn=38 * j - 42,
                roll=27 * cos(i),
                shape="fruit",
            )
            if (i + j + phase) % 5 == 2:
                g.post(
                    "fruit" + str(j),
                    "orange",
                    x,
                    y - 0.139,
                    z - 0.236,
                    0.083,
                    0.19,
                    shape="fruit",
                )
        g.box("grating", "iron", (0, -0.437, 0.063), (0.044, 0.485, 0.028))
    for j in range(3):
        g = f.child(f"support{j}", 0, 0, 0, j * 120)
        g.beam("stake", "timber", (0, -0.524, 0.057), (0, -0.21, 1.313), 0.061)
    f.post("webbing", "iron", 0, 0, 1.265, 0.257, 0.063)


def cradle(f, width):
    f.box("sleeper", "oak", (0, 0, 0.257), (width * 2 + 0.844, 0.288, 0.17))
    for side in (-1, 1):
        x = width * side
        g = f.child(str(side), x, 0)
        g.box("chock", "timber", (0, 0, 0.436), (0.663, 0.352, 0.211))
        g.beam(
            "shore",
            "timber",
            (0.096 * side, 0, 0.466),
            (-0.156 * side, 0, 1.577),
            0.147,
        )
        g.beam(
            "wedge", "oak", (-0.653 * side, 0, 0.361), (-0.189 * side, 0, 1.301), 0.128
        )
        g.box(
            "saddle",
            "gunmetal",
            (-0.214 * side, 0, 1.538),
            (0.428, 0.358, 0.131),
            roll=side * 23,
        )
        g.box(
            "pin",
            "brass",
            (-0.164 * side, 0, 1.499),
            (0.077, 0.077, 0.416),
            shape="nut",
            pitch=90,
        )
