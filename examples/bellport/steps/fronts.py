"""Port frontages. One party wall at the start of each tenancy, one return at row end."""

from math import atan2, degrees, hypot

import workshops
from kit import canopy, column, crate, lamp, pot

WASH = ("lime", "peach", "ochre", "cream", "sienna", "ivory", "rose")
SHUTTERS = ("pine", "navy", "rust", "sage")
USES = ("BREAD", "LAMPS", "CLOTH", "CITRUS", "BOOKS", "POTS")


def window(f, w=1.04, h=1.54, paint="pine", open_leaf=True):
    # Splayed trim surrounds a dark inset. Recess depth is measured from the projecting casing.
    f.box("pane", "glass", (0, -0.023, h / 2), (w, 0.054, h))
    for i in (-1, 1):
        f.box(
            "jamb" + str(i),
            "sand",
            (i * (w + 0.105) / 2, -0.095, h / 2),
            (0.105, 0.22, h),
        )
        f.box(
            "light" + str(i),
            "timber",
            (0, -0.071, h * (0.5 + i * 0.2)),
            (w, 0.05, 0.047),
        )
        if open_leaf:
            x = i * (w * 0.72 + 0.13)
            f.box(
                "shutter" + str(i),
                paint,
                (x, -0.117, h / 2),
                (w * 0.41, 0.092, h - 0.035),
            )
            if f.name.startswith(workshops.CLOSE):
                workshops.blind(
                    f.child("finish/leaf" + str(i), 0, 0), x, w * 0.41, h, paint
                )
            for j in (0.1, 0.5, 0.9):
                f.box(
                    f"strap{i}_{j}", "oak", (x, -0.17, h * j), (w * 0.41, 0.04, 0.052)
                )
    f.box("mullion", "oak", (0, -0.067, h / 2), (0.054, 0.067, h))
    f.box("sill", "sand", (0, -0.13, -0.08), (w + 0.46, 0.37, 0.16))
    f.box("head", "travertine", (0, -0.09, h + 0.093), (w + 0.34, 0.25, 0.18))


def balcony(f, w, paint="pine"):
    f.box("slab", "travertine", (0, -0.61, 0), (w, 1.33, 0.18), True)
    for i in (-1, 1):
        x = i * (w / 2 - 0.09)
        f.beam(f"knee{i}", "oak", (x, 0, -0.86), (x, -1, -0.08), 0.136)
        f.rail(f"end{i}", (x, -1.2, 0.1), (x, -0.18, 0.1), spacing=0.2, posts=False)
    f.rail("face", (-w / 2 + 0.09, -1.2, 0.1), (w / 2 - 0.09, -1.2, 0.1), spacing=0.21)
    f.box("towel", paint, (0.35, -1.27, 0.52), (0.77, 0.04, 1.24))
    f.box("selvedge", "sand", (0.35, -1.293, 0.1), (0.77, 0.014, 0.05))
    pot(f.child("herbs", 0, 0), -0.65, -0.66, 0.1, 0.23)


def roof(f, w, d, z, pitch, mat="tile", *, front_gable=True):
    # Two independent planes and matching gable ends. Ridge runs along the frontage.
    for side in (1, -1):
        y = d / 2 + side * (d / 4 + 0.14)
        f.box(
            f"roof{side}",
            mat,
            (0, y, z + pitch * (0.5 - 0.28 / d)),
            (w, hypot(d / 2 + 0.28, pitch * (1 + 0.56 / d)), 0.17),
            pitch=-side * degrees(atan2(pitch, d / 2)),
        )
        f.box(
            f"eave{side}",
            "oak",
            (0, d / 2 + side * (d / 2 + 0.25), z - 0.18),
            (w, 0.24, 0.25),
        )
        if side < 0 and not front_gable:
            continue
        f.box(
            f"gable{side}",
            "ochre",
            (side * (w / 2 - 0.125), d / 2, z + pitch / 2),
            (d, 0.24, pitch),
            turn=90,
            shape="gable",
        )
    if f.name.startswith(workshops.CLOSE):
        workshops.roof_tiles(f.child("finish", 0, 0), w, d, z, pitch, mat)
    else:
        f.box("ridge", "clay", (0, d / 2, z + pitch + 0.1), (w, 0.28, 0.21))
    f.box("gutter", "iron", (0, -0.4, z - 0.22), (w, 0.104, 0.115))
    for j in range(round(w / 0.58)):
        f.box(
            f"tail{j}",
            "timber",
            ((j + 0.5) * w / round(w / 0.58) - w / 2, -0.17, z - 0.31),
            (0.095, 0.46, 0.16),
        )


def shop(f, w, i, opened):
    workshops.arcade(f.child("finish", 0, 0), w, i)
    label = USES[i]
    clear = w - (0.48 if i == 5 else 0.24)
    centre = 0 if i == 5 else 0.12
    f.box("ceiling", "timber", (centre, 4.1125, 3.93), (clear, 7.775, 0.14), True)
    for j in range(4):
        f.box(f"joist{j}", "oak", (centre, 1.24 + 1.85 * j, 3.75), (clear, 0.22, 0.22))
    f.box("roller", "oak", (0, 0.49, 3.46), (w - 0.47, 0.13, 0.16))
    f.box("threshold", "sand", (0, 0, 0.04), (w - 0.3, 0.6, 0.08), True)
    if not opened:
        f.box("counter", "oak", (0, -0.18, 0.50), (w - 0.97, 1, 1), True)
        f.box("edge", "timber", (0, -0.18, 1.03), (w - 0.84, 1.13, 0.1))
        f.box("rear", "brick", (centre, 7.87, 1.93), (clear, 0.26, 3.86), True)
    else:
        f.box("wayboard", "navy", (0, -0.11, 2.906), (2.54, 0.14, 0.42))
        f.sign("DYE LANE   ↑", (0, -0.192, 2.906), 0.22)
        for side in (-1, 1):
            f.post(f"pin{side}", "iron", 1.09 * side, -0.089, 3.116, 0.029, 0.161)
    f.box("header", "oak", (0, 0.04, 3.55), (w - 0.24, 0.26, 0.65))
    f.box("plaque", "navy", (0, -0.123, 3.58), (w - 0.7, 0.094, 0.52))
    f.sign(label, (0, -0.175, 3.58), 0.255)
    for side in (-1, 1):
        f.box(
            str(side),
            "oak",
            (side * (w / 2 - 0.31), 0.04, 1.61),
            (0.35, 0.4, 3.22),
            True,
        )
        for z in (1.1, 1.8, 2.5):
            f.box(
                f"shelf{side}{z}",
                "oak",
                (side * (w / 2 - 0.46), 2.2, z),
                (0.53, 3.6, 0.093),
            )
    for j in range(5):
        x = (j - 2) * 0.62
        item = f.child(f"wares{j}", x, -0.31, 1.09)
        if i == 0:
            item.box("loaf", "gold", (0, 0, 0.16), (0.5, 0.28, 0.28), shape="fruit")
        elif i == 1:
            lamp(item, 0, 0, 0.38)
        elif i == 2:
            item.box(
                "silk",
                ("red", "gold", "rose", "madder", "navy")[j],
                (0, 0.8, 1.848 if opened else 1.2),
                (0.57, 0.1, 1.086 if opened else 2.26),
            )
        elif i == 3:
            crate(item, 0, 0, 0, 0.58, 0.19, "orange")
        elif i == 4:
            for k in range(4):
                item.box(
                    str(k),
                    ("rust", "sand", "pine", "red")[k],
                    (0, 0, k * 0.09),
                    (0.5, 0.45, 0.08),
                    turn=k * 7,
                )
        else:
            pot(item, 0, 0, 0, 0.26, j == 1)
    # Covered walkway, borne by a shared pier at each party boundary.
    column(f.child("pillar", 0, 0), -w / 2, -2.96, 3.45, 0.23)
    if i == 5:
        column(f.child("end", 0, 0), w / 2, -2.96, 3.45, 0.23)
    f.box("architrave", "sand", (0, -2.96, 3.68), (w, 0.82, 0.46))
    f.box("soffit", "timber", (0, -1.49, 3.89), (w, 3.43, 0.14))
    canopy(
        f.child("shade", 0, -3.19), w - 0.16, 1.1, 2.97, "red" if i != 4 else "cream"
    )
    lamp(f.child("lantern", 0, 0), -1.82, -0.52, 2.66, True)


def house(f, w, d, use, left, right, variant, params):
    i = variant
    finish = (
        "brick"
        if use == "brick"
        else ("ashlar" if use == "abbey" else WASH[i % len(WASH)])
    )
    paint = SHUTTERS[i % 4]
    timber = use == "timber"
    base = 4 if use == "shop" else 3.6
    floors = 1 + (i % 3 == 1) + (i % 7 == 4 and use != "shop")
    if use in ("brick", "abbey"):
        floors = 1
    h = base + 3.1 * floors
    foot = 1.45 if use == "hill" else 0.65
    f.box("footing", "ashlar", (0, d * 0.5, -foot / 2), (w, d, foot), True)
    # Each alley wall is made in storey-height lifts. An occupied neighbour shares the left wall.
    for side in (-1, 1):
        if side > 0 and not right:
            continue
        x = side * (w / 2 - 0.12)
        f.box(f"side{side}", "travertine", (x, d / 2, h / 2), (0.24, d, h), True)
        if (side < 0 and left) or side > 0:
            for j in range(2):
                window(
                    f.child(
                        f"side_light{side}_{j}",
                        side * w / 2,
                        d * (0.3 + 0.4 * j),
                        base + 0.66,
                        side * 90,
                    ),
                    0.92,
                    1.41,
                    paint,
                )
    inner = w - (0.48 if right else 0.24)
    centre = 0 if right else 0.12
    if use == "shop":
        shop(
            f.child("shop", 0, 0),
            w,
            int(f.name.split("_")[-1]),
            params["open_shop"] and f.name.endswith("_2"),
        )
    elif f.name in ("plots#spice_0", "plots#spice_1", "plots#spice_2"):
        from architecture import shop_floor
        shop_floor(f, w, d, finish, params["split_lease"])
    else:
        # Full-depth jambs form a recess. The door leaf closes the unmodelled interior.
        dw = 2.72 if use == "brick" else 1.42
        dx = -0.16 * w if i % 2 else 0.16 * w
        for j, (a, b) in enumerate(
            [
                (-w / 2 + 0.24, dx - dw / 2),
                (dx + dw / 2, w / 2 - (0.24 if right else 0)),
            ]
        ):
            f.box(
                f"return{j}",
                finish,
                ((a + b) / 2, 0.17, base / 2),
                (b - a, 0.34, base),
                True,
            )
        f.box(
            "lintel",
            finish,
            (dx, 0.17, (2.73 + base) / 2),
            (dw, 0.34, base - 2.73),
            True,
        )
        f.box("leaf", paint, (dx, 0.16, 1.36), (dw, 0.09, 2.72), True)
        f.box("step", "travertine", (dx, -0.15, 0.08), (dw + 0.3, 0.58, 0.16), True)
        for j in range(3):
            f.box(f"brace{j}", "oak", (dx, 0.08, 0.31 + j * 0.96), (dw, 0.05, 0.103))
        f.post("handle", "gold", dx + 0.42, 0.04, 1.08, 0.056, 0.15, shape="fruit")
        lightx = -dx * 1.48
        window(
            f.child("store", lightx, 0, 0.76), min(1.72, w * 0.26), 1.68, paint, False
        )
        f.box("back", finish, (centre, d - 0.15, base / 2), (inner, 0.3, base), True)
        if use in ("counting", "shopfront") or i % 4 == 0:
            canopy(
                f.child("awning", lightx, 0),
                min(w * 0.45, 3.4),
                1.42,
                2.59,
                "red" if i % 2 else "cream",
            )
        if i % 3 == 0:
            lamp(f.child("lantern", 0, 0), w / 2 - 0.54, -0.56, 2.44)
        if i % 2:
            pot(f.child("herbs", 0, 0), dx + 1.1, -0.42, 0.04)
    overhang = 1.15 if timber else (2.92 if use == "shop" else 0)
    for k in range(floors):
        z = base + 3.1 * k
        storey = f.child(f"upper{k}", 0, -overhang, z)
        storey.box(
            "wall",
            finish,
            (0 if overhang else centre, 0.17, 1.55),
            (w if overhang else inner, 0.34, 3.1),
            True,
        )
        storey.box(
            "back", finish, (centre, d + overhang - 0.16, 1.55), (inner, 0.32, 3.1)
        )
        if k == 0:
            rear = f.child("yard", 0, d, z, 180)
            window(rear.child("shutters", 0, 0, 0.91), min(w * 0.34, 1.32), 1.22, paint)
            rear.box(
                "lintel", "oak", (0, -0.13, 2.47), (min(w * 0.61, 2.55), 0.43, 0.21)
            )
            if i % 2:
                rear.rail(
                    "guard",
                    (-0.87, -0.43, 0.64),
                    (0.87, -0.43, 0.64),
                    spacing=0.23,
                    h=0.81,
                )
                rear.box("ledge", "travertine", (0, -0.23, 0.64), (2.08, 0.56, 0.18))
                pot(rear.child("mint", 0, 0), 0.34, -0.24, 0.73, 0.145)
        storey.box(
            "plate", "oak" if timber else "sand", (0, -0.05, 0.13), (w, 0.4, 0.26)
        )
        if overhang:
            storey.box("deck", "oak", (0, overhang / 2, 0.03), (w, overhang, 0.17))
            for side in (-1, 1):
                storey.box(
                    str(side),
                    finish,
                    (side * (w / 2 - 0.1), overhang / 2 + 0.17, 1.58),
                    (0.2, overhang - 0.34, 2.94),
                )
        n = max(2, round(w / 2.38))
        for j in range(n):
            x = (j + 0.5) * w / n - w / 2
            window(
                storey.child(str(j) + "_w", x, 0, 0.84), 0.91, 1.48, paint, w / n > 2.23
            )
            if timber:
                storey.box(
                    f"stud{j}",
                    "oak",
                    (x - w / n / 2 + 0.11, -0.087, 1.55),
                    (0.15, 0.18, 3.1),
                )
                storey.beam(
                    f"angle{j}",
                    "oak",
                    (x - w / n / 2, -0.1, 0.22),
                    (x + w / n / 2, -0.1, 0.78),
                    0.12,
                )
                if k == 0:
                    storey.beam(
                        f"corbel{j}", "timber", (x, 1.18, -1.12), (x, 0, -0.1), 0.19
                    )
        if k == 0 and (
            (use == "shop" and params["balcony"] and f.name.endswith("_3"))
            or (use != "shop" and i % 4 == 2)
        ):
            balcony(
                storey.child("balcony", 0, 0),
                min(3.9, w - 0.7),
                "red" if i % 2 else paint,
            )
    top = f.child("top", 0, -overhang, h)
    roof(
        top,
        w,
        d + overhang,
        0,
        1.6 + 0.38 * (i % 3),
        "slate" if use == "brick" else "tile",
    )
    f.post("drain", "iron", -w / 2 + 0.18, -overhang - 0.26, 0.12, 0.07, h - 0.35)
    if f.name.startswith(workshops.CLOSE):
        drain = f.child("finish/pipe", -w / 2 + 0.18, -overhang - 0.26)
        for j in range(round(h / 1.92)):
            drain.post(
                "ferrule" + str(j), "gunmetal", 0, 0, 0.39 + 1.92 * j, 0.094, 0.103
            )
            drain.box("fix" + str(j), "iron", (0, 0.155, 0.447), (0.109, 0.288, 0.072))
        drain.beam("shoe", "gunmetal", (0, 0, 0.228), (0, -0.238, 0.091), 0.161)
        drain.post("hopper", "gunmetal", 0, 0, h - 0.395, 0.155, 0.204)
    if i % 3 != 2:
        workshops.pots(top.child("finish/pots", w * 0.25, d * 0.44, 3.24))
        top.box("flue", "brick", (w * 0.25, d * 0.44, 1.45), (0.66, 0.69, 3.4))
        top.box("cap", "sand", (w * 0.25, d * 0.44, 3.24), (0.88, 0.9, 0.22))
