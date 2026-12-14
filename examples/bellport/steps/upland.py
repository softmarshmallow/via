"""The land gate, bell house, divided hill road and electrification."""

from kit import arch, column, lamp, pot
from palace import tower
from stone import course


def crossing(s):
    f = s.at("viaduct", 0, 98, 2)
    arch(f.child("bridge", 0, 0), 5.06, 1.86, 6.38, 0.56, "travertine", 7.63, count=21)
    f.box("road", "flagstone", (0, 0, 7.805), (16, 6.8, 0.39), True)
    for i in (-1, 1):
        f.box(f"bearing{i}", "ashlar", (i * 6.53, 0, 3.815), (2.95, 6.36, 7.63), True)
        for k in (-1, 1):
            g = f.child(f"return{i}_{k}", i * 5.49, k * 3.28)
            g.box("joint", "sand", (0, 0, 0.94), (0.86, 0.58, 1.88), True)
            g.box("cap", "travertine", (0, 0, 1.86), (1.12, 0.85, 0.23))
            g.box("plinth", "ashlar", (0, 0, 8.63), (0.7, 0.7, 1.26), True)
            g.post("stem", "iron", 0, 0, 9.26, 0.074, 1.12)
            lamp(g.child("light", 0, 0, 8.2), 0, -0.51, 1.72)
        f.box(f"lip{i}", "sand", (0, i * 3.29, 7.74), (16, 0.28, 0.32))
        f.rail(f"bar{i}", (-8, 3.13 * i, 8), (8, 3.13 * i, 8))
        for v in (76, 82, 88, 94, 102, 108):
            h = 8 * min(1, max(0, (v - 68) / 20))
            f.box(
                f"bank{i}_{v}",
                "ashlar",
                (i * 5.71, v - 98, h / 2 - 0.12),
                (1.44, 5.96, h + 0.33),
                True,
            )
            f.box(
                f"cap{i}_{v}", "sand", (i * 5.71, v - 98, h + 0.13), (1.62, 5.98, 0.23)
            )
    for j in range(9):
        y = 90 + j * 2.5
        if abs(y - 98) <= 4:
            continue
        for side in (-1, 1):
            f.box(
                f"coping{side}_{j}",
                "travertine",
                (side * 5.7, y - 98, 8.37),
                (1.02, 2.47, 0.42),
            )


def abbey(s):
    f = s.at("abbey", -14, 116, 10)
    from precinct import church

    belfry = f.child("campanile", -3.52, 18.12)
    belfry.box("foundation", "ashlar", (0, 0, 2), (4.084, 4.084, 4), True)
    tower(belfry.child("tower", 0, 0, 4), "bell")
    church(f.child("minster", 0, -2), s.params["stars"])
    row = f.child("arcade", -6.914, -2.5)
    for i in range(7):
        column(row.child(str(i), 0, 0), -3 * i, 0, 3.69)
        if i != 6:
            arch(
                row.child("porch" + str(i), -3 * i - 1.5, 0),
                1.21,
                2.41,
                0.45,
                0.24,
                "sand",
                4.09,
            )
    row.box("roof", "tile", (-9, 1.36, 4.26), (19, 3.79, 0.24))
    row.box("garden", "brick", (-8, 3.08, 0.69), (16, 0.4, 1.38), True)
    row.sign("THE   BELL   GARDEN", (-6, -0.38, 3.92), 0.188)
    # The land entrance carries two open leaves, with pivots on the wall returns.
    north = s.at("north", 0, 176, 20)
    arch(north, 3.25, 3.3, 4, 0.72, "travertine", 7.61)
    for i in (-1, 1):
        g = north.child(f"pier{i}", i * 5.5, 0)
        g.box("tower", "ashlar", (0, 0, 4.76), (4.5, 5, 9.52), True)
        g.box("belt", "sand", (0, 0, 9.5), (4.9, 5.45, 0.36))
        g.post("roof", "tile", 0, 0, 9.66, 3.94, 2.4, shape="pyramid")
        north.box(f"wall{i}", "ashlar", (30 * i, 0, 2.2), (44.56, 2.84, 4.4), True)
        course(north.child(f"cap{i}", 30 * i, 0, 4.4), 44.65, 3.2, 0.363, pitch=1.85)
        course(g.child("finish/crest", 0, -2.61, 9.661), 5.04, 0.567, 0.184)
        for k in (-1, 1):
            g.box(f"slot{k}", "glass", (k * 0.741, -2.538, 6.46), (0.194, 0.21, 1.79))
        for j in range(20):
            north.box(
                f"tooth{i}_{j}",
                "ashlar",
                (i * (8.3 + 2.2 * j), -1, 5.22),
                (1.07, 0.83, 1.01),
            )
        wing = north.child(f"hinge{i}", i * 3.23, -2.35, 0, -i * 77)
        join = wing.child("finish", 0, 0)
        join.beam(
            "brace", "oak", (i * 0.189, -0.189, 0.48), (i * 2.84, -0.189, 3.466), 0.164
        )
        for j in range(3):
            z = 0.54 + j * 1.48
            join.post(f"pintle{j}", "gunmetal", 0, 0, z - 0.22, 0.132, 0.44)
            for k in range(6):
                join.box(
                    f"stud{j}_{k}",
                    "brass",
                    (i * (0.223 + 0.536 * k), -0.143, z),
                    (0.057, 0.057, 0.052),
                    pitch=90,
                    shape="nut",
                )
        wing.box("leaf", "timber", (i * 1.55, 0, 2), (3.1, 0.14, 4), True)
        for j in range(3):
            wing.box(
                f"strap{j}",
                "iron",
                (i * 1.55, -0.09, 0.54 + 1.48 * j),
                (3.11, 0.081, 0.17),
            )
    north.sign("NORTH  •  TOLL", (0, -2.04, 7.27), 0.39, "navy")


def poles(s, positions):
    for name in ("line", "corner", "latch", "endpost"):
        g = s.at(name, *positions[name])
        g.post("trunk", "timber", 0, 0, -0.15, 0.14, 6.22, True)
        g.post("sleeve", "iron", 0, 0, -0.06, 0.18, 1.25)
        g.box("cross", "oak", (0, 0, 5.67), (1.8, 0.14, 0.19))
        for i in (-1, 0, 1):
            g.post("button" + str(i), "ivory", i * 0.71, 0, 5.78, 0.089, 0.22)
            if i:
                g.beam(
                    "brace" + str(i), "iron", (i * 0.76, 0, 5.64), (0, 0, 4.91), 0.054
                )
        if name in ("corner", "latch"):
            g.box("stripe", "gold", (0, 0, 1.24), (0.33, 0.33, 0.18))
    # The engine's linear spans carry the main wire and upper rail from the named sockets.
    for i, (a, b) in enumerate((("line", "corner"), ("latch", "endpost"))):
        f = s.at(f"fence{i}", 0, 0, 0)
        p, q = positions[a], positions[b]
        f.beam(
            "lower",
            "oak",
            (*p[:2], p[2] + 0.56),
            (*q[:2], q[2] + 0.56),
            0.096,
            0.105,
            True,
        )
        for j in range(1, 11):
            x, y, z = [u + (v - u) * j / 11 for u, v in zip(p[:3], q[:3])]
            f.box(f"pale{j}", "timber", (x, y, z + 0.73), (0.13, 0.14, 0.94))
    g = s.at("live", 0, 0, 0)
    a = positions["line"]
    g.rope("drop", "iron", (*a[:2], a[2] + 6), (-20.5, 46, 8), 1.39)
    g.rope("service", "iron", (-20.5, 46, 8), (-21, 38.36, 8.13), 0.6)
    g.box("socket", "iron", (-21, 38.27, 8.13), (0.32, 0.32, 0.42))
    g.post("street", "timber", -20.5, 46, 2, 0.14, 6, True)
    g.box("fuse", "iron", (-20.5, 45.8, 4.2), (0.41, 0.22, 0.68))


def terraces(s):
    f = s.at("terrace", -59, 68, 2)
    # A pair of raised terraces at the vineyard. Leave a gap for the flight.
    for side in (-1, 1):
        for i in range(4):
            x = side * (3.7 + 5 * i)
            f.box(f"seat{side}_{i}", "ashlar", (x, 13, 4), (5, 14, 8), True)
            f.box(f"cap{side}_{i}", "sand", (x, 6.01, 8.13), (5, 0.67, 0.27))
            if i % 2 == 0:
                pot(f.child(f"vine{side}_{i}", x, 6.02, 8.28), 0, 0, 0, 0.43)
    f.stairs("stair", 0, 0, 0, 2.3, 19.9, 8, 47)
    # Two short flights of level rails step up along the abutment.
    for i in range(4):
        g = f.child(f"stepped{i}", 1.62, i * 1.45)
        g.box(
            "block",
            "travertine",
            (0, 0.7, 0.45 * (i + 1)),
            (0.89, 1.45, 0.9 * (i + 1)),
            True,
        )
        g.rail("bar", (0, 0.04, 0.9 * (i + 1)), (0, 1.4, 0.9 * (i + 1)), spacing=0.27)


def upland(s, positions):
    crossing(s)
    abbey(s)
    poles(s, positions)
    terraces(s)
