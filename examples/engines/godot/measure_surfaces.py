"""Reproducible assembled draw workload. Run in a fresh process with the review wheel."""

import argparse
from collections import Counter
import json
import sys
import time

import via

s = via.library("review.surfaces")
skin = via.library("masonry.boundary")


def step_unit():
    # Three flush treads with different finishes and upright risers. Local coordinates in µm.
    for i, color in enumerate(("teal", "ochre", "slate")):
        x, y, z = 1200000, i * 360000, (i + 1) * 160000
        actors = skin.partition(skin.Panel("base", "stone", (0, y, x, y+360000)),
                                [skin.Panel("cap", color, (400000, y, x, y+360000))])
        for part in actors:
            for k, tri in enumerate(part.triangles_um()):
                yield f"{i}/{part.owner}/{k}", part.material, tuple((u, v, z) for u, v, _ in tri)
        a, b, c, d = (0, y, z-160000), (x, y, z-160000), (x, y, z), (0, y, z)
        yield f"{i}/rise/0", "brick", (a, b, c)
        yield f"{i}/rise/1", "brick", (a, c, d)


def assembly(count):
    unit = tuple(step_unit())
    for i in range(count):
        # Abut in rows. Turn every second row 180 degrees.
        row, col = divmod(i, 64)
        direction = 1 if row % 2 == 0 else -1
        x = (col + row % 2) * 1200000
        y = row * 2600000
        source = f"flight/{i}"
        for name, color, triangle in unit:
            points = tuple((x + direction*u, y + direction*v, h) for u, v, h in triangle)
            yield s.Face(source, name, points, batch=color, material=color)
            # Only one triangle in each selected instance gets an extra finish.
            if name == "0/cap/0" and i % 37 == 0:
                yield s.Face(source, "duplicate", points, batch=color, material=color)
            if name == "2/base/0" and i % 71 == 0:
                yield s.Face(source, "foil", tuple((a, b, c+250) for a, b, c in points), batch="gold")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modules", type=int, default=3072)
    count = parser.parse_args().modules
    if count < 1:
        parser.error("choose at least one module")
    stats = s.Stats()
    start = time.perf_counter()
    totals = Counter()
    for hit in s.overlaps(assembly(count), near_um=300, stats=stats):
        assert hit.first[0] == hit.second[0] and not hit.opposed
        if hit.reason == "coplanar":
            assert (hit.first[1], hit.second[1]) == ("0/cap/0", "duplicate")
            assert (hit.area_mm2, hit.separation_um) == (144000, 0)
        else:
            assert (hit.first[1], hit.second[1]) == ("2/base/0", "foil")
            assert (hit.area_mm2, hit.separation_um) == (72000, 250)
        totals[hit.reason] += 1
    elapsed = time.perf_counter() - start
    assert totals == {"coplanar": (count+36)//37, "near_parallel": (count+70)//71}
    assert stats.faces == 18*count + stats.findings
    peak_bytes = None
    if sys.platform in ("darwin", "linux"):
        import resource
        peak_bytes = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)
    print(json.dumps(dict(modules=count, faces=stats.faces, all_pairs=stats.faces*(stats.faces-1)//2,
                          candidates=stats.candidates, findings=totals, seconds=elapsed,
                          process_peak_bytes=peak_bytes), sort_keys=True))


if __name__ == "__main__":
    main()
