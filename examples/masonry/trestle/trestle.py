"""Fit and check a timber beam on two posts over a fixed prepared bed."""

import argparse
import sys
from pathlib import Path

from masonry.curve import SupportGraph, SupportPolicy, SupportRegion

DEFAULT_WIDTH_MM = 1000
POST_SIZE_MM = 180
POST_HEIGHT_MM = 920
BEAM_END_MM = 85
BED_BOUNDS = ((-140, -150, -120), (2060, 330, 0))
POLICY = SupportPolicy(
    min_coverage=1.0,
    max_overhang_mm=0,
    gap_tolerance_mm=2,
    max_overlap_mm=2,
    sample_mm=15,
    require_anchor=True,
)


def box(lower, upper):
    """Closed, outward-facing triangle mesh in world millimetres."""
    x0, y0, z0 = lower
    x1, y1, z1 = upper
    a, b, c, d = (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)
    e, f, g, h = (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)
    return (
        (a, c, b), (a, d, c),
        (e, f, g), (e, g, h),
        (a, b, f), (a, f, e),
        (b, c, g), (b, g, f),
        (c, d, h), (c, h, g),
        (d, a, e), (d, e, h),
    )


def bearing(name, x):
    return SupportRegion(name, (x, 0, x + POST_SIZE_MM, POST_SIZE_MM), direction="-z")


def build_trestle(
    width_mm=DEFAULT_WIDTH_MM, *, fixed_right=False, move_right_mm=0, remove_right=False, lift_mm=0
):
    """Return the emitted member meshes and measured support for each bearing."""
    if width_mm <= 0:
        raise ValueError("clear width must be positive")
    if lift_mm < 0:
        raise ValueError("lift must be nonnegative")

    right_seat = POST_SIZE_MM + width_mm
    fixed_position = POST_SIZE_MM + DEFAULT_WIDTH_MM
    if fixed_right:
        if right_seat != fixed_position:
            raise ValueError(
                f"fixed right_post starts at {fixed_position} mm, but the requested right seat "
                f"starts at {right_seat} mm. "
                f"Use {DEFAULT_WIDTH_MM} mm clear width or release the post."
            )
        if move_right_mm or remove_right or lift_mm:
            raise ValueError("fixed right_post cannot be moved or removed")

    post_top = lift_mm + POST_HEIGHT_MM
    members = {"bed": box(*BED_BOUNDS)}
    graph = SupportGraph()
    graph.anchor("bed", members["bed"])

    posts = {"left_post": 0}
    if not remove_right:
        posts["right_post"] = fixed_position if fixed_right else right_seat + move_right_mm
    for name, x in posts.items():
        members[name] = box((x, 0, lift_mm), (x + POST_SIZE_MM, POST_SIZE_MM, post_top))
        graph.add(
            name, members[name], regions=(bearing("foot", x),), policy=POLICY, candidates=("bed",)
        )

    members["beam"] = box(
        (-BEAM_END_MM, -50, post_top),
        (right_seat + POST_SIZE_MM + BEAM_END_MM, 230, post_top + 200),
    )
    graph.add(
        "beam",
        members["beam"],
        regions=(bearing("left_seat", 0), bearing("right_seat", right_seat)),
        policy=POLICY,
        candidates=tuple(posts),
    )
    return members, graph.evaluate()


def obj_text(members):
    """Write the measured meshes as named OBJ objects, with metres and Y up."""
    lines = ["# Timber trestle in metres, Y up"]
    offset = 0
    for name, mesh in sorted(members.items()):
        lines.append(f"o {name}")
        point_ids = {}
        faces = []
        for triangle in mesh:
            face = []
            for x, y, z in triangle:
                point = (x, y, z)
                if point not in point_ids:
                    offset += 1
                    point_ids[point] = offset
                    lines.append(f"v {x / 1000:g} {z / 1000:g} {-y / 1000:g}")
                face.append(str(point_ids[point]))
            faces.append("f " + " ".join(face))
        lines.extend(faces)
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width-mm", type=int, default=DEFAULT_WIDTH_MM, help="clear opening")
    parser.add_argument("--lift-mm", type=int, default=0, help="raise the timber above the bed")
    edits = parser.add_mutually_exclusive_group()
    edits.add_argument("--fixed-right", action="store_true", help="fix the right post at its default seat")
    edits.add_argument("--move-right-mm", type=int, default=0, help="shift only the right post")
    edits.add_argument("--remove-right", action="store_true", help="omit the right post")
    parser.add_argument("--obj", type=Path, help="export passing geometry to this OBJ path")
    args = parser.parse_args(argv)
    try:
        members, results = build_trestle(
            args.width_mm,
            fixed_right=args.fixed_right,
            move_right_mm=args.move_right_mm,
            remove_right=args.remove_right,
            lift_mm=args.lift_mm,
        )
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1

    failed = False
    for group in results.values():
        for result in group:
            verdict = "pass" if result.passed else "fail"
            supporters = ", ".join(result.supporters) or "-"
            gap = "unknown" if result.max_gap_mm is None else f"{result.max_gap_mm:g} mm"
            print(
                f"{result.name}.{result.region} {verdict} "
                f"{result.coverage_ratio:.0%} via {supporters}, "
                f"overhang {result.max_overhang_mm:g} mm, max gap {gap}"
            )
            if not result.passed:
                print(f"  {result.message}")
                failed = True
    if failed:
        return 1
    if args.obj:
        args.obj.write_bytes(obj_text(members).encode("ascii"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
