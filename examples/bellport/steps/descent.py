"""Clock Market. Design in world ENU mm. Frame construction below uses metres."""

PUBLIC = 1600
PORTER = 1000
HEAD = 2100
STREET = 2000
STOOP = 6200
RISE = 4200
MID = STOOP + RISE
HIGH = MID + RISE
TOP = HIGH + RISE
WEST, EAST = 7500, 10500
SOUTH, NORTH = 37000, 45000
GAP = 50  # projected stone nose beyond the first riser


def blueprint(p):
    depth = p.get("turn_mm", 2200)
    # Both the head wall and these two flight axes are firm.
    if depth < 2000 or depth > 2750 or depth % 2:
        raise ValueError(
            f"court/mid turn_mm={depth} needs 2000..2750 even mm between "
            "the flight noses and court/endwall. Refit the wall or revise turn_mm."
        )
    uses = {}
    ends = {"arch": "Fallen north garden arch. Stop at rubble. Retain bypass."}

    def band(key, floor, a, b, width=PUBLIC, profile="public", entry=None, leave=None):
        direction = [b[i] - a[i] for i in (0, 1)]
        uses[key] = dict(
            floor=floor,
            a=a,
            b=b,
            width=width,
            height=HEAD,
            profile=profile,
            entry=entry or direction,
            leave=leave or direction,
        )

    # The two long edges are gates. The circulation line turns across this floor.
    y = NORTH + GAP + depth // 2
    band(
        "turn",
        "court/mid",
        [EAST + 900, y, MID],
        [WEST - 900, y, MID],
        depth,
        "public turn",
        [0, 1],
        [0, -1],
    )
    band(
        "upper",
        "court/turn_high",
        [WEST - 800, 35000, HIGH],
        [EAST + 800, 35000, HIGH],
        2400,
        "public turn",
        [0, -1],
        [0, 1],
    )
    band("gallery", "court/link", [12000, 35420, STOOP], [19000, 35420, STOOP])
    band("porch", "court/gallery", [19200, 38960, STOOP], [27190, 38960, STOOP])
    band("stoop", "court/stoop", [7500, 35420, STOOP], [12000, 35420, STOOP])
    band("foot", "court/stoop", [8700, 35420, STOOP], [8700, 33000, STOOP])
    band("west", "court/up", [WEST, NORTH, MID], [WEST, SOUTH, STOOP])
    band("east", "court/second/up", [EAST, SOUTH, HIGH], [EAST, NORTH, MID])
    band("last", "court/last", [WEST, NORTH, TOP], [WEST, SOUTH, HIGH])
    band(
        "return",
        "court/exit/return",
        [8700, 33000, STOOP],
        [8700, 26000, STREET],
        PORTER,
        "porter",
    )
    band(
        "stalls",
        "terrain",
        [8700, 25100, STREET],
        [2200, 25100, STREET],
        PORTER,
        "porter",
    )
    band("east_entry", "terrain", [2200, 25100, STREET], [0, 25100, STREET])
    band("south_entry", "terrain", [0, 18000, STREET], [0, 25100, STREET])
    band("north_entry", "terrain", [0, 31000, STREET], [0, 25100, STREET])
    band("street", "terrain", [36500, 13650, STREET], [42000, 13650, STREET])
    if p.get("boarded"):
        ends["ribbons"] = "Boards on Ribbons during refit. No apron. Keep street."
    else:
        band(
            "ribbons",
            "terrain",
            [38059, 13650, STREET],
            [38059, 15718, STREET],
            1080,
            "exterior only",
        )
    band("bypass", "terrain", [14000, 41000, STREET], [14000, 47000, STREET])
    band(
        "linen",
        "terrain",
        [51000, 29000, STREET],
        [51000, 38000, STREET],
        2460,
        "public exchange",
    )
    if p.get("reopen"):
        del ends["arch"]
        band(
            "arch",
            "terrain",
            [16400, 41000, STREET],
            [16400, 47000, STREET],
            PORTER,
            "porter",
        )
    # Lane centres come from the same flights that place the kit.
    for key, first, last in (("turn", "east", "west"), ("upper", "last", "east")):
        uses[key]["axes"] = [uses[first]["b"][0], uses[last]["a"][0]]
        uses[key]["run_width"] = PUBLIC
    walk = [
        [0, 25100, STREET],
        [2200, 25100, STREET],
        [8700, 25100, STREET],
        [8700, 33000, STOOP],
        [8700, 35420, STOOP],
        [WEST, 35420, STOOP],
        [WEST, y, MID],
        [EAST, y, MID],
        [EAST, 35000, HIGH],
        [WEST, 35000, HIGH],
        [WEST, 46500, TOP],
        [EAST, 46500, TOP],
        [EAST, 35000, TOP],
    ]
    return dict(
        uses=uses,
        ends=ends,
        walks={
            "ascent": walk,
            "descent": walk[::-1],
            "link": [
                [29000, 29000, 2070],
                [29000, 38960, STOOP],
                [20300, 38960, STOOP],
                [20300, 35420, STOOP],
                [8700, 35420, STOOP],
                *walk[2::-1],
            ],
            "garden": [uses["bypass"]["a"], uses["bypass"]["b"]],
            "other": [
                [14000, 41000, STREET],
                [12800, 41000, STREET],
                [12800, 47000, STREET],
                [14000, 47000, STREET],
            ],
            **{
                k: [uses[k]["a"], uses[k]["b"]]
                for k in (
                    "south_entry",
                    "north_entry",
                    "street",
                    "linen",
                    "ribbons",
                    "arch",
                )
                if k in uses
            },
        },
    )


def landing(f, plan, p):
    band = plan["uses"]["turn"]
    end = NORTH + GAP + band["width"]
    z = MID - STREET + p.get("lift_mm", 0)

    def slab(key, left, bottom, right, top):
        f.box(
            key,
            "mosaic",
            ((left + right) / 2000, (bottom + top) / 2000, (z - 180) / 1000),
            ((right - left) / 1000, (top - bottom) / 1000, 0.36),
            True,
        )

    cut = end - 600
    slab("mid", 6000, NORTH, 12000, cut)
    slab("mid_east", 7200, cut, 12000, end)
    slab("mid_west", 6000, cut, 6600, end)
    if not p.get("missing"):
        slab("mid_corner", 6600, cut, 7200, end)
    # Fill to the wall without claiming this margin for circulation.
    slab("mid_back", 6000, end, 12000, 47840)


def flights(f, plan, p):
    landing(f, plan, p)
    seats = {}
    for name, key, count, width in (
        ("west", "up", 24, 2.75),
        ("east", "up", 24, 2.75),
        ("last", "last", 24, 2.75),
        ("return", "return", 24, 2.0),
    ):
        band = plan["uses"][name]
        x, y, z = [v / 1000 for v in band["b"]]
        _, north, top = [v / 1000 for v in band["a"]]
        frame = f
        if name in ("east", "return"):
            frame = f.child(
                "second" if name == "east" else "exit",
                x,
                y,
                z - 2,
                180 if north < y else 0,
            )
            x, y, z0 = 0, 0, 0
        else:
            z0 = z - 2
        seats[name] = frame.stairs(
            key,
            x,
            y,
            z0,
            width,
            abs(north - band["b"][1] / 1000),
            top - z,
            count,
            flush=True,
        )
    # Both inner seats are on local +x because the second frame turns 180°.
    # Keep the stop proxies inset. The return is finish only.
    detail = p.get("inner", "separate")
    if detail == "separate":
        return
    if detail not in ("sweep", "newel"):
        raise ValueError("Choose separate, sweep or newel for court inner rails.")
    west = seats["west"][1][1]
    east = seats["east"][1][0]
    # Seats are already transformed. Place these parts in a world-aligned frame.
    world = f.s.at(f.name, 0, 0, 0)
    if detail == "sweep":
        world.beam("sweep", "iron", west, east, 0.08)
    else:
        x = (west[0] + east[0]) / 2
        y = west[1]
        z = MID / 1000
        world.box("newel", "oak", (x, y, z + 0.62), (0.12, 0.12, 1.24))
        world.beam("west_arm", "iron", west, (x - 0.06, y, west[2]), 0.08)
        world.beam("east_arm", "iron", (x + 0.06, y, east[2]), east, 0.08)


def fixtures(s, plan, p):
    # Independent vendor, no collider. A long hanger trades clearance for visibility.
    if not p.get("remove_sign"):
        f = s.at("dyer", 0, 0, 0)
        base = (MID + p.get("sign_mm", 2350)) / 1000
        for i, x in enumerate((6.84, 7.1)):
            f.box(f"arm{i}", "iron", (x, 47.19, base + 0.67), (0.05, 1.45, 0.06))
            f.box(f"tie{i}", "brass", (x, 46.93, base + 0.55), (0.025, 0.035, 0.22))
        f.box("plaque", "indigo", (6.97, 46.93, base + 0.24), (0.54, 0.095, 0.48))
        f.box(
            "diamond", "gold", (6.97, 46.87, base + 0.24), (0.22, 0.04, 0.22), roll=45
        )
    arm = p.get("arm_mm", 2340) / 1000
    f = s.at("lamplighter", 15.55, 34.3, STOOP / 1000)
    f.box("standard", "iron", (0, 0, 1.38), (0.085, 0.085, 2.76), True)
    f.box("boom", "iron", (0, 0.63, arm + 0.28), (0.09, 1.34, 0.09))
    f.box("light", "glow", (0, 1.19, arm + 0.12), (0.22, 0.22, 0.24))
    f.box(
        "hood", "copper", (0, 1.19, arm + 0.245), (0.335, 0.335, 0.11), shape="pyramid"
    )
    if p.get("post") or p.get("boarded"):
        f = s.at("streetworks", 38.059, 15, 2)
        f.box("post", "oak", (0, 0, 1.16), (0.25, 0.25, 2.32), True)
        if p.get("boarded"):
            for i in range(5):
                f.box(
                    f"board{i}",
                    "timber",
                    (0, 0.98, 0.49 + i * 0.435),
                    (1.41, 0.065, 0.33),
                    roll=4 * (-1) ** i,
                )
    f = s.at("garden/ruin", 16.4, 44, 2)
    for side in (-1, 1):
        for i in range(4 + side):
            f.box(
                f"jamb{side}_{i}",
                "ashlar",
                (side * 0.96, 0, 0.215 + 0.43 * i),
                (0.48, 0.75, 0.42),
                True,
            )
    for i in range(4):
        f.box(
            f"fall{i}",
            "buff",
            ((i - 1.5) * 0.42, 0, 0.3),
            (0.46, 0.72, 0.62),
            True,
            roll=8 * (-1) ** i,
        )
    if p.get("rubble"):
        f.box("spill", "ashlar", (-2.4, 0, 0.47), (1.1, 0.86, 0.94), True, turn=12)
