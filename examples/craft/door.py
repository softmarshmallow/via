"""Reading Room double doors. Both leaves swing towards +Z, in millimetres."""

import argparse
import sys
from math import cos, dist, pi, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from export import encode, write_pack
from fit import crossings, geometry, probe, tree
from shapes import Frame, disk, inset, pipe, plate, rect

PAINT = {
    "pine": ("0F5452", 0.17, 0.41, None),
    "sea": ("1B7670", 0.24, 0.36, None),
    "glass": ("79C8D1", 0.18, 0.19, None, 0.43),
    "amber": ("FFA327", 0.20, 0.26, None, 0.86),
}
HINGES = (310, 1150, 2070)
SWING = 58


def surround(name, finish, outline, width, lo, hi, bevel):
    return plate(name, finish, outline, lo, hi, bevel, holes=[inset(outline, width)])


def portal():
    yield plate("frame.sill", "bronze", rect(0, 12, 2150, 24), -115, 120, 4)
    yield plate("frame.head", "pine", rect(0, 2389, 2120, 102), -95, 42, 5)
    yield plate("frame.cornice", "brass", rect(0, 2410, 2190, 22), -105, 70, 4)
    for side in (-1, 1):
        key = f"frame.jamb{side}."
        x = side * 985
        yield plate(key + "post", "pine", rect(x, 1181, 150, 2314), -95, 27, 5)
        yield plate(key + "stop", "blue", rect(side * 887, 1181, 50, 2314), -95, -34, 3)
        yield plate(key + "base", "blue", rect(x, 115, 180, 182), -99, 45, 4)
        yield plate(key + "cap", "sea", rect(x, 2294, 180, 88), -99, 45, 4)
        for dx in (-24, 0, 24):
            yield plate(key + str(dx), "sea", rect(x + dx, 1228, 16, 2044), 27, 38, 4)

    # The half-round light springs from the head. Its spokes end at the outer bead.
    def arc(r):
        return [(r * cos(i * pi / 64), 2440 + r * sin(i * pi / 64)) for i in range(65)]

    yield plate("light.pane", "glass", arc(901), -8, 8, 2)
    yield plate("light.arch", "pine", arc(1060) + arc(901)[::-1], -95, 31, 5)
    for i, (r, w, finish) in enumerate(
        [(1030, 18, "brass"), (966, 43, "sea"), (917, 20, "honey"), (700, 18, "brass")]
    ):
        yield plate(f"light.arc{i}", finish, arc(r) + arc(r - w)[::-1], 8, 44 + i, 3)
    for i in range(1, 12):
        yield plate(f"light.ray{i}", "brass", rect(520, 0, 780, 18), 8, 29, 3, pos=(0, 2440, 0), yaw=i * 15)
    yield plate("light.sun", "amber", arc(148), 8, 35, 3)
    yield plate("light.rim", "honey", arc(164) + arc(139)[::-1], 8, 50, 3)
    yield plate("light.key", "honey", [(-56, 3324), (56, 3324), (90, 3516), (-90, 3516)], -99, 62, 5)


def joinery(side, hand, swap):
    x = hand * 456
    panel = rect(x, 510, 590, 616, 24)
    glass = rect(x, 1620, 570, 1150, 42)
    yield plate(side + "rails", "pine", rect(x, 1181, 884, 2298), -78, -18, 5, holes=[panel, glass])
    yield plate(side + "kick", "brass", rect(x, 107, 812, 96, 12), -18, -10, 2)
    yield plate(side + "rail", "sea", rect(x, 928, 786, 80, 24), -18, -6, 4)
    yield plate(side + "line", "honey", rect(x, 928, 722, 12), -6, -2, 1)
    for name, cut in [("lower", panel), ("upper", glass)]:
        yield surround(side + name, "sea", inset(cut, -38), 46, -34, -3, 6)
        yield surround(side + name + ".bead", "honey", cut, 13, -26, 3, 3)

    # The solid panel and its ventilated replacement fit the same rebate.
    slots = [rect(x + 80 * i, 510, 34, 384, 16) for i in range(-2, 3)] if swap else []
    yield plate(
        side + "panel",
        "sea" if swap else "wood",
        panel,
        -67,
        -32,
        5,
        holes=slots,
        uv=lambda a, b: (a / 510, b / 760),
    )
    yield surround(side + "panel.trim", "brass", rect(x, 510, 490, 516, 30), 9, -32, -21, 2)
    yield plate(side + "glass", "glass", glass, -56, -40, 2)
    yield surround(side + "border", "amber", rect(x, 1620, 544, 1124, 80), 49, -40, -33, 2)
    yield surround(side + "lattice", "brass", rect(x, 1620, 454, 1034, 42), 12, -40, -22, 2)
    for dx in [-150, 150]:
        yield plate(side + f"bar{dx}", "blue", rect(x + dx, 1620, 18, 1150), -40, -23, 3)
    for y in [1260, 1980]:
        yield plate(side + f"cross{y}", "brass", rect(x, y, 570, 16), -40, -20, 3)
    lozenge = [(x - 212, 1620), (x, 1330), (x + 212, 1620), (x, 1910)]
    yield plate(side + "honey", "amber", lozenge, -40, -32, 2)
    yield surround(side + "lead", "honey", lozenge, 24, -40, -12, 4)
    yield plate(side + "spine", "blue", rect(x, 1620, 16, 1150), -40, -17, 3)
    yield pipe(side + "roundel", "brass", (x, 1620, 0), -24, -6, 96, 18, 3)
    yield disk(side + "boss", "honey", (x, 1620, 0), -24, 0, 48, 6)


def hinge(name, hand, i, loose):
    """Two fixed eyes and a pin on the jamb. Only the centre eye follows the leaf."""
    y = HINGES[i]
    key = f"frame.{name}hinge{i}"
    at = (0, y, 0)
    fixed = [disk(key, "iron", at, -82, 82, 9, axis="down")]
    for sign in [-1, 1]:
        fixed.append(
            pipe(key + f".eye{sign}", "bronze", (0, y + sign * 54, 0), -23, 23, 16, 7, 1, axis="down")
        )
        fixed.append(
            plate(key + f".tab{sign}", "brass", rect(-hand * 34, y + sign * 54, 46, 34, 6), -18, 3, 2)
        )
    moving = [
        pipe(name + f"knuckle{i}", "brass", (4 if loose else 0, y, 0), -30, 30, 16, 5.5, 1, axis="down"),
        plate(name + f"strap{i}", "brass", rect(hand * 58, y, 94, 44, 12), -18, 3, 3),
        disk(name + f"stud{i}", "bronze", (hand * 83, y, 0), 3, 10, 10, 2),
    ]
    return fixed, moving


def tip(hand):
    return (-hand * 148, 0, 77)


def handle(side, hand):
    yield disk(side + "shaft", "brass", (0, 0, 0), 0, 94, 19, 4)
    yield plate(side + "lever", "honey", rect(-hand * 75, 0, 174, 36, 17), 62, 92, 7)
    yield plate(side + "inset", "ebony", rect(-hand * 76, 0, 93, 26, 10), 91, 100, 4)
    yield disk(side + "tip", "brass", tip(hand), -21, 21, 21, 4)


def stand(x):
    """A floor sign on the approach side of the entrance."""
    at = (x, 0, 345)
    yield disk("stand.foot", "iron", at, -36, 0, 134, 10, "down")
    yield disk("stand.socket", "brass", at, -112, -36, 42, 6, "down")
    yield disk("stand.post", "bronze", at, -1040, -112, 21, 3, "down")
    outline = rect(x, 1110, 324, 182, 32)
    yield plate("stand.board", "pine", outline, 322, 368, 5)
    yield surround("stand.rim", "brass", inset(outline, 10), 7, 368, 372, 1)
    for i in (-1, 0, 1):
        yield plate(
            f"stand.mark{i}", "honey", rect(0, 0, 28, 28), 368, 374, 2, pos=(x + i * 65, 1110, 0), yaw=45
        )


def swing_path(triangles, owners, side, pivot, opened):
    # Turn the exported leaf around its own pin. The opposite leaf stays as drawn.
    hand, other = (-1, "right.") if side == "left" else (1, "left.")
    angles = range(0, SWING + 1, 2) if opened else [0]
    poses = []
    for angle in angles:
        turn = Frame.turn("y", hand * (angle - angles[-1]))
        offset = tuple(a - b for a, b in zip(pivot, turn.point(pivot), strict=True))
        poses.append(Frame(turn.rotation, offset))
    # Select by the original owners, even if a delivered surface is missing.
    moving = [k for k in owners if k.startswith(side + ".")]
    fixed = ["frame.sill"] + [k for k in owners if k.startswith((other, "stand."))]
    pairs = [(part, obstacle) for part in moving for obstacle in fixed]
    hits = list(crossings(triangles, "close", pairs=pairs, poses=poses))
    if hits:
        first = hits[0]
        ends = "blocked" if any(h.pose in (0, len(poses) - 1) for h in hits) else "clear"
        raise ValueError(
            f"{side} swing at {angles[first.pose]} deg. {first.moving} crosses {first.fixed}. "
            f"Endpoints {ends}. Move the stand or refit the leaf."
        )


def inspect(model, receipt, feet, opened):
    triangles = dict(geometry(model, receipt))
    gaps = []
    for side in ["left", "right"]:
        x, _, z = receipt["mounts"][side + "_pin"]["at_mm"]
        swing_path(triangles, receipt["parts"], side, (x, 0, z), opened[side])
        # The centre of the symmetric end button stays at its marker through both turns.
        tip = triangles[side + ".handle.tip"].reshape(-1, 3)
        centre = (tip.max(axis=0) + tip.min(axis=0)) / 2
        if dist(centre, receipt["mounts"][side + "_grip"]["at_mm"]) > 0.001:
            raise ValueError(f"{side} grip off its marker. Carry button and marker through both turns.")
        u, _, v = feet[side]
        foot = probe(tree(triangles["frame.sill"]), tree(triangles[side + ".rails"]), (u, 12, v), (u, 56, v))
        if foot is None:
            raise ValueError(f"{side} sill clearance unknown. Restore both surfaces.")
        if abs(foot.gap - 8) > 0.01:
            raise ValueError(f"{side} sill clearance {foot.gap:.2f} mm. Refit the bottom rail to 8 mm.")
        for i, y in enumerate(HINGES):
            name = f"{side}.knuckle{i}"
            pin = tree(triangles[f"frame.{side}.hinge{i}"])
            eye = tree(triangles[name])
            for dx, dz in [(-21, 0), (21, 0), (0, -21), (0, 21)]:
                sample = probe(pin, eye, (x, y, z), (x + dx, y, z + dz))
                if sample is None:
                    raise ValueError(f"{name} clearance unknown. Restore both bearing surfaces.")
                if abs(sample.gap - 1.5) > 0.1:
                    raise ValueError(
                        f"{name} clearance {sample.gap:.2f} mm. Centre the bore on the pin for 1.5 mm."
                    )
                gaps.append(sample.gap)
    print(f"Pin clearance over {len(gaps)} samples {min(gaps):.3f} to {max(gaps):.3f} mm")


def draw(args):
    parts = list(portal())
    if args.stand is not None:
        parts.extend(stand(args.stand))
    mounts = {}
    feet = {}
    opened = {"left": args.edit, "right": args.right}
    for hand, side in [(1, "left"), (-1, "right")]:
        name = side + "."
        # hand * X points from each hinge line towards the meeting edges.
        pivot = (-hand * 902, 0, 45)
        leaf = Frame.turn("y", -hand * SWING if opened[side] else 0, at=pivot)
        moving = list(joinery(name, hand, args.swap and side == "left"))
        for i in range(len(HINGES)):
            fixed, joint = hinge(name, hand, i, args.misfit and side == "left" and i == 1)
            parts.extend(Frame(at=pivot).carry(fixed))
            moving.extend(joint)
        spindle = (hand * 810, 1070, -14)
        lever = Frame.turn("z", 24 if side == "left" and args.press else 0, at=spindle)
        moving.append(plate(name + "plate", "brass", rect(0, 0, 54, 192, 20), -4, 8, 3, pos=spindle))
        moving.append(disk(name + "key", "ink", spindle, 8, 11, 8, 1).translated((0, -56, 0)))
        # The return lever is the same fitting on the other face of the door.
        moving.extend(lever.carry(handle(name + "handle.", hand)))
        inside = Frame.turn("y", 180, at=(0, 0, -64))
        moving.extend(lever.carry(inside.carry(handle(name + "handle.inner.", -hand))))
        parts.extend(leaf.carry(moving))
        feet[side] = leaf.point((hand * 45, 0, -48))
        mounts[side + "_pin"] = leaf.point((0, HINGES[1], 0))
        mounts[side + "_spindle"] = leaf.point(spindle)
        mounts[side + "_grip"] = leaf.point(lever.point(tip(hand)))
    model, receipt = encode(parts, mounts, "close", palette=PAINT)
    inspect(model, receipt, feet, opened)
    write_pack(args.folder, "door", {"close": (model, receipt)})
    print(len(parts), "parts", sum(len(p.faces) for p in parts), "triangles", receipt["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true", help="swing the left leaf")
    parser.add_argument("--press", action="store_true", help="turn the left lever")
    parser.add_argument("--right", action="store_true", help="swing the right leaf")
    parser.add_argument("--swap", action="store_true", help="ventilate the left panel")
    parser.add_argument("--misfit", action="store_true", help="offset the middle left knuckle")
    parser.add_argument("--stand", type=int, metavar="X", help="place a sign at X mm from the centre")
    draw(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :]))
