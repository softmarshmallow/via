"""Check authored floor levels and meetings through Via's native surface query."""

import json
import subprocess
import sys
from pathlib import Path

FLOOR = "grotto_floor.grade"
SHELF = "grotto_shelf.grade"
RAMP = "grotto_ramp.grade"
SKYLIGHT = "grotto_skylight.grade"


def check_surfaces(via, world, build, variant):
    receipt = json.loads(build.with_suffix(".caverns.json").read_text())
    anchor_x = 60_000 if variant == "moved" else 32_000
    ledges = variant in {"ledges", "no-ramp"}
    if ledges:
        points = [(23_200, 44_000), (30_350, 41_000), (41_500, 48_000)]
    else:
        points = [
            (anchor_x, 33_000),
            (anchor_x + 2_650, 24_500),
            (anchor_x - 3_250, 48_000),
            (anchor_x + 750, 48_000),
        ]
    query = build.with_suffix(".points.json")
    query.write_text(
        json.dumps(dict(zip(("x", "y"), zip(*points), strict=True))) + "\n"
    )
    report = build.with_suffix(".surfaces.json")
    subprocess.run(
        [
            via,
            "query",
            world,
            "surfaces_at",
            "--lib",
            "lib",
            "--change",
            build.parent / receipt["change"],
            "--in",
            query,
            "--out",
            report,
        ],
        check=True,
    )
    columns = json.loads(report.read_text())
    surfaces = [{} for _ in points]
    for index, name, elevation in zip(
        columns["point"], columns["surface"], columns["z"], strict=True
    ):
        surfaces[index][name] = elevation

    def level_at(index, name, expected):
        actual = surfaces[index].get(name)
        if actual is None or abs(actual - expected) > 0.05:
            raise SystemExit(
                f"{variant}: {name} at {points[index]} expected {expected}, found {actual}"
            )

    meetings = json.loads((build / "meets.json").read_text())["meets"]
    gaps = {row["a"]: row["gap"] for row in meetings}
    for end in ("start", "end"):
        if gaps.get(f"grotto_entry_walk.{end}") != 0:
            raise SystemExit(
                f"{variant}: entry walk {end} has no zero-gap native meeting"
            )
    if ledges:
        level_at(0, FLOOR, 0.0)
        level_at(0, SHELF, 3.0)
        level_at(2, "grotto_opposed.grade", 3.95)
        has_ramp = variant == "ledges"
        if has_ramp:
            level_at(1, RAMP, 1.5)
        elif RAMP in surfaces[1]:
            raise SystemExit("no-ramp: native ramp surface is still present")
        actual = {
            name: gap for name, gap in gaps.items() if name.startswith("grotto_ramp.")
        }
        if actual != (
            {"grotto_ramp.start": 0, "grotto_ramp.end": 0} if has_ramp else {}
        ):
            raise SystemExit(f"{variant}: unexpected native ramp meetings {actual}")
    else:
        level_at(0, FLOOR, 0.0)
        if (FLOOR in surfaces[1]) != (variant == "wide"):
            raise SystemExit(
                f"{variant}: native entry width does not match the authoring edit"
            )
        open_side, closed_side = (3, 2) if variant == "skylight" else (2, 3)
        if SKYLIGHT not in surfaces[open_side] or SKYLIGHT in surfaces[closed_side]:
            raise SystemExit(
                f"{variant}: native skylight surface does not match the aperture"
            )
    print(f"{variant}: native surfaces and meetings match the recipe")


if __name__ == "__main__":
    via, world, build, variant = sys.argv[1:]
    check_surfaces(via, Path(world), Path(build), variant)
