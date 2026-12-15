"""The exchange's square-cut kit. All coordinates in world ENU mm."""

import json
from pathlib import Path


def assemble(p, eaves, vendor, quay):
    stock = {}

    def box(key, x, y, z, r, t, u, *, mesh=True, body=True, grip=False):
        if key in stock or x >= r or y >= t or z >= u:
            raise ValueError(f"Check the cut and dimensions of {key}")
        stock[key] = {"bounds": [x, y, z, r, t, u], "mesh": mesh, "body": body, "grip": grip}

    h, door, x, g = (p[k] for k in ("level", "door", "stair", "mouth"))
    if not (0 <= x <= 5000 and 0 <= g <= 5000 and h > 2400):
        raise ValueError("Keep the 1 m stair and mouth inside the gallery and allow headroom")
    box("street", -2000, -6500, -200, 10000, 2400, 0)
    box("gallery", 0, 0, h - 200, 6000, 2400, h)
    for i, a in enumerate((100, 5650)):
        box(f"pier/{i}", a, 450, 0, a + 250, 700, h - 200)
    for i in range(16):
        y = -4800 + 300 * i
        box(f"stair/{i}", x, y, 0, x + 1000, y + 300, h * (i + 1) // 16)

    # The direct facade needs no list of future rooms.
    def front(name, z, top, opened=False):
        a, b = door - 600, door + 600
        box(name + "/left", 0, 2400, z, a, 2600, top)
        box(name + "/right", b, 2400, z, 6000, 2600, top)
        box(name + "/head", a, 2400, z + 2200, b, 2600, top)
        if not opened:
            box(name + "/shutter", a, 2440, z, b, 2520, z + 2200)

    scope = p["scope"]
    if scope == "direct":
        front("lower", 0, h)
        front("upper", h, 2 * h)
    else:
        if scope not in ("shell", "shop", "upper"):
            raise ValueError("Choose direct, shell, shop or upper for scope")
        for name, z, choice in (("lower", 0, "shop"), ("upper", h, "upper")):
            opened = scope == choice
            front(name, z, z + h, opened)
            if opened and not p["omit"]:
                box("shop/floor", 0, 2400, z - 200, 6000, 5500, z)
    box("loft", 0, 2400, 2 * h, 6000, 2600, 3 * h)
    box("back", 0, 5500, 0, 6000, 5700, 3 * h)
    box("west/end", -200, 2400, 0, 0, 5700, 3 * h)
    box("tower", 6000, 2400, 0, 8000, 5500, 9300)
    box("tower/pane", 6500, 2360, 4000, 7500, 2400, 5200, body=False)
    for i in range(1, 4):
        top = i * h
        box(f"cornice/{i}", -240, 2260, top - 140, 6000, 2400, top, body=False)
    for i in range(3):
        for j in range(3):
            left = 300 + 880 * j
            bottom = h * i + 820
            box(f"blind/{i}/{j}", left, 2350, bottom, left + 510, 2400, bottom + 1160, body=False)
    box("tower/cap", 5900, 2220, 9300, 8100, 5660, 9580, body=False)
    a, b = eaves
    # Four independent stepped courses. A cut removes only the middle two.
    for i in range(4):
        if p["pane"] == "cut" and i in (1, 2):
            continue
        left = a + 500 * i
        box(
            f"cooper/{i}",
            left,
            b,
            3300,
            left + 500,
            b + 1100,
            p["roof"] + p["pitch"] * i,
            body=False,
        )
    a, b = vendor
    box("vendor/sign", a - 180, b - 50, 1500, a + 180, b + 50, 1900, body=False)
    if p["adjacent"] >= 0:
        z = p["adjacent"]
        box("quay", *quay[0], z - 200, *quay[1], z)

    mode = p["edge"]
    if mode not in ("none", "west", "rail", "wall", "body", "mesh"):
        raise ValueError("Choose none, west, rail, wall, body or mesh for edge")
    for key, a, b in (("west", 0, g), ("east", g + 1000, 6000)):
        if a == b or mode == "none" or (mode == "west" and key == "east"):
            continue
        if mode == "wall" and key == "east":
            box("wall", a, -60, h, b, 60, h + 1100)
            continue
        if mode != "body":
            box(key + "/top", a, -40, h + 920, b, 40, h + 1000, body=False, grip=True)
            for i, j in enumerate(range(a, b, 400)):
                box(f"{key}/post{i}", j, -30, h, min(b, j + 60), 30, h + 920, body=False)
        if mode != "mesh":
            box(key + "/stop", a, -40, h, b, 40, h + 1000, mesh=False)
    return stock


def export(step):
    features = step.features("*")

    def point(key):
        return features.points(features.names.index(key))[0][:2].tolist()

    try:
        stock = assemble(
            step.params,
            point("cooper.eaves"),
            point("vendor"),
            (point("quay.southwest"), point("quay.northeast")),
        )
    except ValueError as error:
        step.error(
            "kit",
            "step.market",
            str(error),
            "Recheck the shop or import in world.toml.",
            explain="Each market part must have positive volume and a name.",
        )
        return
    Path(step.out.folder, "kit.json").write_text(
        json.dumps({"brief": step.params, "stock": stock}, sort_keys=True, allow_nan=False),
        encoding="utf-8",
    )
