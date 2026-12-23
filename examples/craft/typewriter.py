"""Folio 42. Recut the chassis for a ledger keyboard or extend the paper carriage."""

import argparse
import sys
from math import cos, radians, sin, tau
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import Joints, geometry
from lettering import legend
from shapes import Frame, disk, grid, pipe, plate, rect, roundpath, spar, turn

PAINT = {
    "lagoon": ("107174", 0.34, 0.33, "turned"),
    "claret": ("8D202B", 0.34, 0.34, "turned"),
    "shadow": ("11292E", 0.48, 0.43, "turned"),
    "rubber": ("231D20", 0.05, 0.59, None),
    "steel": ("838886", 0.9, 0.48, "turned"),
    "silver": ("EEE7D5", 0.88, 0.31, "turned"),
    "gold": ("F7BD62", 0.83, 0.37, "turned"),
    "paper": ("E6CC9F", 0.02, 0.81, None),
    "carbon": ("201C22", 0.02, 0.65, None),
    "signal": ("C42013", 0.19, 0.36, None),
    "porcelain": ("F3DCAF", 0.12, 0.28, None),
}
SIDES = [("left", -1), ("right", 1)]
STEPS = {"close": 32, "play": 16, "far": 10}
PLATEN = (0, 127, -92)
LEAN = 11
PAPER = Frame.turn("x", -LEAN, (0, 127 + 20.3 * sin(radians(LEAN)), -92 + 20.3 * cos(radians(LEAN))))


def box(name, paint, at, width, height, depth, edge=0.5, corner=0):
    return plate(
        name,
        paint,
        rect(0, 0, width, height, corner),
        -depth / 2,
        depth / 2,
        edge,
        pos=at,
        steps=1,
    )


def circles(cx, cy, radius, steps):
    return [(cx + radius * cos(a), cy + radius * sin(a)) for a in np.arange(steps) * tau / steps]


# Shoulder widths in mm. Centre the bank after allowing 3 mm between cups.
FUNCTIONS = {"TAB": 30, "TOTAL": 50, "DR": 26, "CR": 26, "NET": 30, "SET": 30}


# A cap's legend is its address. Moving Q to a different row takes the inlay with it.
def keyboard(ledger):
    rows = [
        ("1234567890", 0),
        ("AZERTYUIOP" if ledger else "QWERTYUIOP", -5),
        ("QSDFGHJKLM" if ledger else "ASDFGHJKL+", 0),
        ("WXCVBN+-=/" if ledger else "ZXCVBNM-=/", 5),
    ]
    if ledger:
        gap = 3
        left = -(sum(FUNCTIONS.values()) + (len(FUNCTIONS) - 1) * gap) / 2
        for glyph, width in FUNCTIONS.items():
            yield glyph, (left + width / 2, 76, 49)
            left += width + gap
    for row, (letters, offset) in enumerate(rows, start=int(ledger)):
        for i, glyph in enumerate(letters):
            x = offset + (i - (len(letters) - 1) / 2) * 20
            yield glyph, (x, 76 - 8 * row, 49 + 22 * row)


def key(glyph, level, custom, raised):
    k = f"key.{glyph}."
    steps = STEPS[level]
    special = glyph in FUNCTIONS
    face = "signal" if glyph == "Q" and custom else "porcelain"
    lift = 2 if raised and glyph == "Q" else 0
    yield disk(k + "stem", "steel", (0, 0, 0), -19, -3.5, 2.6, steps=8)
    if special:
        width = FUNCTIONS[glyph]
        yield box(k + "cup", "gold", (0, 0, -2), width, 17, 4, 0.75, 4)
        yield box(k + "face", face, (0, 0, 0.8), width - 2, 15, 1.6, 0.6, 4)
    else:
        # The inset rests on the flat floor of the socket inside its turned lip.
        lip = [(-4, 0), (-4, 5.6), (-2, 8.7), (1.6, 8.7), (1.6, 7.6), (0, 7.6), (0, 0)]
        yield turn(k + "cup", "gold", (0, 0, 0), lip, steps=steps)
        yield disk(k + "face", face, (0, 0, lift), 0, 1.5, 7.48, 0.24, steps=steps)
    if custom and glyph == "Q":
        # The proofreader's touch bar sits below the printed tail.
        yield box(k + "touch", "gold", (0, -5, 1.78 + lift), 5, 0.75, 0.7, 0.23)
    if level != "far":
        yield legend(k + "letter", glyph, (0, 0, 1.72 + lift), 3.4 if special else 6, "carbon")


def bank(level, keys, custom, raised):
    for glyph, at in keys:
        x, y, z = at
        yield from Frame.turn("x", -82, at).carry(key(glyph, level, custom, raised))
        # Staggered banks of bell cranks disappear into the throat.
        yield box(f"key.{glyph}.lever", "steel", (x, y - 19, (z + 22) / 2), 2.1, 4, z - 22)
    front = keys[-1][1][2] + 22
    for side, hand in SIDES:
        yield box("space." + side, "silver", (hand * 55, 27, front), 6, 17, 5)
        yield box("shift." + side, "signal", (hand * 114, 43, front - 25), 16, 8, 24, 2, 4)
        yield box("shift." + side + ".stem", "silver", (hand * 114, 31, front - 25), 5, 22, 6)
    if level != "far":
        for side, hand in SIDES:
            yield from Frame.turn("x", -90, (hand * 114, 47.1, front - 25)).carry(
                [
                    plate(
                        "shift." + side + ".arrow",
                        "porcelain",
                        [(-3, 1), (0, 5), (3, 1), (1, 1), (1, -5), (-1, -5), (-1, 1)],
                        -0.25,
                        0.12,
                        0.09,
                    )
                ]
            )
    yield box("space.bar", "rubber", (0, 39, front), 160, 9, 16, 3, 5)
    yield box("space.trim", "gold", (0, 36, front + 7.9), 151, 1, 1, 0.22)


def cabinet(level, ledger, front, paint):
    # Side elevation in (-Z, Y). Cut the ventilation slots right through each casting.
    flank = [
        (-front, 12),
        (137, 12),
        (137, 91),
        (117, 109),
        (61, 109),
        (53, 104),
        (-16, 104),
        (-44, 78),
        (54 - front, 44),
        (-front, 34),
    ]
    if ledger:
        # A second step for the deeper bank, and a raised lip along its cheeks.
        flank[-3:] = [(-40, 98), (-56, 78), (-120, 65), (-134, 44), (-front, 40)]
    slots = []
    for i in range(8 if ledger else 5):
        x = 4 + i * (12 if ledger else 18)
        slots.append(rect(x, 66, 6 if ledger else 9, 27 + 3 * i, 2))
    middle = (front - 137) / 2
    yield box("case.bed", "shadow", (0, 14, middle), 263, 14, front + 137, 4, 8)
    yield box("case.chin", paint, (0, 24, front - 4), 256, 20, 9, 3, 6)
    yield box("case.line", "gold", (0, 23, front + 0.7), 251, 2.4, 1, 0.32)
    yield box("case.back", paint, (0, 51, -130), 252, 78, 12, 4, 6)
    # Removable access cover between two banks of rolled cooling ribs.
    yield box("case.service", "shadow", (0, 51, -137), 105, 51, 3, 1, 6)
    if level != "far":
        for side, hand in SIDES:
            for i in range(4):
                yield box(f"case.{side}.rib{i}", paint, (hand * 88, 35 + 10 * i, -136), 56, 5, 5, 1.3, 2.4)
            for i in (-1, 1):
                yield disk(
                    f"case.{side}.stud{i}", "gold", (hand * 45, 51 + 18 * i, -138.4), -1, 1, 2.4, steps=12
                )
        yield from Frame.turn("y", 180, (0, 51, -138.6)).carry(
            [legend("case.serial", "F42  0376", (0, 0, 0), 5, "porcelain")]
        )
    yield box("case.table", "shadow", (0, 71, -41), 245, 18, 122, 3)
    yield box("case.mask", paint, (0, 66, 21), 247, 49, 12, 4, 8)
    # The raised face conceals the slotted comb below the reel deck.
    yield plate("case.shield", "gold", rect(0, 77, 103, 17, 7), 26, 28, 0.65)
    yield plate("case.lozenge", "shadow", rect(0, 77, 100, 14, 6), 28, 28.5, 0.18)
    yield box("case.crown", "gold", (0, 87, 27), 239, 1.5, 1.3, 0.45)
    yield box("case.apron", "shadow", (0, 19.8, 81), 239, 5, 110, 1)
    yield box("case.tray", "shadow", (0, 56, -101), 240, 65, 46, 4, 8)
    yield box("case.bedplate", "steel", (0, 92, -100), 216, 8, 41, 1.7, 5)
    for side, hand in SIDES:
        k = "case." + side + "."
        yield from Frame.turn("y", 90, (hand * 128, 0, 0)).carry(
            [
                plate(k + "wall", paint, roundpath(flank, 10), -6, 6, 1.65, holes=slots),
            ]
        )
        # Stamped wings on the face. The two profiles leave the badge removable.
        for i in range(3):
            length = 53 - 11 * i
            wing = [(55, 0), (55 + length, 0), (51 + length, -2.1), (55, -2.1)]
            yield plate(k + f"wing{i}", "gold", [(hand * x, y + 82 - i * 4) for x, y in wing], 26.8, 28, 0.29)
        yield disk(k + "latch", "silver", (hand * 112, 71, 27), -1, 1.5, 3.5, steps=16)
        if level == "close":
            yield box(k + "slot", "shadow", (hand * 112, 71, 28.51), 4.7, 0.76, 0.15, 0.05)
        # Ribbon selector, set into the right-hand casting.
        if hand == 1:
            at = (134, 55, 36)
            yield disk(k + "dial", "gold", at, -1, 1, 14, axis="x", steps=STEPS[level])
            yield disk(k + "dial.face", "shadow", at, 1, 3, 12, axis="x", steps=STEPS[level])
            yield disk(k + "dial.pin", "silver", at, 3, 6, 4, axis="x", steps=STEPS[level])
            yield box(k + "dial.arm", "silver", (139, 48, 36), 3, 16, 4, 1)
            yield box(k + "dial.tip", "signal", (139, 40, 36), 6, 8, 9, 1.5, 3)
        yield box(k + "mesh", "carbon", (hand * 121, 64, -48), 1, 62, 109, 0.25)
        yield box(k + "sill", "gold", (hand * 134, 28, middle), 1.5, 2.2, front + 125, 0.5)
        for tag, z in [("toe", front - 25), ("heel", -112)]:
            yield disk(k + tag, "rubber", (hand * 106, 0, z), -8, 0, 14, 1, "down", STEPS[level])
            if level != "far":
                yield disk(k + tag + ".pin", "gold", (hand * 134, 20, z), -1, 1, 3.4, axis="x", steps=16)


def spools(level, paint):
    steps = STEPS[level]
    for side, hand in SIDES:
        k = f"reel.{side}."
        # The deck beneath is continuous. The spool plates have true windows.
        pieces = [
            disk(k + "base", paint, (0, 0, 0), 0, 4, 33, 1, steps=2 * steps),
            disk(k + "tape", "carbon", (0, 0, 0), 10, 16, 26, steps=2 * steps),
            disk(k + "stripe", "signal", (0, 0, 0), 4, 10, 26, steps=2 * steps),
            disk(k + "catch", "gold", (0, 0, 0), 18, 21, 6, steps=steps),
            disk(k + "bolt", "shadow", (0, 0, 0), 21, 22, 3, steps=steps),
        ]
        cuts = [circles(17 * sin(a), 17 * cos(a), 6.8, steps) for a in np.arange(6) * tau / 6]
        pieces.append(plate(k + "lid", "steel", circles(0, 0, 28, steps * 2), 16, 18, 0.5, holes=cuts))
        pieces.append(pipe(k + "edge", "silver", (0, 0, 0), 16, 19, 29, 1, steps=2 * steps))
        yield from Frame.turn("x", -90, (hand * 87, 80, -24)).carry(pieces)
        yield disk(k + "guide", "silver", (hand * 53, 80, -49), -31, 0, 2, axis="down", steps=steps)
        yield box(k + "finger", "silver", (hand * 9, 101, -60), 2.4, 41, 4)
        yield box(k + "fork", "gold", (hand * 9, 120, -60), 8, 4, 8, 0.35, 1)
    path = [(-87, 96, -50), (-53, 100, -51), (-9, 118, -59), (9, 118, -59), (53, 100, -51), (87, 96, -50)]
    for label, dy in [("carbon", 0), ("signal", -6)]:
        rows = [[(x, y + dy + shift, z) for x, y, z in path] for shift in (-6, 0)]
        yield grid("ribbon." + label, label, rows, row_first=False)


def basket(level):
    # Resting slugs and separate arms radiate from the segment under the ribbon.
    yield box("basket.segment", "steel", (0, 83, -57), 44, 6, 15, 1, 4)
    count = 42 if level != "far" else 21
    for i in range(count):
        angle = 110 * (i / (count - 1) - 0.5)
        name = f"basket.{i if count == 42 else i * 2}."
        arm = box(name + "arm", "steel", (0, 86, 45), 0.8, 7, 50, 0.25)
        slug = box(name + "slug", "silver", (0, 89, 71), 2.6, 9, 10, 0.45)
        yield from Frame.turn("y", angle, (0, 0, -63)).carry([arm, slug])
    for i, radius in enumerate((20, 78)):
        path = [
            (radius * sin(a), 87 + i * 5, radius * cos(a) - 63) for a in np.linspace(-1, 1, STEPS[level] + 1)
        ]
        yield spar(f"basket.rim{i}", "gold", path, 2.5, sides=10, start=(0, 1, 0))


def sheet(level):
    # From the rear, around the platen, then up past the paper bail.
    angles = np.linspace(-radians(115), radians(LEAN), STEPS[level] + 1)
    arc = [(127 + 20.3 * sin(t), -92 + 20.3 * cos(t)) for t in angles]
    paper = PAPER
    ends = [paper.point((0, y, 0))[1:] for y in (50, 109)]
    rows = [[(-94, y, z), (94, y, z)] for y, z in arc + ends]
    yield grid("carriage.sheet", "paper", rows, row_first=False)
    yield grid("carriage.back", "paper", rows, row_first=True)
    if level != "far":
        lines = [
            legend("carriage.title", "THE MORNING EDITION", (0, 90, 0.22), 5.8, "carbon"),
            box("carriage.rule", "signal", (0, 82, 0.18), 160, 0.8, 0.16, 0.06),
        ]
        for i, text in enumerate(["ISSUE 042", "PORT OFFICE", "THE NIGHT TRAIN IS IN"]):
            lines.append(
                legend(f"carriage.text{i}", text, (-80 + len(text) * 1.8, 73 - 8 * i, 0.22), 3, "carbon")
            )
        yield from paper.carry(lines)


def carriage(level, half, paint):
    steps = STEPS[level]
    yield disk("carriage.platen", "rubber", PLATEN, -half, half, 20, 1, "x", steps * 2)
    yield box("carriage.rail", "shadow", (0, 99, -104), half * 2 + 25, 12, 52, 2, 4)
    yield box("carriage.shelf", "shadow", (0, 123, -114), half * 2, 30, 4, 1.3, 4)
    yield box("carriage.scale", "silver", (0, 110, -63), half * 2, 9, 4, 1)
    # Use the same tangent for the printed sheet, the rollers and the wire bail.
    bail = PAPER.point((0, 24, 6.8))
    yield disk("carriage.bail", "silver", bail, -half, half, 1.7, axis="x", steps=steps)
    if level == "close":
        for i in range(-int(half / 3), int(half / 3) + 1):
            length = 5 if i % 5 == 0 else 2
            yield box(
                f"carriage.tick{i}", "carbon", (3 * i, 114 - length / 2, -60.97), 0.55, length, 0.25, 0.09
            )
    for side, hand in SIDES:
        k = "carriage." + side + "."
        x = hand * half
        spindle = Frame.turn("x", -LEAN, (hand * 66, *bail[1:]))
        # Keep a station at the contact normal even on the distant copy.
        yield from spindle.carry(
            [
                disk(k + "ferrule", "gold", (0, 0, 0), 6, 7, 6, axis="x", steps=steps),
                disk(k + "roller", "rubber", (0, 0, 0), -6, 6, 6.8, 0.6, "x", steps + (-steps % 4)),
            ]
        )
        yield box(k + "stop", paint, (0.68 * x, 109, -60), 12, 12, 6, 1, 3)
        yield plate(k + "pointer", "gold", [(-4, 3), (0, -3), (4, 3)], 0, 1, 0.2, pos=(0.68 * x, 109, -57))
        yield box(k + "ear", paint, (x + hand * 7, 126, -92), 10, 54, 55, 2.2, 4)
        yield box(k + "bail", "steel", (x - hand * 1.5, 143, -80), 4, 27, 24, 1.4, 4)
        # A fixed 2 mm shoulder between the end of the cylinder and the cheek.
        axis = Frame.turn("y", 90 * hand, (x, 127, -92))
        ends = [
            disk(k + "bush", "gold", (0, 0, 0), 0, 2, 9, steps=steps),
            disk(k + "shaft", "silver", (0, 0, 0), 12, 21, 7, steps=steps),
            disk(k + "knob", "rubber", (0, 0, 0), 19, 39, 17, 2, steps=2 * steps),
            disk(k + "skirt", "silver", (0, 0, 0), 16, 20, 18, steps=steps),
            disk(k + "hub", "gold", (0, 0, 0), 39, 41, 9, steps=steps),
        ]
        if level != "far":
            ends.extend(
                [
                    pipe(k + "ring", "silver", (0, 0, 0), 38.8, 39.8, 14, 1.2, steps=steps),
                    disk(k + "screw", "steel", (0, 0, 0), 41, 42, 4, steps=steps),
                    box(k + "notch", "carbon", (0, 0, 42), 5, 0.85, 0.34, 0.12),
                ]
            )
        yield from axis.carry(ends)
        if level == "close":
            for i, a in enumerate(np.arange(32) * tau / 32):
                yield disk(
                    k + f"rib{i}",
                    "rubber",
                    axis.point((16.9 * cos(a), 16.9 * sin(a), 29)),
                    -8,
                    8,
                    0.8,
                    axis="x",
                    steps=6,
                )
    line = [(0, 0, 0), (0, 23, 21), (-14, 34, 30), (-14, 44, 84), (12, 48, 100)]
    lever = Frame(at=(-half - 10, 134, -86))
    yield from lever.carry(
        [
            spar("carriage.return", "silver", line, 3, sides=12, start=(1, 0, 0)),
            box("carriage.thumb", "rubber", line[-1], 33, 9, 17, 1.5, 5),
        ]
    )
    yield from sheet(level)


def inspect(model, receipt, keys, half):
    """Measure the insert seats and both rollers and shoulders on the grouped drawing."""
    faces = dict(geometry(model, receipt))
    joints = Joints(faces, receipt["level"])
    last = None
    for glyph, at in keys:
        k = f"key.{glyph}."
        axis = Frame.turn("x", -82, at)
        joints.require_gap(
            k + "cup",
            k + "face",
            axis.point((0, 0, -3)),
            axis.point((0, 0, 3)),
            target=0,
            tolerance=0.01,
            remedy=f"Seat the {glyph} insert inside its rolled lip.",
        )
        x = faces[k + "cup"][:, :, 0]
        if x.min() < -119 or x.max() > 119:
            raise ValueError(f"{k}cup leaves its 238 mm opening. Narrow the bank or recut the case.")
        if last and at[2] == last[0] and x.min() - last[1] < 1:
            raise ValueError(f"{k}cup needs 1 mm to its left. Separate these two keys.")
        last = (at[2], x.max())
    for side, hand in SIDES:
        joints.require_gap(
            "carriage.sheet",
            "carriage." + side + ".roller",
            PAPER.point((hand * 66, 24, -5)),
            PAPER.point((hand * 66, 24, 4)),
            target=0,
            tolerance=0.01,
            remedy="Set the roller against the front of the paper.",
        )
        joints.require_gap(
            "carriage.platen",
            "carriage." + side + ".bush",
            (hand * (half - 3), 131, -92),
            (hand * (half + 4), 131, -92),
            target=0,
            tolerance=0.01,
            remedy="Refit the end bush to the paper cylinder.",
        )
    print(receipt["level"], len(keys), "seated inserts and both rollers and shoulders")


def draw(args, level):
    keys = list(keyboard(args.swap))
    front = keys[-1][1][2] + 41
    half = args.span / 2
    paint = "claret" if args.swap else "lagoon"
    parts = list(cabinet(level, args.swap, front, paint))
    parts.extend(bank(level, keys, args.custom, args.misfit))
    parts.extend(basket(level))
    parts.extend(spools(level, "shadow"))
    parts.extend(carriage(level, half, "shadow"))
    if level != "far":
        parts.append(legend("case.brand", "FOLIO 42", (0, 77, 28.6), 8.3, "porcelain"))
    mounts = {
        "left": (-half, 127, -92),
        "right": (half, 127, -92),
        "strike": (0, 127, -72),
        "q": dict(keys)["Q"],
    }
    if args.explode:
        offsets = {
            "carriage": (0, 87, -50),
            "basket": (0, 68, 0),
            "reel": (0, 68, 0),
            "ribbon": (0, 68, 0),
            "key": (0, 26, 48),
            "shift": (0, 26, 48),
            "space": (0, 26, 48),
        }
        parts = [p.translated(offsets.get(p.name.split(".")[0], (0, 0, 0))) for p in parts]
        mounts = {}
    result = encode(parts, mounts, level, palette=PAINT)
    if not args.explode:
        inspect(*result, keys, half)
    print(level, len(parts), "parts", sum(len(p.faces) for p in parts), "triangles")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--edit", action="store_const", const=322, dest="span", default=242, help="fit the wide carriage"
    )
    parser.add_argument("--swap", action="store_true", help="exchange the keyboard and casting")
    parser.add_argument("--custom", action="store_true", help="keep a red Q")
    parser.add_argument("--misfit", action="store_true", help="raise the insert without moving its socket")
    parser.add_argument("--explode", action="store_true", help="separate the groups for inspection only")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.explode and args.misfit:
        parser.error("Check the fitted machine before pulling it apart.")
    write_pack(args.folder, "typewriter", {level: draw(args, level) for level in STEPS})
