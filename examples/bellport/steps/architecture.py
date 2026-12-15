"""Three tenancies, the weaver's house and the open linen exchange. Dimensions in metres."""

from math import atan, degrees, hypot, pi

from kit import arch, canopy, lamp, pot

# Centimetre-scale joinery uses the same physical frames as masonry and roofs.
TRADES = {
    "thread": ("RIBBONS", "madder", "canvas", -1),
    "ink": ("INK  &  PAPER", "navy", "saffron", 1),
    "tea": ("TEA", "pine", "cream", -1),
    "oil": ("OLIVE  OIL", "pine", "red", -1),
}


def lease(split):
    # This opening is inside an existing plot. The eastern boundary never moves.
    return {"tea": (0, 3300), "ink": (3300, 7000)} if split else {"ink": (0, 7000)}


def shop_floor(f, width, depth, finish, split):
    f.box("back", finish, (0.12, depth - 0.15, 1.8), (width - 0.24, 0.30, 3.6), True)
    run = {
        "plots#spice_0": {"thread": (0, 6000)},
        "plots#spice_1": lease(split),
        "plots#spice_2": {"oil": (0, 8000)},
    }[f.name]
    counters(f.child("shops", -width / 2, 0), run)


def counters(f, run):
    for name, (a, b) in run.items():
        front(f.child(name, (a + b) / 2000 + 0.12, 0), (b - a) / 1000 - 0.24, name)
        if a:
            f.box(
                "partition_" + name,
                "ashlar",
                (a / 1000 + 0.12, 5, 1.8),
                (0.24, 10, 3.6),
                True,
            )


def front(f, w, trade):
    if w < 3:
        raise ValueError(
            f"{trade} span {w:.3f} m needs 3 m for the door and counter. Move the partition."
        )
    text, paint, cloth, hand = TRADES[trade]
    door = hand * (w / 2 - 0.819)
    dw = w - 1.84
    x = -0.652 * hand
    f.box("head", "buff", (0, 0.26, 3.30), (w, 0.52, 0.60), True)
    for j, u in enumerate((-w / 2 + 0.103, hand * (w / 2 - 1.51), w / 2 - 0.103)):
        g = f.child("pier" + str(j), u, 0)
        g.box("stud", paint, (0, 0.125, 1.69), (0.206, 0.466, 2.62), True)
        for i, (z, r, h) in enumerate(
            (
                (0.19, 0.103, 0.38),
                (0.44, 0.134, 0.095),
                (2.58, 0.126, 0.08),
                (2.73, 0.164, 0.19),
            )
        ):
            g.box(
                "collar" + str(i),
                "ashlar" if i < 2 else "brass",
                (0, 0.11, z),
                (2 * r, 0.547 + i * 0.009, h),
            )
        g.box("bead", "gold", (0, -0.118, 1.51), (0.034, 0.033, 1.96))
    # The recessed door and the display are separate openings. A deep sill
    # carries the glazed case. The outside blind can end before the entry.
    entry = f.child("entry", door, 0)
    entry.box("leaf", paint, (0, 0.347, 1.52), (1.186, 0.108, 2.96), True)
    entry.box("threshold", "travertine", (0, 0.078, 0.059), (1.182, 0.72, 0.118), True)
    for j in range(3):
        z = 0.51 + 0.728 * j
        entry.box(
            "panel" + str(j),
            "oak" if j < 2 else "glass",
            (0, 0.278, z),
            (0.93, 0.043, 0.625),
        )
        for side in (-1, 1):
            entry.box(
                f"filet{j}_{side}",
                "brass",
                (0, 0.242, z + side * 0.275),
                (0.88, 0.035, 0.025),
            )
    entry.post("grip", "gold", hand * 0.366, 0.194, 0.92, 0.042, 0.37)
    entry.box("fan", "glass", (0, 0.277, 2.673), (1.015, 0.045, 0.447))
    for k in range(-2, 3):
        entry.box(
            "fan" + str(k), "gold", (0.193 * k, 0.24, 2.673), (0.021, 0.034, 0.448)
        )
    case = f.child("case", x, 0)
    case.box("plinth", "buff", (0, 0.148, 0.389), (dw, 0.436, 0.778), True)
    case.box("stone", "cut", (0, 0.096, 0.829), (dw + 0.05, 0.64, 0.102), True)
    case.box("recess", "glass", (0, 0.436, 1.93), (dw, 0.078, 2.14), True)
    case.box("counter", "oak", (0, -0.059, 0.94), (dw + 0.08, 0.754, 0.121), True)
    for j in range(2):
        case.box(f"mould{j}", paint, (0, -0.101, 0.114 + 0.54 * j), (dw, 0.108, 0.105))
    n = max(2, round(dw / 0.605))
    for i in range(n):
        u = dw * ((i + 0.5) / n - 0.5)
        case.box(f"field{i}", paint, (u, -0.077, 0.391), (dw / n - 0.035, 0.067, 0.396))
        case.box(
            f"boss{i}", "brass", (u, -0.121, 0.391), (0.132, 0.046, 0.132), roll=45
        )
        case.box(
            f"light{i}",
            "glow" if i % 3 == 0 else "brass",
            (u, 0.371, 2.36),
            (dw / n - 0.062, 0.064, 0.22),
        )
        case.box(
            f"muntin{i}", "timber", (u - dw / n / 2, 0.29, 1.694), (0.05, 0.224, 1.435)
        )
        display = case.child(f"finish/goods{i}", u, 0, 1.001)
        if trade == "thread":
            for j in range(4):
                display.box(
                    "bolt" + str(j),
                    ("cream", "madder", "gold", "saffron")[(j + i) % 4],
                    (0, -0.107, 0.056 + 0.11 * j),
                    (0.425, 0.437, 0.108),
                )
        elif trade == "ink":
            for j in range(3 + i % 2):
                display.box(
                    "book" + str(j),
                    ("rust", "navy", "buff", "sage")[(i + j) % 4],
                    ((j - 1.5) * 0.113, -0.041, 0.191),
                    (0.105, 0.38, 0.382 - 0.023 * ((i + j) % 3)),
                )
                display.box(
                    "band" + str(j),
                    "gold",
                    ((j - 1.5) * 0.113, -0.24, 0.09),
                    (0.105, 0.018, 0.044),
                )
        else:
            pot(display, 0, -0.09, 0, 0.213, False)
    case.box("rail", paint, (0, 0.219, 2.179), (dw, 0.185, 0.105))
    case.box("shelf", "oak", (0, 0.177, 1.684), (dw, 0.424, 0.065))
    # Faceted ends, a gilded keyline and a blade sign with its own fixing.
    fascia = f.child("board", 0, -0.123, 3.133)
    fascia.box("back", paint, (0, 0, 0), (w - 0.031, 0.191, 0.732))
    for sign in (-1, 1):
        fascia.box(
            "edge" + str(sign),
            "brass",
            (0, -0.106, 0.272 * sign),
            (w - 0.146, 0.042, 0.031),
        )
        fascia.box(
            "stop" + str(sign),
            "gold",
            ((w / 2 - 0.227) * sign, -0.116, 0),
            (0.206, 0.058, 0.206),
            roll=45,
        )
    fascia.sign(
        text, (0, -0.134, 0.025), min(0.325, (w - 0.91) / len(text) * 1.29), "cream"
    )
    blade = f.child("blade", door, -0.03, 2.963 if trade == "thread" else 2.763)
    blade.beam("arm", "iron", (0, 0, 0), (0, -1.2, 0), 0.065)
    blade.beam("stay", "iron", (0, 0, 0.429), (0, -0.76, 0.005), 0.047)
    for j in (-1, 1):
        blade.post(str(j), "iron", 0, -0.765 + j * 0.151, -0.218, 0.02, 0.224)
    tag = blade.child("finish", 0, -0.763, -0.436, 90)
    for j, (r, m) in enumerate(((0.353, "brass"), (0.308, paint))):
        tag.box(
            "disc" + str(j),
            m,
            (0, 0, 0),
            (r * 2, r * 2, 0.084 + 0.039 * j),
            pitch=90,
            shape="round",
        )
    for side in (-1, 1):
        tag.child("face" + str(side), 0, 0.075 * side, 0, 90 + 90 * side).sign(
            text[0], (0, 0, 0), 0.314
        )
    canopy(
        case.child("blind", 0, -0.044),
        dw - 0.057,
        1.15 if trade == "ink" else 1.43,
        2.292,
        cloth,
    )
    for side in (-1, 1):
        case.post(
            "catch" + str(side),
            "brass",
            side * (dw / 2 - 0.113),
            -0.171,
            1.93,
            0.033,
            0.84,
        )
    f.box("cornice", "oak", (0, -0.224, 3.524), (w - 0.047, 0.448, 0.15))
    f.light((door, -0.58, 2.21), 2.6, 0.92)


def cloth(width):
    """Keep two jambs still. Equal additions to each stall, in whole mm."""
    if type(width) is not int or width < 16000 or width % 4:
        raise ValueError(
            "Exchange span needs at least 16000 mm in increments of 4 mm. Check the end piers."
        )
    return {
        "linen": (-width // 2, -6000 - (width - 20000) // 4),
        "silk": (-6000 - (width - 20000) // 4, -1800),
        "crossing": (-1800, 1800),
        "sacks": (1800, 5700 + (width - 20000) // 4),
        "canvas": (5700 + (width - 20000) // 4, width // 2),
    }


def bourse(f, run, blocked):
    """Each pier belongs to a single station. The stalls reference both of their neighbours."""
    bays = list(run.items())
    ends = [("west", bays[0][1][0])] + [(key, b) for key, (_, b) in bays]
    for key, mm in ends:
        g = f.child("pier/" + key, mm / 1000, 0)
        g.box("shoe", "ashlar", (0, 0, 0.173), (0.889, 0.977, 0.346), True)
        g.box("base", "cut", (0, 0, 0.441), (0.753, 0.863, 0.19), True)
        g.box("shaft", "travertine", (0, 0, 1.642), (0.58, 0.716, 2.212), True)
        for k in range(5):
            g.box(
                "joint" + str(k),
                "buff",
                (0, 0, 0.713 + k * 0.41),
                (0.592, 0.729, 0.037),
            )
        for side in (-1, 1):
            g.post("reed" + str(side), "chalk", 0.206 * side, -0.357, 0.52, 0.079, 2.25)
        for i, (z, w, h) in enumerate(
            ((2.786, 0.68, 0.076), (2.912, 0.775, 0.176), (3.063, 0.894, 0.126))
        ):
            g.box(
                "cap" + str(i),
                ("brass", "buff", "cut")[i],
                (0, 0, z),
                (w, w + 0.146, h),
            )
        g.box("rear", "brick", (0, 2.688, 2.78), (0.58, 0.54, 5.56), True)
        g.beam("tie", "oak", (0, 0, 5.427), (0, 2.75, 5.427), 0.24, 0.243)
    for key, (a, b) in bays:
        w = (b - a) / 1000
        x = (a + b) / 2000
        g = f.child("arch/" + key, x, 0)
        r = w / 2 - 0.338
        arch(g.child("ring", 0, 0), r, 3.126, 0.63, 0.338, "travertine", 6.09, 17)
        # A projecting archivolt stops short of both adjacent spans.
        for i in range(17):
            g.wedge(
                "label" + str(i),
                "buff" if i % 2 else "chalk",
                3.126,
                i * pi / 17 + 0.003,
                pi / 17 - 0.006,
                r + 0.03,
                r + 0.246,
                0.139,
                -0.389,
            )
        g.box(
            "key",
            "brass",
            (0, -0.499, 3.126 + r + 0.132),
            (0.243, 0.154, 0.353),
            roll=45,
        )
        g.box("crown", "brick", (0, 0, 6.25), (w - 0.01, 0.686, 0.32))
        for k in range(7):
            g.box(
                "tooth" + str(k),
                "sand",
                (w * ((k + 0.5) / 7 - 0.5), -0.326, 6.245),
                (0.172, 0.29, 0.23),
            )
        g.box("roof", "tile", (0, 1.344, 6.062), (w - 0.008, 4.151, 0.174), pitch=-14)
        g.box("back", "timber", (0, 2.69, 5.406), (w - 0.01, 0.587, 0.461))
        if key == "crossing":
            g.sign("L I N E N    C O U R T", (0, -0.502, 3.937), 0.176)
            g.box("sign", "navy", (0, -0.436, 3.918), (2.51, 0.107, 0.527))
            for side in (-1, 1):
                g.post(str(side), "brass", side * 0.98, -0.43, 4.16, 0.025, 0.385)
            if blocked:
                g.box("bar", "oak", (0, 0, 1.422), (w - 0.58, 0.264, 0.253), True)
            continue
        stall = f.child("stall/" + key, x, 0)
        span = w - 0.608
        tint = {
            "linen": "madder",
            "silk": "saffron",
            "sacks": "pine",
            "canvas": "navy",
        }[key]
        stall.box("table", "oak", (0, 0.372, 0.85), (span, 1.09, 0.162), True)
        stall.box("skirt", tint, (0, 0.26, 0.413), (span - 0.083, 0.86, 0.787), True)
        stall.box("rack", "timber", (0, 2.63, 1.857), (span, 0.194, 3.714), True)
        stall.box("tie", "oak", (0, 2.61, 4.998), (span, 0.301, 0.147))
        for j in range(round(span / 0.323)):
            u = span * ((j + 0.5) / round(span / 0.323) - 0.5)
            stall.box(f"screen{j}", "timber", (u, 2.62, 4.348), (0.081, 0.163, 1.279))
        for side in (-1, 1):
            stall.beam(
                "strut" + str(side),
                "timber",
                (side * span * 0.48, 0.289, 3.732),
                (side * span * 0.48, 1.841, 5.381),
                0.171,
            )
        stall.box("bar", "brass", (0, 1.573, 3.116), (span, 0.112, 0.11))
        for side in (-1, 1):
            stall.beam(
                "support" + str(side),
                "oak",
                (side * (span / 2 - 0.059), 0, 3.11),
                (side * (span / 2 - 0.059), 2.67, 3.11),
                0.13,
            )
        canopy(stall.child("canopy", 0, 0.173), span - 0.1, 1.044, 2.532, tint)
        n = round(span / 0.464)
        for i in range(n):
            u = span * ((i + 0.5) / n - 0.5)
            mat = (tint, "canvas", "red", "saffron", "indigo")[i % 5]
            h = 1.79 - 0.107 * (i % 4)
            stall.box(
                "roll" + str(i),
                mat,
                (u, 0.314, 1.091),
                (0.314, 0.314, 0.948),
                pitch=90,
                shape="round",
            )
            stall.box(
                "end" + str(i),
                "buff",
                (u, -0.167, 1.091),
                (0.207, 0.207, 0.054),
                pitch=90,
                shape="round",
            )
            stall.box(
                "fold" + str(i),
                mat,
                (u, 1.563, 3.19 - h / 2),
                (span / n - 0.031, 0.091, h),
            )
            stall.box(
                "braid" + str(i),
                "gold",
                (u, 1.503, 3.32 - h),
                (span / n - 0.053, 0.039, 0.051),
            )
        for i in range(2):
            stall.box(
                "binding" + str(i),
                "brass",
                (0, -0.211, 0.223 + i * 0.44),
                (span - 0.161, 0.06, 0.045),
            )


def casement(f, width, height, paint, *, damage=False, opening=False):
    """Paired leaves swing about their outer pins. The damaged side keeps its frame."""
    f.box("glass", "glass", (0, 0.016, height / 2), (width, 0.086, height))
    for j in range(4):
        f.box(
            "cross" + str(j),
            "oak",
            (0, -0.067, height * (j + 0.2) / 3.4),
            (width, 0.108, 0.046),
        )
    f.box("bar", "timber", (0, -0.084, height / 2), (0.089, 0.159, height))
    f.box("sill", "cut", (0, -0.13, -0.074), (width + 0.403, 0.48, 0.144))
    f.box("hood", "buff", (0, -0.124, height + 0.086), (width + 0.33, 0.38, 0.172))
    for side in (-1, 1):
        x = side * (width / 2 + 0.071)
        f.box(
            "jamb" + str(side), "chalk", (x, -0.085, height / 2), (0.142, 0.262, height)
        )
        g = f.child(
            "leaf" + str(side),
            x + side * 0.076,
            -0.242,
            0,
            -side * (36 if side == 1 else 17),
        )
        length = width / 2
        for k in (0, 1):
            g.box(
                f"stile{k}",
                paint,
                (side * (0.038 + k * (length - 0.076)), 0, height / 2),
                (0.076, 0.078, height),
            )
            z = 0.122 if k == 0 else height - 0.122
            g.box(
                f"rail{k}",
                paint,
                (side * length / 2, 0, z),
                (length - 0.15, 0.081, 0.244),
            )
            g.post(f"pin{k}", "brass", 0, 0, z - 0.12, 0.032, 0.241)
            g.box(
                f"hinge{k}",
                "iron",
                (side * length * 0.331, -0.052, z),
                (length * 0.668, 0.031, 0.063),
            )
            for i in range(2):
                g.post(
                    f"rivet{k}_{i}",
                    "brass",
                    side * (0.083 + i * length * 0.413),
                    -0.071,
                    z - 0.026,
                    0.021,
                    0.053,
                )
        n = round((height - 0.488) / 0.138)
        for k in range(n):
            if damage and side == 1 and k in (2, 3, 5):
                continue
            snap = damage and side == 1 and k == 4
            g.box(
                f"slat{k}",
                "timber" if snap else paint,
                (side * length / 2, -0.037, 0.244 + (k + 0.5) * (height - 0.488) / n),
                (length - 0.146, 0.063, (height - 0.488) / n * 0.81),
                pitch=37,
                roll=-14 if snap else 0,
            )
    if opening:
        f.box("kick", "brass", (0, -0.098, 0.237), (width, 0.095, 0.294))


def verandah(f, width):
    f.box("deck", "oak", (0, -0.594, -0.093), (width, 1.305, 0.186), True)
    f.box("fascia", "rust", (0, -1.27, -0.078), (width + 0.1, 0.111, 0.237))
    for i in (-1, 1):
        x = i * (width / 2 - 0.094)
        f.beam("bracket" + str(i), "oak", (x, 0, -1.13), (x, -1.096, -0.188), 0.156)
        f.rail(
            "return" + str(i),
            (x, -1.17, 0.01),
            (x, -0.156, 0.01),
            spacing=0.258,
            posts=False,
        )
        pot(f.child(f"finish/herb{i}", x * 0.74, -0.76), 0, 0, 0, 0.285)
    f.rail(
        "iron",
        (-width / 2 + 0.094, -1.17, 0.01),
        (width / 2 - 0.094, -1.17, 0.01),
        spacing=0.24,
    )
    for j in range(5):
        f.box(
            "diamond" + str(j),
            "brass",
            ((j - 2) * width * 0.18, -1.225, 0.636),
            (0.126, 0.038, 0.126),
            roll=45,
        )


def dwelling(f, levels, extra, damage):
    """An eight metre party-wall plot, with the return on its west side."""
    if levels not in (1, 2, 3):
        raise ValueError("Choose one to three upper levels on Copper Street")
    f.box("footing", "ashlar", (0, 4, -0.37), (8, 8, 0.74), True)
    f.box("stone", "buff", (0, 0.223, 1.73), (7.99, 0.446, 3.46), True)
    f.box("rear", "sienna", (0, 7.88, 1.73), (8, 0.24, 3.46), True)
    for i in (-1, 1):
        f.box(
            "masonry" + str(i),
            "ashlar",
            (i * 3.883, 4.08, 1.73),
            (0.234, 7.35, 3.46),
            True,
        )
        for k in range(8):
            f.box(
                f"quoin{i}_{k}",
                "cut" if k % 2 else "buff",
                (3.662 * i, -0.058, 0.216 + 0.432 * k),
                (0.58 + 0.154 * (k % 2), 0.272, 0.416),
            )
    door = f.child("lobby", 0.52, -0.066)
    door.box("oak", "oak", (0, 0, 1.23), (1.488, 0.158, 2.46))
    for k in range(7):
        door.box(
            "board" + str(k),
            "timber",
            ((k - 3) * 0.19, -0.092, 1.088),
            (0.177, 0.062, 2.176),
        )
    arch(door.child("jamb", 0, -0.081), 0.729, 2.19, 0.43, 0.219)
    door.box("fan", "glass", (0, 0, 2.168), (1.46, 1.46, 0.17), pitch=90, shape="round")
    for side in (-1, 1):
        door.box(
            "post" + str(side),
            "cut",
            (side * 0.841, -0.061, 1.096),
            (0.224, 0.396, 2.192),
        )
        door.box(
            "strap" + str(side),
            "iron",
            (0, -0.162, 1.11 + 0.788 * side),
            (1.396, 0.086, 0.141),
        )
    door.box("step", "travertine", (0, -0.156, 0.089), (2.14, 0.714, 0.178), True)
    lamp(door.child("coach", -1.05, -0.443), 0, 0, 2.21, True)
    for key, x in (("west", -2.272), ("east", 2.431)):
        casement(f.child(key, x, -0.083, 0.87), 1.107, 1.524, "pine")
    z = 3.46
    for k in range(levels):
        h = (3.452, 2.977, 2.681)[k]
        g = f.child(("parlour", "looms", "loft")[k], 0, -0.65, z)
        g.box(
            "face",
            ("peach", "cream", "rust")[k],
            (0, 0.147, h / 2),
            (7.996, 0.294, h),
            True,
        )
        g.box("back", "rose", (0, 8.523, h / 2), (7.966, 0.254, h), True)
        for side in (-1, 1):
            g.box(
                "side" + str(side),
                "lime",
                (3.872 * side, (0.77 + 8.396) / 2, h / 2),
                (0.256, 8.396 - 0.77, h),
                True,
            )
            # The jetty owns the whole end grain. Fill only between the
            # top of this plate and the underside of the next one.
            lower, upper = 0.172, h - (0.114 if k + 1 < levels else 0)
            g.box(
                "return" + str(side),
                "lime",
                (3.872 * side, (0.294 + 0.77) / 2, (lower + upper) / 2),
                (0.256, 0.77 - 0.294, upper - lower),
                True,
            )
        g.box("jetty", "oak", (0, 0.293, 0.029), (8, 0.954, 0.286), True)
        g.box("band", "brass", (0, -0.189, 0.088), (7.952, 0.037, 0.046))
        for j in range(11):
            x = (j - 5) * 0.767
            if k == 0:
                g.box(f"tail{j}", "timber", (x, 0.233, -0.188), (0.162, 1.039, 0.193))
                g.beam(f"knee{j}", "oak", (x, 0.675, -0.79), (x, -0.132, -0.26), 0.134)
        for j, x in enumerate((-3.885, -0.258, 1.353, 3.89)):
            g.box("post" + str(j), "oak", (x, -0.052, h / 2), (0.155, 0.206, h - 0.16))
        for j in range(3):
            g.box(
                "frieze" + str(j),
                "timber",
                (0, -0.075, h - 0.154 - j * 0.138),
                (7.975, 0.157, 0.069),
            )
        g.box(
            "projection",
            "sienna",
            (-2.049, -0.374, h / 2),
            (3.341, 0.761, h - 0.036),
            True,
        )
        g.box("apron", "oak", (-2.049, -0.456, 0.052), (3.489, 0.91, 0.236))
        for side in (-1, 1):
            g.box(
                "edge" + str(side),
                "oak",
                (-2.049 + side * 1.588, -0.786, h / 2),
                (0.143, 0.164, h - 0.047),
            )
            if k == 0:
                g.beam(
                    "cantilever" + str(side),
                    "timber",
                    (-2.049 + side * 1.49, 0.589, -1.302),
                    (-2.049 + side * 1.49, -0.783, -0.089),
                    0.198,
                )
        casement(
            g.child("sash", -2.049, -0.815, 0.674),
            1.423,
            h - 1.21,
            "navy" if k else "sage",
            damage=damage and k == 0,
        )
        if k == 0:
            casement(
                g.child("french", 2.566, -0.087, 0.236),
                1.097,
                h - 0.867,
                "pine",
                opening=True,
            )
            verandah(g.child("gallery", 2.566, -0.041, 0.165), 2.429)
        elif extra and k == 1:
            casement(
                g.child("doors", 2.566, -0.087, 0.235),
                1.097,
                h - 0.854,
                "rust",
                opening=True,
            )
            verandah(g.child("gallery", 2.566, -0.041, 0.158), 2.429)
        else:
            casement(g.child("light", 2.566, -0.087, 0.76), 1.085, h - 1.348, "sage")
        g.box("vent", "glass", (0.551, -0.023, h * 0.583), (0.675, 0.152, 0.916))
        for i in range(3):
            g.box(
                "lattice" + str(i),
                "gold",
                (0.551 + (i - 1) * 0.145, -0.129, h * 0.583),
                (0.046, 0.061, 0.903),
            )
        z += h
    cross_roof(f.child("roof", 0, -0.65, z))


def cross_roof(f):
    """Cut the front roof back to the two valleys. Plan origin at the eave."""

    # Main slope z = .55*y. Cross slope z = 1.65 - |x+2.05|.
    def plane(g, name, points, slope):
        # Rotate a flat section about its horizontal baseline.
        g.prism(name, "tile", [(x, y * hypot(1, slope)) for x, y in points], 0.14)
        row = g.parts[name]
        row[2:5] = g.world((*points[0], points[0][1] * slope))
        row[9] = round(-90 + degrees(atan(slope)), 5)

    plane(
        f, "west", [(-4, 0), (-3.7, 0), (-2.05, 3), (-2.05, 4.325), (-4, 4.325)], 0.55
    )
    plane(f, "east", [(-0.4, 0), (4, 0), (4, 4.325), (-2.05, 4.325), (-2.05, 3)], 0.55)
    plane(
        f.child("back", 0, 8.65, 0, 180),
        "slope",
        [(-4, -0.24), (4, -0.24), (4, 4.325), (-4, 4.325)],
        0.55,
    )
    valley = f.child("valley", -2.05, 0)
    for i in (-1, 1):
        # Local run follows the cross ridge, rising from each eave.
        g = valley.child("side" + str(i), i * 1.65, 0, 0, 90 * i)
        pts = [(-1.239, 0), (0, 0), (3, 1.65), (-1.239, 1.65)]
        if i < 0:
            pts = [(-x, y) for x, y in reversed(pts)]
        plane(g, "slope", pts, 1)
        valley.beam(
            "flash" + str(i),
            "gunmetal",
            (i * 1.65, 0, 0.06),
            (0, 3, 1.71),
            0.177,
            0.108,
        )
        valley.beam(
            "barge" + str(i), "oak", (i * 1.65, -1.225, 0), (0, -1.225, 1.65), 0.163
        )
        f.prism(
            "gable" + str(i), "sienna", [(0, 0), (8.65, 0), (4.325, 2.37875)], 0.194
        )
        row = f.parts["gable" + str(i)]
        row[2:5] = f.world((i * 3.9, 0, 0))
        row[8] = 90
    valley.prism("cheek", "cream", [(-1.65, 0), (1.65, 0), (0, 1.65)], 0.18, -0.718)
    valley.box("tie", "oak", (0, -0.809, -0.014), (3.467, 0.279, 0.211))
    valley.box(
        "oculus",
        "navy",
        (0, -0.843, 0.514),
        (0.697, 0.697, 0.17),
        pitch=90,
        shape="round",
    )
    valley.box("star", "brass", (0, -0.947, 0.514), (0.303, 0.073, 0.303), roll=45)
    valley.box("cap", "clay", (0, 0.886, 1.727), (0.23, 4.332, 0.197))
    for j in range(17):
        f.box(f"crown{j}", "clay", ((j - 8) * 0.47, 4.325, 2.471), (0.457, 0.295, 0.25))
    for j in range(30):
        x = -3.884 + j * 0.268
        start = max(0, (1.65 - abs(x + 2.05)) / 0.55)
        f.beam(
            f"pan{j}",
            "clay",
            (x, start, 0.077 + start * 0.55),
            (x, 4.325, 2.453),
            0.083,
            0.064,
        )
    for j in range(8):
        for side in (-1, 1):
            t = 0.11 + j * 0.198
            valley.beam(
                f"roll{side}_{j}",
                "clay",
                (side * t, -1.232, 1.73 - t),
                (side * t, (1.65 - t) / 0.55, 1.73 - t),
                0.085,
                0.073,
            )
    for j in range(2):
        x = 3.721
        f.box(
            "clamp" + str(j),
            "brass",
            (x, -0.148, -0.511 - j * 2.2),
            (0.19, 0.271, 0.084),
        )
    f.box("gut", "iron", (1.78, -0.106, -0.068), (4.45, 0.194, 0.142))
    f.post("down", "iron", 3.721, -0.17, -f.o[2] + 2.18, 0.082, f.o[2] - 2.236)
    f.box("stack", "brick", (2.72, 5.211, 2.315), (0.634, 0.636, 2.557))
    for i in range(3):
        f.box(
            "cap" + str(i),
            "buff",
            (2.72, 5.211, 3.267 + i * 0.175),
            (0.752, 0.731, 0.081),
        )
