"""The abbey's west work and its replaceable stone and glass inserts."""

from math import acos, cos, pi, sin

from fronts import roof
from kit import lamp
from stone import compass


def ring(f, r, width, depth, mat, count=24):
    for i in range(count):
        f.wedge(str(i), mat, 0, i * 2 * pi / count, 2 * pi / count, r, r + width, depth)


def disk(f, key, r, y, mat):
    f.box(key, mat, (0, y, 0), (2 * r, 2 * r, 0.076), pitch=90, shape="round")


def rose(f, stars):
    """A single continuous circular seat. All ornament inside can be unpinned."""
    for i, (r, w, d, y, mat) in enumerate(
        (
            (2.86, 0.18, 0.37, 0, "buff"),
            (2.71, 0.15, 0.56, -0.08, "chalk"),
            (2.62, 0.09, 0.398, -0.01, "soot"),
            (2.47, 0.15, 0.28, 0.036, "sand"),
        )
    ):
        ring(f.child("seat" + str(i), 0, y), r, w, d, mat, 36)
    disk(f, "lead", 2.486, 0.17, "indigo")
    g = f.child("lights", 0, 0)
    n = 10 if stars else 14
    color = (
        ("navy", "saffron", "red", "glass")
        if stars
        else ("pool", "indigo", "madder", "navy")
    )
    ring(g.child("hub", 0, -0.093), 0.51, 0.119, 0.216, "buff")
    disk(g, "heart", 0.493, -0.026, "madder")
    compass(g.child("sun", 0, -0.134), 0.414)
    for i in range(n):
        a = 2 * pi * i / n
        b = a + pi / n

        def ray(t, r):
            return (r * cos(t), -0.062, r * sin(t))

        g.beam(f"mullion{i}", "chalk", ray(a, 0.564), ray(a, 2.51), 0.203, 0.097)
        p = g.child("petal" + str(i), 1.959 * cos(b), -0.048, 1.959 * sin(b))
        radius = 0.407 if stars else 0.325
        ring(p.child("eye", 0, 0), radius, 0.083, 0.169, "cut", 12)
        disk(p, "iris", radius, 0.075, color[i % 4])
        disk(p, "gem", 0.118, -0.018, "glow" if i % 2 else "gold")
        for j in (-1, 1):
            lo, mid, hi = ray(b, 0.633), ray(b + j * 0.76 * pi / n, 1.19), ray(b, 1.716)
            g.beam(f"foot{i}_{j}", "buff", lo, mid, 0.128, 0.061)
            g.beam(f"head{i}_{j}", "buff", mid, hi, 0.128, 0.061)
            points = [(v[0], v[2]) for v in (lo, mid, hi)]
            g.prism(f"glass{i}_{j}", color[(i + 1) % 4], points[::j], 0.068, 0.046)
        if stars:
            p.box("lozenge", "brass", (0, -0.133, 0), (0.295, 0.061, 0.295), roll=45)


def ogive(f, half, spring, mouldings, mat):
    """Two circular centres at the jambs. Cut both half arches at the crown."""
    f.box("leaf", mat, (0, 0.064, spring / 2), (2 * half, 0.15, spring))
    for hand in (-1, 1):
        r = half * 2
        for i in range(9):
            start = i * pi / 27
            end = (i + 1) * pi / 27

            def point(t, hand=hand, r=r):
                return (hand * (r * cos(t) - half), spring + r * sin(t))

            # Fan the pointed head from the spring centre.
            f.prism(
                f"head{hand}_{i}",
                mat,
                [(0, spring), point(start), point(end)][::hand],
                0.15,
                0.064,
            )
        inner = r
        for j, (w, depth, tint) in enumerate(mouldings):
            outer = inner + w
            y = -0.052 - depth * 0.5
            f.box(
                f"jamb{hand}_{j}",
                tint,
                (hand * (inner - half + w / 2), y, spring / 2),
                (w, depth, spring),
            )
            # The outer arc ends at its own intersection with the centre line.
            for i in range(9):

                def corner(t, radius, hand=hand):
                    a = acos(half / radius) * t / 9
                    return (hand * (radius * cos(a) - half), spring + radius * sin(a))

                pts = [
                    corner(i, inner),
                    corner(i, outer),
                    corner(i + 1, outer),
                    corner(i + 1, inner),
                ]
                f.prism(f"stone{hand}_{j}_{i}", tint, pts[::hand], depth, y)
            inner = outer


def lancet(g, w, spring):
    r = w / 2
    ogive(g, r, spring, [(0.108, 0.151, "buff"), (0.083, 0.24, "chalk")], "glass")
    for side in (-1, 1):
        g.box(
            "light" + str(side),
            "navy" if side < 0 else "indigo",
            (side * r * 0.5, -0.04, spring * 0.5),
            (r - 0.051, 0.072, spring - 0.088),
        )
        g.beam(
            "rib" + str(side),
            "sand",
            (0, -0.141, spring - 0.494),
            (side * r * 0.72, -0.141, spring + 0.51 * r),
            0.085,
        )
    g.box("bar", "buff", (0, -0.128, spring / 2), (0.096, 0.126, spring))
    for j in range(4):
        g.box(
            "lead" + str(j),
            "brass",
            (0, -0.098, (j + 0.65) * spring / 4),
            (w, 0.068, 0.048),
        )
    g.box("sill", "chalk", (0, -0.108, -0.09), (min(w + 0.532, w * 2.24), 0.445, 0.18))
    ring(
        g.child("foil", 0, -0.136, spring + 0.727 * r),
        0.276 * r,
        0.055,
        0.106,
        "cut",
        10,
    )


def spire(g, height):
    for k, (w, z, h, mat) in enumerate(
        (
            (1.097, 0, 0.197, "cut"),
            (0.727, 0.197, 1.036, "sand"),
            (0.845, 1.233, 0.154, "buff"),
        )
    ):
        g.box(str(k), mat, (0, 0, z + h / 2), (w, w, h))
    for side in (-1, 1):
        g.box(
            "slot" + str(side),
            "soot",
            (side * 0.139, -0.365, 0.716),
            (0.139, 0.031, 0.733),
        )
    g.child("crown", 0, 0, 0, 45).post(
        "stone", "cut", 0, 0, 1.387, 0.624, height, shape="pyramid"
    )
    for i in range(3):
        g.post(
            str(i) + "leaf",
            "chalk",
            0,
            0,
            1.457 + height * (i + 1) / 4,
            0.382 - i * 0.092,
            0.09,
            shape="nut",
        )
    g.post("tip", "gold", 0, 0, height + 1.33, 0.096, 0.432, shape="spire")


def church(f, stars):
    # South façade, flanking chapels and a tall roof. The belfry closes the far end.
    f.box("west", "travertine", (0, 0.44, 7.731), (11.688, 0.876, 15.462), True)
    f.prism(
        "peak",
        "travertine",
        [(-5.844, 15.462), (5.844, 15.462), (0, 20.006)],
        0.842,
        0.441,
    )
    ridge = f.child("ridge", 5.844, 9, 15.462, 90)
    roof(ridge, 18.77, 11.688, 0, 4.544, front_gable=False)
    for hand in (-1, 1):
        f.box(
            "wall" + str(hand),
            "ashlar",
            (hand * 5.627, 9.426, 7.732),
            (0.434, 17.098, 15.464),
            True,
        )
        f.beam(
            "verge" + str(hand),
            "buff",
            (hand * 6, -0.269, 15.409),
            (0, -0.269, 20.136),
            0.444,
            0.34,
        )
        f.beam(
            "bead" + str(hand),
            "chalk",
            (hand * 5.89, -0.497, 15.409),
            (0, -0.497, 20.053),
            0.172,
            0.159,
        )
        for i in range(4):
            g = f.child(f"side{hand}_{i}", hand * 5.844, 3.11 + i * 4.167, 0, 90 * hand)
            lancet(g.child("light", 0, -0.103, 7.46), 2.143, 4.113)
            g.box("heel", "buff", (1.77, -0.381, 4.367), (0.617, 0.762, 8.734), True)
            g.box("spur", "travertine", (1.77, -0.21, 10.744), (0.531, 0.53, 4.02))
            g.box("belt", "sand", (0, -0.081, 7.173), (4.146, 0.286, 0.26))
            g.box("cornice", "cut", (0, -0.138, 14.896), (4.151, 0.396, 0.379))
        for x, h in ((3.594, 15.664), (5.677, 11.466)):
            post = f.child(f"pin{hand}_{x}", hand * x, -0.083)
            post.box(
                "pier",
                "buff",
                (0, -0.155, (h + 3.298) / 2),
                (0.656, 1.045, h - 3.298),
                True,
            )
            post.box("foot", "cut", (0, -0.516, 1.649), (0.91, 0.679, 3.298), True)
            for k in range(3):
                post.box(
                    "course" + str(k),
                    "chalk",
                    (0, -0.26, 3.298 + k * 3.407),
                    (0.936, 1.352, 0.216),
                )
            for side in (-1, 1):
                post.post(
                    "reed" + str(side),
                    "chalk",
                    side * 0.217,
                    -0.689,
                    3.369,
                    0.092,
                    h - 3.369,
                )
            spire(post.child("finial", 0, -0.219, h), 2.088 if x < 4 else 1.626)
        chapel = f.child("aisle" + str(hand), 4.632 * hand, -0.119)
        lancet(chapel.child("lower", 0, 0, 1.367), 0.882, 3.466)
        lancet(chapel.child("upper", 0, 0, 7.474), 0.869, 4.843)
        lamp(chapel.child("lamp", -0.431 * hand, -0.445), 0, 0, 2.341, True)
        for k in range(6):
            f.box(
                f"tooth{hand}_{k}",
                "buff",
                (hand * (0.421 + k * 0.811), -0.167, 18.93 - k * 0.625),
                (0.196, 0.286, 0.694),
            )
    f.box("end", "ashlar", (0, 17.862, 7.719), (10.844, 0.391, 15.438), True)
    for j, z in enumerate((0.424, 6.76, 14.982)):
        f.box(f"band{j}", "buff", (0, -0.093, z), (11.944, 0.42, 0.417))
        f.box(f"drip{j}", "chalk", (0, -0.175, z + 0.227), (12.03, 0.452, 0.138))
    rose(f.child("rose", 0, -0.251, 10.877), stars)
    for j in range(7):
        lancet(
            f.child(f"loft{j}", (j - 3) * 0.8, -0.073, 15.497),
            0.348,
            1.865 - 0.349 * abs(j - 3),
        )
    spire(f.child("crown", 0, 0, 19.806), 1.265)
    # A round-headed pair of doors lives inside the deep pointed portal.
    door = f.child("portal", 0, -0.16, 0.008)
    ogive(
        door,
        1.78,
        3.026,
        [
            (0.082, 0.192, "brass"),
            (0.17, 0.295, "soot"),
            (0.256, 0.5, "sand"),
            (0.116, 0.581, "buff"),
            (0.137, 0.706, "chalk"),
            (0.294, 0.754, "travertine"),
        ],
        "oak",
    )
    for hand in (-1, 1):
        leaf = door.child("leaf" + str(hand), hand * 0.878, -0.052)
        leaf.box("paint", "pine", (0, 0, 1.589), (1.724, 0.124, 3.178))
        for i in range(7):
            leaf.box(
                f"board{i}",
                "sage",
                ((i - 3) * 0.229, -0.081, 1.587),
                (0.205, 0.069, 3.132),
            )
        for k in range(3):
            leaf.box(
                "strap" + str(k),
                "iron",
                (0, -0.133, 0.387 + k * 1.209),
                (1.688, 0.068, 0.143),
            )
            for i in range(5):
                leaf.post(
                    f"boss{k}_{i}",
                    "brass",
                    0.348 * (i - 2),
                    -0.171,
                    0.336 + k * 1.209,
                    0.045,
                    0.102,
                    shape="fruit",
                )
        compass(leaf.child("plate", -hand * 0.438, -0.179, 1.468), 0.272)
        for i in range(3):
            x = hand * (1.92 + i * 0.335)
            door.post(
                f"flute{hand}_{i}", "cut", x, -0.251 - i * 0.234, 0.284, 0.132, 2.473
            )
            for k in range(2):
                door.post(
                    f"foot{hand}_{i}_{k}",
                    "buff",
                    x,
                    -0.251 - i * 0.234,
                    k * 2.758,
                    0.205,
                    0.274,
                    shape="nut",
                )
    door.box("head", "buff", (0, -0.181, 3.257), (3.551, 0.419, 0.178))
    disk(door.child("tympanum", 0, -0.132, 4.259), "dark", 0.806, 0, "navy")
    compass(door.child("finish/sun", 0, -0.213, 4.259), 0.707)
    for i in range(3):
        # Flush thresholds beyond the projecting jambs.
        door.box(
            "threshold" + str(i),
            "flagstone",
            (0, -1.103 - 0.352 * i, 0.027),
            (5.745, 0.343, 0.054),
            True,
        )
