"""The port's cut stone. A pitch includes the joint. Courses have two finished ends."""

from math import ceil, cos, pi, sin


def intervals(length, pitch, joint):
    """Lay out even cuts in local mm. Reserve a whole joint only between pieces."""
    if pitch <= 0 or not 0 <= joint < pitch // 4 or length < pitch // 2:
        raise ValueError("No seat for a half stone")
    count = ceil((length + joint) / (pitch + joint))
    run = length + joint
    return [(i * run // count, (i + 1) * run // count - joint) for i in range(count)]


def course(f, length, depth, h, pitch=1.2, joint=0.014, mat="cut"):
    """Weathered cap with two sloped shoulders. Local origin at the middle of its seat."""
    a = depth / 2
    edge = min(h * 0.42, depth * 0.19)
    toe = min(0.035, h * 0.12)
    cross = [
        (-a + toe, 0),
        (a - toe, 0),
        (a, toe),
        (a, h - edge),
        (a - edge, h),
        (-a + edge, h),
        (-a, h - edge),
        (-a, toe),
    ]
    for j, (lo, hi) in enumerate(
        intervals(round(length * 1000), round(pitch * 1000), round(joint * 1000))
    ):
        bay = f.child(str(j), (hi + lo) / 2000 - length / 2, 0, 0, 90)
        bay.prism("coping", mat if j % 5 else "buff", cross, (hi - lo) / 1000)


def tablet(g, w, h, d, cut, mat):
    """Clipped corners seen in elevation."""
    a, b = w / 2, h / 2
    g.prism(
        "panel",
        mat,
        [
            (-a + cut, -b),
            (a - cut, -b),
            (a, -b + cut),
            (a, b - cut),
            (a - cut, b),
            (-a + cut, b),
            (-a, b - cut),
            (-a, -b + cut),
        ],
        d,
    )


def compass(f, r, ground="navy", petal="gold"):
    """Eight winds. The same badge appears on the customs keys, hall and tide clock."""
    for j, (size, mat) in enumerate(
        ((1, "buff"), (0.93, ground), (0.84, "brass"), (0.78, ground))
    ):
        f.box(
            "rim" + str(j),
            mat,
            (0, -(0.012 + j * 0.031), 0),
            (2 * size * r, 2 * size * r, 0.032),
            pitch=90,
            shape="round",
        )
    for i in range(8):
        a = pi * i / 4
        tip = r * (0.74 if i % 2 == 0 else 0.58)
        f.prism(
            f"point{i}",
            petal if i % 2 == 0 else "cream",
            [
                (radius * cos(a + t), radius * sin(a + t))
                for radius, t in ((r * 0.25, -0.32), (tip, 0), (r * 0.25, 0.32))
            ],
            0.045,
            -0.14,
        )
    f.box(
        "boss",
        "brass",
        (0, -0.155, 0),
        (0.54 * r, 0.54 * r, 0.078),
        pitch=90,
        shape="round",
    )


def capstone(g, replace=False):
    """A 1.984 m quay stone, with a mechanically replaceable, flush wear plate."""
    # One support owns the seat. The partition owns only the 60 mm finish.
    g.box("seat", "proxy", (0, 0, 0.1125), (1.984, 1.06, 0.225), True)
    a = 0.53
    g.child("bed", 0, 0, 0, 90).prism(
        "heel",
        "marl",
        [
            (-a + 0.022, 0),
            (a - 0.022, 0),
            (a, 0.022),
            (a, 0.114),
            (0.45, 0.165),
            (-0.45, 0.165),
            (-a, 0.114),
            (-a, 0.022),
        ],
        1.984,
    )
    deck = g.child("top", 0, 0, 0.165)
    if replace:
        for j, (insert, *bounds) in enumerate(replace):
            x, y, u, v = (n / 1_000_000 for n in bounds)
            key = "insert" if insert else "cut" + str(j)
            deck.box(
                key,
                "iron" if insert else "cut",
                ((x + u) / 2, (y + v) / 2, 0.03),
                (u - x, v - y, 0.06),
            )
        fairlead(g.child("fitting", 0, 0, 0.225))
    else:
        deck.box("lid", "cut", (0, 0, 0.03), (1.984, 0.9, 0.06))
    # The iron cramps are common to both states, outside the rebate.
    for side in (-1, 1):
        x = side * 0.872
        g.box("tie" + str(side), "iron", (x, 0, 0.236), (0.086, 0.62, 0.022))
        for k in (-1, 1):
            g.post(f"pin{side}_{k}", "brass", x, k * 0.246, 0.247, 0.026, 0.027)


def fairlead(g):
    """Twin upright rollers and a horizontal sleeve carried by two cheeks."""
    for side in (-1, 1):
        x = side * 0.362
        g.post("foot" + str(side), "rust", x, 0, 0, 0.19, 0.062)
        g.post("roller" + str(side), "gunmetal", x, 0, 0.062, 0.124, 0.396)
        g.post("lip" + str(side), "iron", x, 0, 0.458, 0.168, 0.055)
        g.post("nut" + str(side), "brass", x, 0, 0.513, 0.061, 0.055, shape="nut")
        for k in (-1, 1):
            for j in (-1, 1):
                u, v = x + 0.151 * j, 0.218 * k
                g.post(f"washer{side}_{j}_{k}", "gunmetal", u, v, 0, 0.049, 0.012)
                g.post(
                    f"stud{side}_{j}_{k}",
                    "brass",
                    u,
                    v,
                    0.012,
                    0.034,
                    0.031,
                    shape="nut",
                )
        g.box(
            "swage" + str(side),
            "brass",
            (side * 0.206, 0, 0.111),
            (0.202, 0.202, 0.031),
            roll=90,
            shape="round",
        )
    g.box(
        "sleeve", "gunmetal", (0, 0, 0.111), (0.18, 0.18, 0.39), roll=90, shape="round"
    )
    g.box("body", "proxy", (0, 0, 0.25), (1.08, 0.46, 0.5), True)


def archivolt(f, r, spring, depth, band, stones, mat="cut", joint=0.017, drop=0.03):
    """A concentric run of radiating, individually replaceable blocks."""
    for i in range(stones):
        a = i * pi / stones + joint / (2 * r)
        b = (i + 1) * pi / stones - joint / (2 * r)
        key = i == stones // 2
        inner = r - (drop if key else 0)
        outer = r + band + (0.09 if key else 0)
        f.wedge(
            f"cut{i}",
            "chalk" if key else ("buff" if i % 5 == 1 else mat),
            spring,
            a,
            b - a,
            inner,
            outer,
            depth + (0.1 if key else 0),
        )


def acanthus(f, r):
    # Two staggered rows of cut leaves below the square abacus.
    for j in range(8):
        g = f.child("leaf" + str(j), 0, 0, 0, j * 45)
        g.prism(
            "blade",
            "buff",
            [
                (-r * 0.16, 0),
                (r * 0.16, 0),
                (r * 0.39, r * 0.51),
                (0, r * 0.93),
                (-r * 0.39, r * 0.51),
            ],
            0.32 * r,
            -1.15 * r,
        )
        g.beam("vein", "chalk", (0, -1.28 * r, 0.02), (0, -1.41 * r, 0.84 * r), 0.049)
        if j % 2:
            g.box(
                "curl",
                "cut",
                (0, -1.46 * r, 0.89 * r),
                (0.67 * r, 0.67 * r, 0.47 * r),
                pitch=90,
                shape="round",
            )
            g.box(
                "bud",
                "buff",
                (0, -1.72 * r, 0.89 * r),
                (0.32 * r, 0.32 * r, 0.09 * r),
                pitch=90,
                shape="round",
            )


def bracket(f, span, depth, height, mat="buff"):
    # Projected stone corbel, cut in side elevation.
    g = f.child("foot", 0, 0, 0, 90)
    g.prism(
        "toe",
        mat,
        [
            (-0.19 * depth, 0),
            (0, 0),
            (0, height),
            (-depth, height),
            (-depth, 0.72 * height),
        ],
        span,
    )
    f.box(
        "ledge",
        "cut",
        (0, -depth * 0.56, height + 0.046),
        (span * 1.27, depth * 1.18, 0.092),
    )


def cornice(f, length, depth, pitch=0.64):
    """Origin at wall plane and underside of the lowest band."""
    f.box("filet", "buff", (0, -depth * 0.19, 0.036), (length, depth * 0.4, 0.072))
    f.box("shadow", "soot", (0, -depth * 0.12, 0.171), (length, depth * 0.28, 0.198))
    n = max(2, round(length / pitch))
    for j in range(n):
        x = (j + 0.5) * length / n - length / 2
        f.box(
            f"dentil{j}",
            "cut",
            (x, -depth * 0.47, 0.171),
            (length / n * 0.48, depth * 0.7, 0.198),
        )
    f.box("drip", "chalk", (0, -depth * 0.5, 0.322), (length, depth, 0.104))
    course(f.child("crown", 0, -depth * 0.48, 0.374), length, depth * 1.19, 0.164)


def gatehouse(f):
    # The sea-facing skin is worn at the sill. On the town side, short
    # drainage spouts return water from the parapet between the two entries.
    f.box("bed", "marl", (6.35, 4.8, 10.05), (37.19, 9.72, 0.26))
    for side in (0, 1):
        face = f.child(f"face{side}", 6.32, 9.62 * side, 0, side * 180)
        cornice(face.child("entablature", 0, -0.08, 9.2), 37.4, 0.53, 0.48)
        for i in range(25):
            bracket(
                face.child("console" + str(i), (i - 12) * 1.475, -0.02, 8.67),
                0.39,
                0.4,
                0.438,
            )
        for k, (x, r, d) in enumerate(((0, 3.65, 4.2), (13, 4.4, 2.8))):
            g = face.child(f"arch{k}", (x - 6.32) * (-1 if side else 1), 0)
            archivolt(g.child("band", 0, -0.202), r - 0.105, d, 0.73, 0.62, 17)
            archivolt(g.child("rim", 0, -0.24), r + 0.545, d, 0.39, 0.265, 25, "buff")
            archivolt(
                g.child("inner", 0, -0.283),
                r - 0.169,
                d,
                0.71,
                0.127,
                19,
                "chalk",
                0.007,
            )
            key = g.child("key", 0, -0.59, d + r + 0.4)
            tablet(key, 1.02, 1.21, 0.275, 0.202, "buff")
            compass(key.child("seal", 0, -0.14), 0.442)
            for j in (-1, 1):
                pier = g.child("spring" + str(j), j * (r + 0.418), -0.347)
                for n in range(5):
                    h = (d - 0.93) / 5
                    pier.box(
                        f"drum{n}",
                        "cut" if n % 2 else "buff",
                        (0, 0, 0.58 + (n + 0.5) * h),
                        (0.957, 0.17, h - 0.014),
                    )
                pier.box(
                    "impost", "chalk", (0, -0.065, d - 0.144), (1.412, 0.492, 0.164)
                )
                pier.box(
                    "astragal", "buff", (0, -0.045, d - 0.39), (1.248, 0.364, 0.105)
                )
                pier.box("shoe", "marl", (0, -0.012, 0.25), (1.33, 0.497, 0.5))
                pier.box("sill", "cut", (0, -0.044, 0.537), (1.39, 0.561, 0.114))
        for j, x in enumerate((-10.95, -6.31, 6.06, 19.46, 23.66)):
            g = face.child(f"pier{j}", (x - 6.32) * (-1 if side else 1), 0)
            for n in range(13):
                z = 0.71 * n
                w = 1.08 if n % 2 else 1.38
                g.box(
                    f"quoin{n}",
                    "buff" if n % 3 else "cut",
                    (0, -0.075, z + 0.348),
                    (w, 0.276, 0.696),
                )
            g.box("base", "marl", (0, -0.16, 0.37), (1.62, 0.48, 0.74))
            g.box("band", "chalk", (0, -0.172, 0.81), (1.68, 0.535, 0.142))
            g.box("pier_cap", "cut", (0, -0.2, 8.7), (1.52, 0.62, 0.22))
            if j in (0, 2, 4):
                bracket(g.child("spout", 0, -0.22, 7.64), 0.42, 1.08, 0.41, "marl")
                for k in (-1, 1):
                    g.box(
                        f"cheek{k}",
                        "cut",
                        (k * 0.215, -0.89, 8.12),
                        (0.123, 1.22, 0.193),
                    )
                g.box("gully", "soot", (0, -0.88, 8.067), (0.31, 1.24, 0.13))
        # Paired vents above the older, filled doorways.
        for j, x in enumerate((-8.03, 21.2)):
            g = face.child(f"vents{j}", (x - 6.32) * (-1 if side else 1), -0.15, 6.8)
            for k in (-1, 1):
                u = 0.71 * k
                g.box("light" + str(k), "navy", (u, -0.09, 0), (0.296, 0.077, 1.46))
                for m in (-1, 1):
                    g.box(
                        f"frame{k}_{m}",
                        "cut",
                        (u + m * 0.219, -0.138, 0),
                        (0.146, 0.21, 1.48),
                    )
                for m in range(5):
                    g.box(
                        f"louvre{k}_{m}",
                        "oak",
                        (u, -0.152, m * 0.23 - 0.45),
                        (0.29, 0.16, 0.123),
                        pitch=28,
                    )
                arch = g.child(f"eyebrow{k}", u, -0.115)
                archivolt(arch, 0.152, 0.74, 0.272, 0.144, 5, joint=0.008)
            g.box("lintel", "buff", (0, -0.137, -0.839), (2.44, 0.52, 0.19))
            g.box("sill", "chalk", (0, -0.124, -0.725), (2.61, 0.6, 0.07))
    # The crown follows both sides of the roof walk and returns into corner posts.
    for i in range(29):
        x = -12 + i * 1.29
        course(f.child(f"tooth{i}", x, 0, 11.45), 1.035, 1.015, 0.22)
    f.box("rear", "ashlar", (10.48, 9.31, 10.81), (28.83, 0.58, 0.7))
    course(f.child("rear_cap", 10.48, 9.31, 11.16), 29, 0.78, 0.24)
    course(f.child("end", 24.55, 4.88, 10.46, 90), 8.27, 1, 0.32)
    # Timber inspection shelter on the east end. Open sides frame the beacon.
    h = f.child("tide_station", 20.87, 4.66, 10.46)
    for side in (-1, 1):
        for j in (-1, 1):
            g = h.child(f"upright{side}_{j}", side * 2.76, j * 1.9)
            g.box("plinth", "cut", (0, 0, 0.31), (0.51, 0.51, 0.62))
            g.box("post", "oak", (0, 0, 1.66), (0.246, 0.246, 2.08))
            g.beam("brace", "oak", (0, 0, 1.78), (-0.88 * side, 0, 2.64), 0.154)
            g.beam("strut", "oak", (0, 0, 1.73), (0, -0.84 * j, 2.65), 0.146)
        h.box("lintel" + str(side), "oak", (0, side * 1.9, 2.76), (6.52, 0.24, 0.27))
        h.box("side" + str(side), "timber", (side * 2.76, 0, 2.77), (0.255, 4.58, 0.23))
        h.box(
            "skin" + str(side),
            "tile",
            (0, side * 1.216, 3.223),
            (6.52, 2.635, 0.154),
            pitch=-side * 22,
        )
        h.box("bench" + str(side), "timber", (side * 2.76, 0, 0.46), (0.52, 3.58, 0.18))
    h.box("ridge", "clay", (0, 0, 3.78), (6.64, 0.34, 0.23))
    for j in range(12):
        for k in (-1, 1):
            h.box(
                f"tail{j}_{k}",
                "oak",
                ((j - 5.5) * 0.561, 1.186 * k, 3.071),
                (0.11, 2.614, 0.15),
                pitch=-22 * k,
            )
    h.post("staff", "oak", -3.79, 0, 0, 0.12, 5.47)
    h.post("button", "brass", -3.79, 0, 5.41, 0.175, 0.31, shape="fruit")
    h.box("signal", "madder", (-2.63, 0, 4.83), (2.32, 0.071, 0.97))
    h.box("code", "cream", (-3.12, 0, 4.83), (0.41, 0.089, 0.97))
    for k in range(2):
        g = f.child(f"hatch{k}", -1.78 + k * 11.2, 4.7, 10.46)
        g.box("sill", "buff", (0, 0, 0.165), (3.64, 2.48, 0.33))
        for i in range(10):
            g.box(
                f"board{i}",
                "timber",
                ((i - 4.5) * 0.333, 0, 0.383),
                (0.32, 2.19, 0.106),
            )
        for side in (-1, 1):
            g.box(
                "strap" + str(side),
                "iron",
                (side * 1.18, 0, 0.463),
                (0.111, 2.24, 0.056),
            )
    # The charge board sits proud of the dentils on two headed pins.
    f.box("tablet", "navy", (0, -0.606, 9.782), (4.38, 0.206, 0.627))
    for k in (-1, 1):
        f.box(
            "gilt" + str(k),
            "brass",
            (0, -0.728, 9.782 + k * 0.28),
            (4.45, 0.084, 0.058),
        )
