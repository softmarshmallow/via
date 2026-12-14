"""Reused civic fabric and the public route up through the east wing."""

from math import cos, pi, sin

import workshops
from exchange import bell_finish, hall_finish
from fronts import roof, window
from kit import arch, canopy, column, crate, lamp, pot
from stone import archivolt, compass, gatehouse


def gate(s):
    f = s.at("gate", 0, 0, 2)
    for k, (x, r, d) in enumerate([(0, 3.65, 4.2), (13, 4.4, 2.8)]):
        for i in range(6):
            arch(
                f.child(f"vault{k}_{i}", x, 0.8 + 1.6 * i),
                r,
                d,
                1.6,
                0.76,
                "ashlar",
                9.7,
            )
        for i in (0, 1):
            front = f.child(f"rim{k}_{i}", x, 9.62 * i, 0, i * 180)
            arch(front, r - 0.11, d, 0.34, 1.01, "travertine")
            for side in (-1, 1):
                u = (r + 0.43) * side
                front.box(f"foot{side}", "sand", (u, 0, 0.29), (1.24, 0.95, 0.58))
                front.box(f"post{side}", "ashlar", (u, 0, d / 2), (0.91, 0.68, d))
                front.box(f"cap{side}", "sand", (u, 0, d - 0.2), (1.3, 1, 0.39))
            front.box("key", "sand", (0, -0.26, r + d + 0.41), (0.73, 0.44, 1.45))
    for i, (x, w) in enumerate([(-8.03, 8.76), (6.125, 4.95), (21.2, 7.6)]):
        pier = f.child("pier" + str(i), x, 4.8)
        pier.box("core", "ashlar", (0, 0, 1.6), (w, 9.59, 16.2), True)
        for side in (-1, 1):
            t = pier.child(str(side), 0, 4.96 * side, 0, 180 if side == 1 else 0)
            for j in range(2):
                t.box(
                    f"slot{j}", "glass", ((j - 0.5) * 1.42, 0, 6.8), (0.24, 0.16, 1.55)
                )
            lamp(t.child("beacon", 0, 0), 0, -0.52, 3.2, True)
            if i == 0 and side == -1:
                t.box("tower", "travertine", (0, 4.95, 10.8), (w, 9.4, 2.25))
                t.box("battlement", "sand", (0, 4.95, 12), (w + 0.43, 9.62, 0.32))
    for z in (9.78, 10.32):
        f.box(f"cornice{z}", "sand", (6.35, 4.8, z), (37.4, 10.45, 0.28))
    for i in range(29):
        f.box(f"crest{i}", "ashlar", (-12 + i * 1.29, 0, 10.95), (0.84, 0.79, 1))
    for side in (-1, 1):
        for j in (1.6, 4.8, 8.0):
            g = f.child(f"bay{side}_{j}", 3.6 * side, j, 0, -side * 90)
            g.box("plinth", "travertine", (0, -0.085, 0.41), (1.1, 0.45, 0.82), True)
            g.box("jamb", "travertine", (0, 0, 2.1), (0.75, 0.4, 4.2))
            g.box("capital", "sand", (0, 0, 4.05), (1.05, 0.7, 0.32))
            trim = g.child("finish", 0, 0)
            for z in (0.86, 1.17, 3.57, 3.72, 4.14):
                trim.box("bead" + str(z), "cut", (0, -0.071, z), (1.13, 0.672, 0.068))
            for k in (-1, 1):
                trim.post(
                    "pilaster" + str(k), "buff", k * 0.331, -0.198, 0.87, 0.117, 2.74
                )
            trim.box("relief", "soot", (0, -0.193, 2.378), (0.405, 0.126, 2.178))
            for k in (-1, 1):
                trim.box(
                    "fillet" + str(k),
                    "chalk",
                    (k * 0.209, -0.245, 2.378),
                    (0.046, 0.066, 2.21),
                )
            compass(trim.child("rose", 0, -0.274, 1.76), 0.244)
            lamp(g.child("sconce", 0, 0), 0, -0.69, 2.8, True)
    for i in (1.6, 4.8, 8.0):
        rib = f.child(f"rib{i}", 0, i)
        arch(rib, 3.41, 4.2, 0.39, 0.3, "travertine")
        archivolt(rib.child("finish", 0, 0), 3.34, 4.2, 0.243, 0.126, 17, "cut")
    gatehouse(f.child("finish", 0, 0))
    f.sign("B E L L P O R T", (0, -0.751, 9.792), 0.324, "cream")
    if s.params["block"]:
        f.box("fallen", "brick", (0, 4, 1.3), (8, 0.6, 2.6), True)


def tower(f, kind):
    clock = kind == "clock"
    w = 4.5 if clock else 4
    h = 21 if clock else 18
    f.box("shaft", "ochre" if clock else "travertine", (0, 0, h / 2), (w, w, h), True)
    for z in (h * 0.55, h - 5.2, h - 0.16):
        f.box("course" + str(z), "sand", (0, 0, z), (w + 0.53, w + 0.53, 0.36))
    for i in range(4):
        g = f.child("face" + str(i), 0, 0, 0, i * 90).child("front", 0, -w / 2)
        g.box("edge", "sand", (w / 2 - 0.19, -0.08, h * 0.5), (0.36, 0.26, h))
        if clock:
            dial = g.child("dial", 0, 0, h - 2.72)
            for j, (r, m) in enumerate(
                ((1.98, "travertine"), (1.8, "navy"), (1.6, "cream"))
            ):
                dial.box(
                    str(j),
                    m,
                    (0, -0.09 - 0.078 * j, 0),
                    (r * 2, r * 2, 0.11),
                    pitch=90,
                    shape="round",
                )
            for j in range(12):
                a = j * pi / 6
                dial.box(
                    f"tick{j}",
                    "navy",
                    (1.36 * cos(a), -0.32, 1.36 * sin(a)),
                    (0.31, 0.058, 0.088),
                    roll=j * 30,
                )
            dial.beam("minute", "iron", (0, -0.36, 0), (0.69, -0.36, 1.06), 0.114)
            dial.beam("hour", "iron", (0, -0.36, 0), (-0.84, -0.36, 0.49), 0.152)
        else:
            window(g.child("shutters", 0, 0, h - 4.2), 1.18, 2.6, "rust")
        column(g.child("capital", 0, 0, h), w * 0.39, 0.48, 3.52, 0.26)
        arch(g.child("bellarch", 0, 0.48, h), 1.15, 2.18, 0.51, 0.29, "sand", 3.71)
    f.post("bell", "gold", 0, 0, h + 1.12, 1, 1.54, shape="spire")
    f.post("lip", "ochre", 0, 0, h + 1.05, 1.02, 0.18)
    f.post("tie", "iron", 0, 0, h + 2.25, 0.13, 1.6)
    f.box("eave", "navy", (0, 0, h + 3.88), (w + 0.56, w + 0.56, 0.39))
    f.child("roof", 0, 0, 0, 45).post(
        "cupola", "copper", 0, 0, h + 4, 3.64, 4.6, shape="pyramid"
    )
    bell_finish(f.child("finish", 0, 0), w, h, clock)
    f.post("lantern", "gold", 0, 0, h + 8.25, 0.38, 0.8, shape="fruit")
    f.post("finial", "copper", 0, 0, h + 8.75, 0.082, 1.54)


def hall(s):
    f = s.at("exchange", -5, 39, 2)
    # Portico with occupied rooms behind it, an upper textile exchange and open arcades.
    for i in range(6):
        g = f.child(f"bay{i}", (i - 2.5) * 3.56, 0)
        column(g.child("col", 0, 0), -1.78, 0, 3.14, 0.305)
        if i == 5:
            column(g.child("end", 0, 0), 1.78, 0, 3.14, 0.305)
        arch(g.child("span", 0, 0), 1.46, 3.14, 0.64, 0.31, "travertine", 5.13)
        g.box("shop", "oak", (0, 3.82, 2.55), (3.55, 0.42, 5.1), True)
        g.box("sign", "navy", (0, 3.51, 2.99), (3.16, 0.22, 0.59))
        g.sign(
            ("SALT", "OIL", "POST", "LOANS", "SPICE", "WOOL")[i], (0, 3.38, 2.97), 0.25
        )
        canopy(g.child("shade", 0, 3.66), 3.43, 2.37, 2.52)
        g.box("wall", "rose", (0, 0.19, 8.46), (3.56, 0.48, 6.5), True)
        g.box("sill", "sand", (0, -0.19, 5.96), (2.96, 0.62, 0.26))
        g.box("pilaster", "travertine", (1.63, -0.19, 8.47), (0.29, 0.31, 6.38))
        g.box("banner", "madder", (1.62, -0.45, 7.32), (0.62, 0.085, 3.75))
        g.box("braid", "gold", (1.62, -0.51, 5.68), (0.62, 0.05, 0.14))
    hall_finish(f.child("finish", 0, 0))
    f.box("ceiling", "sand", (0, 4.35, 5.15), (21.6, 10, 0.35), True)
    f.box("back", "peach", (0, 9.24, 5.84), (21.36, 0.38, 11.68), True)
    for side in (-1, 1):
        f.box(str(side), "peach", (10.53 * side, 4.83, 8.51), (0.3, 9.4, 6.4), True)
    roof(f, 21.65, 9.64, 11.7, 2.35)
    tower(s.at("clock", 1.95, 43.56, 2), "clock")


def square(s):
    f = s.at("market", 0, 0, 2)
    for side in (-1, 1):
        for i, y in enumerate((14.25, 18.39, 22.5, 27.45)):
            if side < 0 and i == 3:
                continue
            g = f.child(f"stall{side}_{i}", side * 5.3, y, 0, -90 * side)
            canopy(
                g.child("sail", 0, 1.38), 3.96, 3.63, 2.68, "red" if i != 2 else "cream"
            )
            for k in (-1, 1):
                for j in (-1, 1):
                    g.box(
                        f"stay{k}_{j}",
                        "timber",
                        (k * 1.76, j * 1.11, 1.46),
                        (0.1, 0.1, 2.92),
                        True,
                    )
            g.box("linen", "madder", (0, -0.53, 0.44), (3.21, 1.31, 0.88), True)
            workshops.goods(g.child("finish", 0, 0), side, i)
            if i == 2:
                continue
            for k in range(3):
                crate(
                    g.child(str(k), 0, 0),
                    k - 1,
                    -0.62,
                    0.918,
                    0.92,
                    0.28,
                    ("gold", "red", "olive", "orange", "lime")[(i + k) % 5],
                )
    workshops.water(f.child("well", -6.2, 30.33))
    workshops.barrow(f.child("barrow", -8.36, 25.77, 0, 13))
    for j, y in enumerate((18, 27, 34)):
        z = 6.22 + 0.38 * j
        f.rope(f"cord{j}", "iron", (-13, y, z), (17, y, z), 1.8)
        for k in range(27):
            t = (k + 0.5) / 27
            f.box(
                f"flag{j}_{k}",
                ("madder", "gold", "cream", "red")[k % 4],
                (-13 + t * 30, y, z - 0.41 - 7.2 * t * (1 - t)),
                (0.55, 0.055, 0.82),
                roll=180,
                shape="gable",
            )


def court(s):
    f = s.at("court", 0, 0, 2)
    # Enclosed entry with full-height piers at both ends of a barrel passage.
    for x in (16.4, 22.6):
        arch(f.child(str(x), x, 29, 0, 90), 1.61, 2.23, 0.54, 0.34, "sand", 4.16)
    for side in (-1, 1):
        f.box(
            f"wall{side}",
            "ochre",
            (19.5, 29 + side * 2.29, 3.36),
            (7, 1.12, 6.72),
            True,
        )
        if side < 0:
            f.box(
                f"garden{side}",
                "peach",
                (29, 29 + side * 4.72, 1.27),
                (12, 0.43, 2.54),
                True,
            )
        lamp(
            f.child(f"hall{side}", 19.5, 29 + side * 1.18, 0, 180 if side < 0 else 0),
            0,
            0,
            2.48,
            True,
        )
    f.box("room", "lime", (19.5, 29, 5.41), (7, 3.61, 2.67), True)
    roof(f.child("tiles", 19.5, 26.1), 7.28, 5.8, 6.74, 1.32)
    for j in range(3):
        window(
            f.child(f"street{j}", 16, 27.4 + j * 1.62, 4.58, -90),
            0.82,
            1.22,
            "sage",
            False,
        )
    f.box("paving", "mosaic", (29.45, 32.52, 0.035), (12.9, 15.82, 0.07), True)
    f.box("back", "lime", (36, 32.4, 3.4), (0.45, 16.2, 6.8), True)
    f.box("north", "peach", (27, 40.43, 3.6), (18, 0.42, 7.2), True)
    for i in range(5):
        window(
            f.child("window" + str(i), 35.8, 26.9 + i * 2.8, 3.32, -90), 1.1, 2, "pine"
        )
        pot(f.child("shrub" + str(i), 0, 0), 34.57, 26.43 + i * 2.6, 0.076, 0.45)
    # Rise to a landing at y=38, turn west onto the gallery and cross the alley.
    f.stairs("court", 29, 30, 0.07, 2.45, 7.8, 4.13, 23)
    f.box("landing", "mosaic", (29, 39, 4.09), (3.62, 2.42, 0.22), True)
    f.box("gallery", "timber", (23.085, 38.96, 4.09), (8.21, 2.5, 0.22), True)
    f.box("turn", "timber", (20.25, 35.965, 4.09), (2.5, 3.49, 0.22), True)
    for x in (19.2, 23.4, 27.35, 30.6):
        column(f.child("loggia" + str(x), 0, 0), x, 38, 3.98, 0.21)
    f.rail("porch", (21.54, 37.81, 4.2), (27.7, 37.81, 4.2))
    f.rail("east", (21.45, 34.24, 4.2), (21.45, 37.72, 4.2))
    f.rail("west", (19.08, 36.68, 4.2), (19.08, 40.15, 4.2))
    # The end shoes continue into the two landings. The street below remains open.
    f.box("link", "timber", (15.5, 35.42, 4.09), (7, 2.4, 0.22), True)
    for j, y in enumerate((34.3, 36.54)):
        f.box(f"iron{j}", "iron", (15.5, y, 3.84), (7.62, 0.18, 0.31))
        f.rail(f"rail{j}", (12, y, 4.2), (19, y, 4.2))
        for k in range(7):
            f.beam(
                f"truss{j}_{k}",
                "iron",
                (12 + k, y, 4.24 + (k % 2) * 0.9),
                (13 + k, y, 5.14 - (k % 2) * 0.9),
                0.083,
            )
    workshops.terrace(f)
    workshops.iron_link(f.child("finish/link", 0, 0))
    workshops.stair_front(f.child("finish/stair", 0, 0))
    # The stepped house. Three flights around shared landings lead to a shaded roof.
    f.box("base", "ochre", (9, 40.5, 1.95), (6, 15, 3.9), True)
    f.box("stoop", "sand", (9, 35, 4.05), (6, 4, 0.3), True)
    f.stairs("up", 7.5, 37, 4.2, 2.75, 8, 4.2, 24)
    f.box("mid", "mosaic", (9, 46.5, 8.22), (6, 3, 0.36), True)
    f.child("second", 10.5, 45, 8.4, 180).stairs("up", 0, 0, 0, 2.75, 8, 4.2, 24)
    f.box("turn_high", "timber", (9, 35, 12.43), (6, 4, 0.34), True)
    f.stairs("last", 7.5, 37, 12.6, 2.75, 8, 4.2, 24)
    f.box("return_high", "mosaic", (10.5, 41, 16.63), (3, 8, 0.34), True)
    f.box("last_landing", "mosaic", (9, 46.5, 16.63), (6, 3, 0.34), True)
    f.box("roof", "flagstone", (9, 35, 16.63), (6, 4, 0.34), True)
    f.box("endwall", "rose", (9, 47.99, 10.12), (6, 0.3, 12.44), True)
    for x in (6.15, 11.85):
        f.box("cheek" + str(x), "ochre", (x, 42.42, 10.16), (0.29, 10.83, 12.52), True)
        f.rail("parapet" + str(x), (x, 33.18, 16.8), (x, 36.98, 16.8))
        for j in range(3):
            column(f.child(f"upper_{x}_{j}", x, 33.3, 4.2 + j * 4.19), 0, 0, 4.17, 0.19)
            if j or x < 10:
                window(
                    f.child(
                        f"return{x}_{j}",
                        x + (0.12 if x > 10 else -0.12),
                        35.16,
                        5.44 + 4.18 * j,
                        90 if x > 10 else -90,
                    ),
                    1.19,
                    1.9,
                    "navy",
                )
                f.box(
                    f"panel{x}_{j}",
                    "peach",
                    (x, 35.16, 6.29 + j * 4.18),
                    (0.24, 3.62, 4.18),
                    True,
                )
            for k in range(3):
                window(
                    f.child(
                        f"side{x}_{j}_{k}",
                        x + (0.146 if x > 9 else -0.146),
                        39 + k * 3,
                        5.48 + j * 4,
                        90 if x > 9 else -90,
                    ),
                    1.16,
                    1.93,
                    "navy",
                )
    for j in range(3):
        arch(
            f.child(f"front{j}", 9, 33.25, 4.2 + 4.16 * j),
            2.48,
            1.22,
            0.37,
            0.36,
            "sand",
            4.13,
        )
    f.box("screen", "rose", (9, 33.49, 9.8), (5.36, 0.19, 5.29), True)
    for i in (-1, 1):
        window(
            f.child(f"stairwindow{i}", 9 + i * 1.12, 33.36, 9.09), 1.17, 1.85, "navy"
        )
    f.rail("view", (6.14, 33.07, 16.8), (11.86, 33.07, 16.8))
    f.rail("east_edge", (11.83, 37, 16.8), (11.83, 47.84, 16.8))
    f.rail("rear", (6.15, 47.86, 16.8), (11.85, 47.86, 16.8))
    f.rail("well", (9.07, 37.07, 16.8), (9.07, 44.89, 16.8))
    f.rail("well_end", (6.19, 37, 16.8), (8.94, 37, 16.8))
    canopy(f.child("shade", 7.44, 37, 16.8), 3.08, 2.87, 2.21)
    for i in (-1, 1):
        for j in (34.18, 36.85):
            f.box(
                f"canvas{i}_{j}",
                "oak",
                (7.44 + i * 1.35, j, 18.06),
                (0.115, 0.115, 2.53),
            )
    pot(f.child("fig", 0, 0), 11.42, 33.67, 16.8, 0.49)
    # Public exit from gallery to lane level, sharing no steps with the court.
    f.child("exit", 8.7, 26, 0).stairs("return", 0, 0, 0, 2.5, 7, 4.2, 24)
