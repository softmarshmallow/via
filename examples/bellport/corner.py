"""Reproduce a blind corner with the installed review and masonry implementations."""

import json
import sys
from dataclasses import asdict
from itertools import product

import via

g = via.library("review.geometry")
# SupportGraph ships as library source. There is no via.library alias for it.
sys.path.insert(0, str(via.runtime_path() / "lib"))
from masonry.curve import SupportGraph, SupportPolicy, SupportRegion


def quad(a, b, c, d):
    return ((a, b, c), (c, d, a))


def block(a, b, c, d, low, high):
    points = list(product((a, c), (b, d), (low, high)))
    return tuple(
        t
        for face in (
            (1, 5, 7, 3),
            (0, 2, 6, 4),
            (0, 4, 5, 1),
            (4, 6, 7, 5),
            (6, 2, 3, 7),
            (2, 0, 1, 3),
        )
        for t in quad(*(points[i] for i in face))
    )


def run():
    route = ((-3000, 0, 0), (0, 0, 0), (0, -3000, 0))
    reserve = g.Reservation(
        "turn", "corner", (-900, 0, 0), (900, 0, 0), 900, 0, 2100, ("solid",)
    )
    results = {}
    for case in ("complete", "outside", "lifted", "inline", "void"):
        rects = (
            [(-3000, -3000, 900, 0), (-3000, 0, 0, 900)]
            if case == "void"
            else [(-3000, -3000, 900, 900)]
        )
        parts = []
        if case in ("outside", "lifted", "inline"):
            x, y = (-500, 0) if case == "inline" else (450, 450)
            z = 2500 if case == "lifted" else 0
            parts.append(
                g.Part(
                    "vendor/panel",
                    quad(
                        (x, y, z),
                        (x + 150, y, z),
                        (x + 150, y, z + 1800),
                        (x, y, z + 1800),
                    ),
                )
            )
        slabs = [block(*r, -100, 0) for r in rects]
        floor = [g.Support("corner", tuple(t for slab in slabs for t in slab[:2]))]
        row = results[case] = {}
        for width in (300, 900):
            for direction in (1, -1):
                hit = g.clearance(
                    route[::direction], g.Envelope(width, 2100, 1200, 0), parts, floor
                )
                row[f"{width} x {direction}"] = asdict(hit) if hit else None
                assert bool(hit) == (case == "inline")
        hits = g.conflicts(reserve, parts, floor, (1, 0))
        row["reservation"] = [asdict(c) for c in hits]
        assert bool(hits) == (case in ("outside", "inline"))
        for pitch in (100, 50):
            graph = SupportGraph()
            for i, mesh in enumerate(slabs):
                graph.anchor(f"slab{i}", mesh)
            square = (-900, -900, 900, 900)
            graph.add(
                "probe",
                block(*square, 0, 10),
                regions=[SupportRegion("required", square)],
                policy=SupportPolicy(sample_mm=pitch),
            )
            (result,) = graph.evaluate()["probe"]
            row[f"bearing {pitch}"] = asdict(result)
            assert result.coverage_ratio == (0.75 if case == "void" else 1)
    return results


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
