"""The eastern leases. Design in ENU mm, cut stock in the port's metre frames."""

from math import atan2, cos, degrees, hypot, sin

from fronts import roof, window
from kit import arch, canopy, column, lamp, pot

GATE, SHOP = "plots#spice_3", "plots#spice_4"


def plan(positions, params):
    def site(key):
        x, y, z, angle = positions[key]
        if angle or z != 2:
            raise ValueError("The spice leases need the south street at +2 m")
        return round(x * 1000), round(y * 1000)

    a, y = site(GATE)
    x, front = site(SHOP)
    depth = params.get("perfume_mm", 10000)
    if front != y or x - a != 6000 or not 9000 <= depth <= 10000:
        raise ValueError("Refit the two plots or keep the perfume lease at 9 to 10 m")
    back = front + depth
    lane, north = back + 2250, back + 4500
    door, pier = 35000, x - 3000
    low, high = 6200, 6800
    # Even if the link is missing, the shop still owes this approach and opening.
    turn = [pier + 300, lane - 1000, low, pier + 2300, lane + 1000, low + 2100]
    under = [a - 100, 26100, 2000, a + 1100, 30200, 4100]
    rise = [[pier - 10000, lane, 2000], [pier, lane, low]]
    link = [[x, north, low], [x, door, high]]
    climb = [
        [51000, lane, 2000],
        *rise,
        [pier + 1300, lane, low],
        [x, lane, low],
        [x, back - 600, low],
        [x, front + 2000, low],
    ]
    porch = [[x, front + 2000, low], [x, lane, low], *link, [x, door + 2100, high]]
    lane_walk = [
        [a, 13650, 2000],
        [a, 24000, 2000],
        [a + 500, 26100, 2000],
        [a + 500, 29900, 2000],
        [a + 1500, 31100, 2000],
        [a + 1500, 38000, 2000],
        [55000, 39000, 2000],
        [51000, 39000, 2000],
        [51000, 28000, 2000],
    ]
    return dict(
        gate=[a, y],
        shop=[x, front],
        rear=back,
        tea=[x, door, high],
        turn=turn,
        under=under,
        rise=rise,
        link=link,
        rim=[pier, x + 3000, north, low],
        opening=[x - 1250, x + 1250],
        grip_end=params.get("end_grip", False),
        floor="attar/floor",
        grips=["attar/west_bar_1", "attar/east_bar_1"],
        fixtures={
            "link": "crossing/deck",
            "rise": "stair/flight_slope",
            "top": "stair/flight_t22",
            "porch": "tea/porch",
            "pane": SHOP + "/light1/pane",
        },
        light=[x + 900, front - 450, 7200, x + 2100, front - 290, 8700],
        light_use=params.get("light_use", "clear"),
        yard=[pier, back, 2000, x + 3000, north, 2000],
        use=params.get("yard_use", "drying"),
        walks={
            "silk": lane_walk,
            "market": lane_walk[::-1],
            "blend": climb,
            "tea": porch,
            "return_tea": porch[::-1] + climb[-2::-1],
            "cloth": [[51000, 28000, 2000], [51000, 39000, 2000]],
            "diagonal": [[65375, 39000, 2000], [70625, 25000, 2000]],
        },
    )


def lantern(f):
    # An octagonal copper roof rests on a pierced drum.
    f.post("curb", "travertine", 0, 0, 0, 1.69, 0.29, shape="nut")
    f.post("shade", "navy", 0, 0, 0.29, 1.1, 1.55)
    for k in range(8):
        bay = f.child("rib" + str(k), 0, 0, 0, 45 * k)
        bay.post("upright", "cream", 0, -1.29, 0.29, 0.119, 1.56)
        bay.box("cap", "brass", (0, -1.29, 1.77), (0.32, 0.32, 0.19))
        bay.beam("fold", "brass", (0, -1.91, 1.98), (0, 0, 4.95), 0.045)
    f.post("crown", "timber", 0, 0, 1.85, 1.96, 0.14)
    f.post("spire", "copper", 0, 0, 1.99, 1.92, 2.96, shape="spire")
    f.post("ball", "gold", 0, 0, 4.79, 0.25, 0.52, shape="fruit")
    f.post("pole", "brass", 0, 0, 5.15, 0.036, 1.5)
    f.prism("vane", "madder", [(0, 5.77), (1.55, 6.18), (0, 6.56)], 0.052)


def gateway(f):
    for i in (-1, 1):
        f.box("cheek" + str(i), "sienna", (i * 2.59, 5, 2.43), (0.82, 10, 4.86), True)
    for j, y in enumerate((0.2, 3.4, 6.6, 9.8)):
        bay = f.child("arc" + str(j), 0, y)
        arch(bay, 1.85, 2.56, 0.38, 0.33, fill=4.86)
        for i in (-1, 1):
            col = bay.child("pilaster" + str(i), 1.999 * i, 0)
            column(col, 0, 0, 2.56, 0.167)
            if j in (0, 3):
                lamp(
                    col.child("light", 0.59 * i, -0.55 if j == 0 else 0.55), 0, 0, 2.87
                )
    f.box("vault", "oak", (0, 5, 4.98), (6, 10, 0.24), True)
    f.box("tower", "rose", (0, 5, 7.1), (6, 10, 4), True)
    for side in (0, 180):
        face = f.child("front" + str(side), 0, 10 if side else 0, 0, side)
        face.box("sill", "sand", (0, -0.18, 5.1), (6, 0.42, 0.21))
        face.box("seat", "timber", (0, -0.11, 8.93), (6, 0.32, 0.23))
        for i in range(-1, 2):
            x = i * 1.64
            window(face.child("window" + str(i), x, 0, 5.68), 0.91, 1.83, "navy", False)
            hood = face.child("hood" + str(i), x, -0.17, 7.62)
            arch(hood, 0.47, 0, 0.17, 0.13, count=9)
            hood.box("eye", "navy", (0, 0, 0.18), (0.63, 0.08, 0.34))
        face.box("board", "navy", (0, -0.34, 4.81), (3.28, 0.1, 0.45))
        face.sign("S A F F R O N", (0, -0.404, 4.83), 0.205, "gold")
        balcony_case(face.child("loge", 0, 0))
    f.box("deck", "ashlar", (0, 5, 9.27), (6.24, 10.3, 0.34))
    for i in (-1, 1):
        f.box(f"coping{i}", "buff", (2.9 * i, 5, 9.78), (0.25, 10, 0.7))
        f.rail(f"edge{i}", (-2.8, 5 + i * 4.84, 9.44), (2.8, 5 + i * 4.84, 9.44))
    lantern(f.child("cupola", 0, 2.76, 9.44))
    for i in range(8):
        v = f.child("finish/flag" + str(i), 0, 1 + i * 1.12)
        for s in (-1, 1):
            v.box(str(s), "mosaic", (s * 1.46, 0, 0.008), (0.19, 1.04, 0.016))
            v.box(
                "knot" + str(s),
                "navy",
                (s * 1.46, 0.53, 0.012),
                (0.17, 0.17, 0.021),
                turn=45,
            )


def balcony_case(f):
    f.box("ledge", "sand", (0, -0.55, 5.4), (5.51, 1.05, 0.19))
    f.rail("balustrade", (-2.65, -1, 5.5), (2.65, -1, 5.5), spacing=0.19)
    for i in range(-2, 3):
        f.beam(str(i), "oak", (i * 1.23, 0, 5.03), (i * 1.23, -0.96, 5.35), 0.16)
    for i in (-1, 1):
        pot(f.child("herbs" + str(i), 0, 0), i * 2.18, -0.62, 5.5, 0.26)


def perfumer(f, depth, blank):
    # Street counter is closed. A second lease above it opens onto the lane.
    f.box("lower", "ochre", (0, depth / 2, 1.95), (6, depth, 3.9), True)
    f.box("floor", "oak", (0, depth / 2, 4.05), (6, depth, 0.3), True)
    # Cut the upper wall around the two real lights. A separate clear pane
    # can be replaced by a board without filling in the masonry.
    f.box("sill", "ivory", (0, 0.16, 4.7), (6, 0.32, 1), True)
    f.box("head", "ivory", (0, 0.16, 7.3), (6, 0.32, 1.2), True)
    f.box("middle", "ivory", (0, 0.16, 5.95), (1.8, 0.32, 1.5), True)
    for i in (-1, 1):
        x = i * 1.5
        f.box(f"outer{i}", "ivory", (2.55 * i, 0.16, 5.95), (0.9, 0.32, 1.5), True)
        f.box(f"reveal{i}", "oak", (x, 0.295, 5.95), (1.2, 0.08, 1.5), True)
        f.box(f"lining{i}", "glow", (x, 0.341, 5.95), (1.07, 0.02, 1.37))
        for k in range(3):
            f.box(
                f"reed{i}_{k}",
                "timber",
                (x + 0.26 * (k - 1), 0.36, 5.95),
                (0.048, 0.055, 1.44),
            )
        f.box(
            f"side{i}",
            "peach",
            (i * 2.86, (depth + 0.04) / 2, 6.05),
            (0.28, depth - 0.6, 3.7),
            True,
        )
        f.box(
            f"rear{i}", "ochre", (i * 1.98, depth - 0.14, 6.05), (2.04, 0.28, 3.7), True
        )
        if i == 1 and blank:
            f.box("blind", "pine", (x, -0.04, 5.95), (1.2, 0.08, 1.5))
        else:
            window(f.child("light" + str(i), x, 0, 5.2), 1.2, 1.5, "pine")
        window(
            f.child("rear_light" + str(i), x * 1.3, depth, 5.13, 180),
            0.94,
            1.53,
            "rust",
            False,
        )
        f.box(f"jamb{i}", "sand", (i * 1.05, depth, 5.47), (0.18, 0.47, 2.54))
        f.box(f"shutter{i}", "pine", (x, -0.09, 1.62), (2.06, 0.18, 2.68))
        for j in range(9):
            f.box(
                f"strip{i}_{j}",
                "sage",
                (x - 0.9 + 0.225 * j, -0.2, 1.64),
                (0.17, 0.07, 2.46),
            )
        f.box(
            f"case{i}", "oak", (i * 2.32, depth / 2, 4.68), (0.8, depth - 2, 0.96), True
        )
        for k in range(4):
            f.box(
                f"shelf{i}_{k}",
                "timber",
                (i * 2.4, depth / 2, 5.24 + 0.54 * k),
                (0.59, depth - 2, 0.083),
            )
        for j in range(13):
            rack = f.child(
                f"finish/spices{i}_{j}", i * 2.3, 1.48 + j * (depth - 3) / 12, 5.282
            )
            for k in range(4):
                v = (j * 11 + k * 13 + i * j * k) % 17
                if v == 5:
                    continue
                mat = ("copper", "clay", "pool", "saffron", "lime", "indigo")[v % 6]
                h = 0.18 + 0.051 * (v % 5)
                rack.post(
                    f"pot{k}",
                    mat,
                    0,
                    0,
                    k * 0.54,
                    0.103 + 0.019 * (v % 4),
                    h,
                    shape="fruit" if v % 3 else "round",
                )
                rack.post(f"seal{k}", "brass", 0, 0, k * 0.54 + h - 0.04, 0.071, 0.09)
                if v % 3 == 0:
                    rack.post(
                        f"label{k}", "canvas", 0, 0, k * 0.54 + 0.055, 0.111, h * 0.39
                    )
    f.box("lintel", "buff", (0, depth - 0.14, 7.32), (1.92, 0.28, 1.16), True)
    f.box("sign", "pine", (0, depth + 0.08, 7.15), (2.8, 0.16, 0.54))
    f.child("name", 0, depth + 0.17, 7.16, 180).sign("DISTILLERY", (0, 0, 0), 0.22)
    f.box("pelmet", "indigo", (0, -0.18, 3.54), (5.91, 0.44, 0.66))
    f.sign("A T T A R", (0, -0.43, 3.57), 0.32, "gold")
    f.box("ceiling", "oak", (0, depth / 2, 8), (6, depth, 0.2), True)
    for j in range(5):
        y = 1 + j * (depth - 2) / 4
        f.box(f"rib{j}", "timber", (0, y, 7.8), (5.48, 0.23, 0.22))
        if j % 2:
            lamp(f.child(f"lamp{j}", 0, y), 0, 0, 7.06, True)
    back = f.child("finish/counter", 0, 1, 4.2)
    back.box("top", "travertine", (0, 0, 0.88), (3, 0.79, 0.11))
    back.box("drum", "pine", (0, 0, 0.41), (2.72, 0.68, 0.82), True)
    for i in range(5):
        back.box(
            f"flute{i}", "brass", (i * 0.51 - 1.02, 0.35, 0.45), (0.025, 0.032, 0.63)
        )
    back.box("plaque", "navy", (0, -0.5, 1.91), (1.43, 0.14, 1.77))
    back.child("seal", 0, -0.4, 2.06, 180).sign("A T T A R", (0, 0, 0), 0.165, "gold")
    for i in (-1, 1):
        pot(back.child(f"mint{i}", 0, 0), 1.16 * i, 0.08, 0.945, 0.19)
    back.post("still", "copper", 0, 0, 0.94, 0.34, 0.59, shape="fruit")
    back.post("neck", "brass", 0, 0, 1.42, 0.096, 0.38)
    back.beam("spout", "brass", (0, 0, 1.78), (0.52, 0, 1.39), 0.067)
    back.post("flask", "pool", 0.52, 0, 0.94, 0.116, 0.32)
    east = f.child("eastern", 3, depth / 2, 0, 90)
    east.box("cornice", "sand", (0, 0, 4.12), (depth, 0.31, 0.34))
    for i in (-1, 0, 1):
        window(
            east.child("light" + str(i), i * depth * 0.315, 0, 5.03), 1.18, 1.69, "pine"
        )
        window(
            east.child("store" + str(i), i * depth * 0.315, 0, 1.34),
            0.91,
            1.28,
            "navy",
            False,
        )
    for j in range(2):
        f.box(
            f"inlay{j}",
            "mosaic",
            (-1.11 + 2.22 * j, depth / 2, 4.206),
            (0.11, depth - 0.4, 0.012),
        )
    roof(f, 6, depth, 8.1, 1.91, "tile")
    canopy(f.child("finish/awning", 0, -0.1), 5.65, 1.4, 2.47, "saffron")


def porch(f):
    # No ground-floor enclosure. A diagonal trading route passes below.
    f.box("porch", "travertine", (0, 1.8, -0.19), (7, 3.6, 0.38), True)
    for i in (-1, 1):
        x = i * 3.22
        f.rail(f"flank{i}", (x, 0.18, 0), (x, 3.42, 0))
        f.rail(f"short{i}", (i * 1.25, 0.12, 0), (x, 0.12, 0))
        for j, y in enumerate((0.26, 3.34)):
            g = f.child(f"pier{i}_{j}", x, y, -4.8)
            column(g, 0, 0, 4.42, 0.32)
            g.box("oak", "pine", (0, 0, 6.55), (0.24, 0.24, 3.5), True)
            g.beam("bracket", "timber", (0, 0, 7.16), (-i * 0.84, 0, 8.14), 0.17)
            lamp(g.child("lamp", -0.49 * i, -0.34), 0, 0, 7.32, True)
        f.box(f"bench{i}", "oak", (i * 2.46, 1.88, 0.29), (0.6, 2.1, 0.58), True)
        for j in range(4):
            f.box(
                f"cushion{i}_{j}",
                "madder",
                (i * 2.46, 1.15 + j * 0.51, 0.64),
                (0.62, 0.48, 0.12),
            )
        f.box(f"table{i}", "navy", (i * 1.72, 1.8, 0.8), (0.53, 1.06, 0.1))
        f.post(f"leg{i}", "oak", i * 1.72, 1.8, 0, 0.134, 0.75)
        for j in range(3):
            f.post(f"cup{i}_{j}", "ivory", i * 1.72, 1.5 + 0.3 * j, 0.85, 0.086, 0.14)
    f.rail("back", (-3.22, 3.42, 0), (3.22, 3.42, 0))
    f.box("ties", "pine", (0, 1.8, 3.49), (7.62, 4.22, 0.24))
    roof(f, 7.92, 3.6, 3.72, 1.71, "copper")
    for j in range(18):
        x = (j - 8.5) * 0.42
        for side in (-1, 1):
            f.beam(
                f"rib{j}_{side}",
                "brass",
                (x, 1.8, 5.52),
                (x, 1.8 + side * 2.1, 3.54),
                0.045,
            )
        f.box(f"fringe{j}", "indigo", (x, -0.22, 3.28), (0.14, 0.38, 0.17))
    f.box("board", "madder", (0, -0.28, 3.03), (2.84, 0.14, 0.58))
    f.sign("T E A", (0, -0.36, 3.04), 0.31, "cream")
    for i in range(7):
        for j in range(4):
            if (i + j) % 2:
                f.box(
                    f"tile{i}_{j}",
                    "mosaic",
                    (i - 3, 0.45 + 0.9 * j, 0.006),
                    (0.98, 0.88, 0.012),
                )


def crossing(f, run, rise):
    angle = atan2(rise, run)
    f.box(
        "deck",
        "timber",
        (0, run / 2 + 0.12 * sin(angle), rise / 2 - 0.12 * cos(angle)),
        (2.5, hypot(run, rise), 0.24),
        True,
        pitch=degrees(angle),
    )
    for side in (-1, 1):
        x = side * 1.2
        f.rail(f"rim{side}", (x, 0, 0), (x, run, rise))
        f.beam(
            f"string{side}", "navy", (x, 0, -0.23), (x, run, rise - 0.23), 0.18, 0.33
        )
        for i in range(5):
            s, t = i / 5, (i + 1) / 5
            for j in (-1, 1):
                f.beam(
                    f"lattice{side}_{i}_{j}",
                    "brass",
                    (x, run * s, s * rise + 0.59 + 0.32 * j),
                    (x, run * t, t * rise + 0.59 - 0.32 * j),
                    0.042,
                )
    for i in range(16):
        t = (i + 0.5) / 16
        f.box(
            f"seam{i}",
            "oak",
            (0, run * t, rise * t + 0.005),
            (2.44, 0.027, 0.01),
            pitch=degrees(angle),
        )


def gallery(f, p, params):
    # Origin is the rear west corner. A 2.5 m stair meets the west edge.
    left, right, north, _ = p["rim"]
    width, depth = (right - left) / 1000, (north - p["rear"]) / 1000
    start, stop = ((x - left) / 1000 for x in p["opening"])
    f.box(
        "floor", "travertine", (width / 2, depth / 2, -0.17), (width, depth, 0.34), True
    )
    for i, y in enumerate((0.22, 4.28)):
        column(f.child(f"pier{i}", 0.38, y, -4.2), 0, 0, 3.86, 0.26)
        f.beam(f"brace{i}", "oak", (0.38, y, -1.4), (1.62, y, -0.41), 0.18)
    f.box("right", "brick", (3.84, 2.25, -2.27), (0.32, 4.5, 3.86), True)
    for j in range(3):
        f.beam(
            f"knee{j}",
            "timber",
            (4, 0.36 + j * 1.9, -2.17),
            (5.8, 0.36 + j * 1.9, -0.38),
            0.23,
        )
    f.rail("street", (width, 0, 0), (width, depth, 0))
    for i, y in enumerate((0, 3.5)):
        f.rail(f"end{i}", (0, y, 0), (0, y + 1, 0))
    kind = params.get("coping", "rail")
    if kind not in ("rail", "bare", "wall", "nick"):
        raise ValueError("Choose a rail, wall, nick or bare gallery")
    if kind != "bare":
        end = start - (0.001 if kind == "nick" else 0)
        f.rail("west", (0, depth, 0), (end, depth, 0))
        if kind == "wall":
            centre = (width + stop) / 2
            f.box(
                "parapet",
                "brick",
                (centre, depth, 0.535),
                (width - stop, 0.24, 1.07),
                True,
            )
            f.box("cap", "sand", (centre, depth, 1.136), (width - stop, 0.32, 0.132))
        else:
            f.rail("east", (stop, depth, 0), (width, depth, 0))
    if params.get("queue_post"):
        f.post("bollard", "oak", 0.53, 3.02, 0, 0.145, 1.44, True)
    for j in range(5):
        f.box(f"joist{j}", "oak", (3, 0.31 + j * 0.965, -0.435), (6, 0.18, 0.19))
    if p["use"] == "drying":
        g = f.child("finish/yard", 3.42, 2.25, -4.2)
        for i in range(6):
            g.box(
                str(i),
                "saffron" if i % 2 else "rust",
                (0, 0.48 * i - 1.23, 2.29),
                (0.27, 0.36, 2.12),
            )


def district(scene, p, params):
    a, y = (v / 1000 for v in p["gate"])
    x, _ = (v / 1000 for v in p["shop"])
    back = p["rear"] / 1000
    gateway(scene.at(GATE, a, y, 2))
    perfumer(scene.at(SHOP, x, y, 2), back - y, p["light_use"] == "blank")
    # The street vendor owns a roof independently of the upper lease.
    booth = scene.at("resin", x + 1.5, y, 2)
    top = params.get("hood_mm", 4800) / 1000
    booth.box("roof", "copper", (0, -0.89, top - 0.19), (1.66, 1.44, 0.38))
    booth.box("lip", "brass", (0, -1.64, top - 0.066), (1.78, 0.09, 0.14))
    for sign in (-1, 1):
        booth.beam(
            str(sign),
            "iron",
            (0.66 * sign, -0.19, 3.29),
            (0.66 * sign, -1.45, top - 0.34),
            0.082,
        )
    sx, sy, sz = (v / 1000 for v in p["rise"][0])
    end = p["rise"][1]
    stair = scene.at("stair", sx, sy, sz, -90)
    stair.stairs(
        "flight", 0, 0, 0, 2.5, end[0] / 1000 - sx, end[2] / 1000 - sz, 23, flush=True
    )
    for i in (-1, 1):
        stair.box(
            f"plinth{i}", "ashlar", (i * 1.06, 3.72, 0.64), (0.28, 0.56, 1.28), True
        )
        stair.beam(
            f"arch{i}", "oak", (i * 1.06, 3.72, 0.53), (i * 1.06, 6.26, 2.38), 0.18
        )
    west, east, north, level = (v / 1000 for v in p["rim"])
    gallery(scene.at("attar", west, back, level), p, params)
    tx, ty, tz = (v / 1000 for v in p["tea"])
    porch(scene.at("tea", tx, ty, tz))
    start = params.get("bridge_from_mm", p["link"][0][1]) / 1000
    crossing(scene.at("crossing", tx, start, level), ty - start, tz - level)
