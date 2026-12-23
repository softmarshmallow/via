"""Cinder 4. Draw the cabinet from the front and turn the hopper from its lip down."""

from dataclasses import dataclass
from math import cos, radians, sin

from shapes import disk, pipe, plate, rect, roundpath, turn


@dataclass(frozen=True)
class Detail:
    name: str
    large: int
    small: int
    roll: int


# Artist choices for 620, 180 and 54 pixels per 260 mm of reference length.
LEVELS = (Detail("close", 72, 36, 3), Detail("play", 40, 20, 1), Detail("far", 24, 12, 1))
LIP = 200
BRIDGE = LIP + 11
PIVOT = (0, 197, 0)


def mill(level, reach=110, grip="pear"):
    if not 103 <= reach <= 150:
        raise ValueError("Crank reach must be 103 to 150 mm for this return and grip")
    if grip not in ("pear", "barrel"):
        raise ValueError(f"Unknown grip {grip}. Choose pear or barrel.")
    socket = (reach, PIVOT[1] + 4, 0)
    mounts = {
        "foot": (0, 0, 0),
        "pivot": PIVOT,
        "mouth": (0, LIP, 0),
        "socket": socket,
        "hand": (reach, socket[1] + 23, 0),
    }
    parts = [*cabinet(level), *drawer(level), *grilles(level), *hopper(level), *crank(level, socket)]
    for piece in fitting(level, grip):
        piece.at = tuple(a + b for a, b in zip(piece.at, socket))
        parts.append(piece)
    return parts, mounts


def cabinet(level):
    near = level.name != "far"
    small, roll = level.small, level.roll
    # First shape. Raised chest with the drawer seam left dark.
    yield plate("case", "wood", rect(0, 59, 129, 94, 5), -63, 63, 2, steps=roll)
    for name, y, w, h, mat in [
        ("sole", 11, 146, 8, "wood"),
        ("hem", 16, 140, 2, "brass"),
        ("step", 19, 135, 5, "wood"),
        ("cornice", 104, 136, 6, "wood"),
        ("fillet", 108, 142, 2, "brass"),
        ("top", 112, 146, 7, "wood"),
    ]:
        yield plate(name, mat, rect(0, y, w, h, h * 0.33), -w / 2, w / 2, h * 0.24, steps=roll)
    for x in [-55, 55]:
        for z in [-55, 55]:
            yield disk(f"foot{x}.{z}", "bronze", (x, 0, z), -8, 0, 10, 1, "down", small)
    yield plate("back", "blue", rect(0, 61, 98, 65, 6), -66, -62, 1, steps=roll)
    if near:
        yield plate(
            "rim", "brass", rect(0, 61, 92, 59, 5), -66.8, -65, 0.37, [rect(0, 61, 89, 56, 4)], steps=roll
        )
        for x in [-38, 38]:
            for y in [40, 82]:
                yield disk(f"hatch{x}.{y}", "brass", (x, y, -66), -1.5, 0.5, 3, steps=small)
        for y in range(42, 84, 7):
            yield plate(f"vent{y}", "bronze", rect(0, y, 55, 4, 1.8), -69, -65, 0.85, steps=roll)
    # Four rolled brass corner guards wrap the chest.
    for x in [-61, 61]:
        for z in [-61, 61]:
            name = f"post{x}.{z}"
            yield disk(name, "brass", (x, 0, z), -102, -21, 4.6, 0.55, "down", small)
            if near:
                for y in (24, 98):
                    yield disk(f"{name}.{y}", "honey", (x, y, z), -3, 3, 6, 0.6, "down", small)


def drawer(level):
    near = level.name != "far"
    close = level.name == "close"
    large, small, roll = level.large, level.small, level.roll
    yield plate("shadow", "ink", rect(0, 47, 111, 46, 4), 62, 64, steps=roll)
    yield plate("drawer", "wood", rect(0, 47, 108, 43, 4), 63, 69, 1.65, steps=roll)
    yield plate("field", "blue", rect(0, 47, 98, 32, 5), 68, 70, 0.65, steps=roll)
    if near:
        yield plate(
            "string", "brass", rect(0, 47, 96, 30, 4), 69.9, 70.6, 0.17, [rect(0, 47, 93, 27, 3)], steps=roll
        )
    for x in [-39, 39]:
        yield disk(f"boss{x}", "honey", (x, 47, 70), 0, 2, 4, 0.54, steps=small)
        if close:
            yield plate(f"slot{x}", "ink", rect(0, 0, 4, 0.68), 1.97, 2.14, 0.055, pos=(x, 47, 70), yaw=x)
    yield disk("medallion", "brass", (0, 47, 70), 0, 2.5, 12, 0.7, steps=small)
    pull = [(0, 0), (0, 8), (2, 9), (4, 6), (9, 4), (12, 6), (14, 10), (17, 11), (19, 10), (20, 7), (20, 0)]
    yield turn("pull", "honey", (0, 47, 72), pull, steps=large, smooth=True)
    if near:
        yield disk("inlay", "wine", (0, 47, 92), -0.4, 0.8, 6, 0.48, steps=small)
    yield plate("frame", "brass", rect(0, 86, 78, 29, 6), 62, 65, 1, steps=roll)
    yield plate("print", "label", rect(0, 86, 75, 27, 5), 64.7, 65.6, 0.32,
                uv=lambda x, y: (0.5 + x / 75, 0.5 - (y - 86) / 27), steps=roll)


def grilles(level):
    roll = level.roll
    near = level.name != "far"
    for hand in (-1, 1):
        for panel in side(hand, roll, near):
            # Turn the front drawing to the left or right wall.
            for a in (panel.points, panel.normals):
                a[:, [0, 2]] = a[:, [2, 0]] * [hand, -hand]
            yield panel


def side(hand, roll, near):
    vents = [rect(x, 0, 7, 44 - abs(x) * 0.65, 3) for x in range(-30, 31, 15)]
    tag = f"side{hand}"
    at = (64 * hand, 61, 0)
    yield plate(tag + "well", "ink", rect(0, 0, 76, 52, 3), -0.4, 0.97, 0.12, pos=at, steps=roll)
    yield plate(tag, "ocean", rect(0, 0, 96, 67, 10), 0, 3, 0.86, vents, pos=at, steps=roll)
    if near:
        yield plate(tag + "edge", "brass", rect(0, 0, 91, 62, 8), 2.7, 3.55, 0.32,
                    [rect(0, 0, 88, 59, 7)], pos=at, steps=roll)


def hopper(level):
    large, small = level.large, level.small
    near = level.name != "far"
    close = level.name == "close"
    rise = LIP - 184
    # The opening around the hub is real. Inside wall returns to the lip.
    yield disk("hearth", "ink", (0, 116, 0), 0, 1, 24, axis="down", steps=large)
    yield pipe("neck", "brass", (0, 0, 0), -128, -115, 32, 10, 1, "down", large)
    # Each run starts with a station to keep even at distance. Follow the
    # outer curve down to the 21 mm throat, then the inside back to the rim.
    wall = [
        [(0, 63), (1, 65)], [(4, 65), (8, 62), (14, 61)], [(20, 59), (27, 55)],
        [(35, 49), (42, 41), (47, 34)], [(51, 28), (55, 25)], [(58, 25)],
        [(58, 21), (54, 21)], [(48, 25), (43, 32), (39, 39)], [(32, 46), (25, 52)],
        [(18, 56), (11, 58)], [(4, 59)], [(0, 60)], [(0, 63)],
    ]
    profile = [(s * (58 + rise) / 58, r) for run in wall for s, r in (run if near else run[:1])]
    yield turn("bowl", "glaze", (0, LIP - 2, 0), profile, "down", large, repeat=(4, 1), smooth=True)
    yield pipe("lip", "honey", (0, 0, 0), -LIP, 7 - LIP, 66, 7, 1.5, "down", large)
    if near:
        stripe = 171 + rise * 0.81
        yield pipe("pinstripe", "brass", (0, 0, 0), -stripe, 1.2 - stripe, 62.3, 1.7, 0.25, "down", large)
        yield pipe("collar", "bronze", (0, 0, 0), -132, -127, 29, 6, 0.6, "down", large)
        for x in [-57, 57]:
            for z in [-57, 57]:
                name = f"rivet{x}.{z}"
                yield disk(name, "brass", (x, 116, z), -1, 1, 5, 0.35, "down", small)
                if close:
                    yield disk(name + "cap", "honey", (x, 117, z), -2, 1, 3, 0.44, "down", small)
    yield disk("shaft", "iron", (0, 0, 0), -203, -116, 7, 0.65, "down", small)
    for name, y, r, h, paint in [
        ("burr", 128, 15, 20, "bronze"),
        ("nut", 187, 14, 7, "brass"),
        ("cap", 201, 10, 9, "honey"),
    ]:
        yield disk(name, paint, (0, y, 0), -h, 0, r, 0.8, "down", small)
    if close:
        yield pipe("knurled", "knurl", (0, 0, 0), -193, -188, 14.5, 1, 0.4, "down", 64, repeat=(6, 1))


def crank(level, socket):
    small, roll = level.small, level.roll
    near = level.name != "far"
    close = level.name == "close"
    reach = socket[0]
    bridge = BRIDGE
    top = socket[1]
    bottom = top - 8
    bends = [
        (-10, bottom), (13, bottom), (36, bridge), (80, bridge),
        (reach - 15, bottom), (reach + 10, bottom), (reach + 10, top), (reach - 12, top),
        (82, bridge + 17), (34, bridge + 17), (10, top), (-10, top),
    ]
    windows = [
        roundpath([(x - 10, bridge + 4), (x + 8, bridge + 4),
                   (x + 10, bridge + 13), (x - 8, bridge + 13)], 3, roll + 1)
        for x in (46, 70)
    ]
    yield plate("arm", "brass", roundpath(bends, 4, roll + 1), -6, 6, 0.91, windows, steps=roll)
    if near:
        yield disk("stud", "bronze", (58, bridge + 8, 0), -7, 7, 2.6, steps=small)
        yield disk("indicator", "ink", (0, 0, 0), -211, -209, 8, 0.55, "down", small)
        yield disk("star", "brass", (0, 0, 0), -213, -211, 5, 0.32, "down", 8)
        if close:
            for i in range(24):
                angle = radians(i * 15)
                x, z = 11.8 * sin(angle), -11.8 * cos(angle)
                radius = 0.85 if i % 3 == 0 else 0.38
                yield disk(f"index{i}", "ink", (x, 194, z), -0.19, 0.2, radius, 0.09, "down", 12)


def fitting(level, grip):
    """Local Y = 0 is the contact between the crank and the ferrule."""
    small = level.small
    origin = (0, 0, 0)
    yield disk("grip.pin", "bronze", origin, -44, 12, 4, 0.5, "down", small)
    yield disk("grip.socket", "honey", origin, -6, 0, 10, 0.64, "down", small)
    if grip == "barrel":
        profile = [(0, 0), (0, 10), (3, 13), (19, 16), (34, 13), (39, 9), (39, 0)]
        wood = "wood"
    else:
        profile = [
            (0, 0), (0, 7), (2, 11), (6, 14), (10, 15), (16, 14), (24, 10),
            (29, 9), (32, 10), (34, 12), (36, 12), (39, 9), (39, 0),
        ]
        wood = "ebony"
    yield turn("grip.knob", wood, (0, 42, 0), profile, "down", small, smooth=True)
    if level.name == "far":
        return
    yield disk("grip.button", "honey", origin, -45, -41, 6, 0.95, "down", small)
    yield disk("grip.stone", "wine", origin, -45.5, -44, 3.6, 0.45, "down", small)
    if grip == "barrel":
        yield pipe("grip.band", "bronze", origin, -27, -20, 16.3, 2, 0.5, "down", level.large)
    else:
        yield pipe("grip.ring", "brass", origin, -9, -7, 12.3, 2, 0.3, "down", small)
        yield pipe("grip.wire", "honey", origin, -31, -29, 15.25, 1, 0.44, "down", level.large)
