"""Check the five longitudinal strips of each local road_section (spec/authority.md 10).

The kind owns cut and fill. This worker checks what a walker gets after every
terrain write and cut, including work by other features. XY is in millimetres,
heights and reported positions in metres, grades in metres per metre.
"""

import math
from itertools import islice


ATTRS = ("z0", "z1", "width", "shoulder", "camber", "max_grade")
EXPLAIN = {
    "section": "Give the section a path, finite elevations and a positive width. "
               "Camber, shoulder width and grade limit must be nonnegative. "
               "The shoulder must end within 13 metres of the centre.",
    "support": "The finished terrain is missing under a required section sample. "
               "Move the section inside the terrain and away from cuts.",
    "profile": "The finished terrain differs from the requested section by more than 1 mm. "
               "Separate conflicting strips or align the heights at their meeting.",
    "grade": "The anchors or the finished terrain exceed the section grade. "
             "Check the anchors and later writes, or lengthen the section.",
    "checked": "Local sections and delivered terrain samples checked across five strips.",
}


def stations(path, attrs, spacing, lengths):
    """One normal per segment end. Both sides of a corner must hold."""
    total = sum(lengths)
    start = 0.0
    half = attrs["width"] / 2
    edge = half + attrs["shoulder"]
    strips = (("centre", 0.0), ("left_edge", half), ("right_edge", -half),
              ("left_shoulder", edge), ("right_shoulder", -edge))
    for segment, (a, b, length) in enumerate(zip(path, path[1:], lengths), 1):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.ceil(length / spacing)
        for i in range(n + 1):
            t = (start + i * length / n) / total
            z = attrs["z0"] + t * (attrs["z1"] - attrs["z0"])
            for strip, offset in strips:
                x = round(a[0] + i * dx / n - 1000 * offset * dy / length)
                y = round(a[1] + i * dy / n + 1000 * offset * dx / length)
                yield segment, strip, (x, y), z - attrs["camber"] * abs(offset)
        start += length


def inspect(step, path, attrs):
    """Largest miss per check. Ties keep the first station in travel order."""
    lengths = [math.dist(a, b) for a, b in zip(path, path[1:])]
    rows = stations(path, attrs, int(step.grid["resolution_mm"]), lengths)
    worst, previous = {}, {}
    count = 0
    x0, y0, x1, y1 = step.grid["extent_mm"]
    limit = attrs["max_grade"]
    design = abs(attrs["z1"] - attrs["z0"]) / (sum(lengths) / 1000)
    if design > limit:
        data = dict(segment=1, strip="centre", source="anchors", grade=design, max_grade=limit)
        worst["grade"] = design, path[0], data

    def record(code, amount, **details):
        if code not in worst or amount > worst[code][0]:
            data = dict(segment=segment, strip=strip, **details)
            worst[code] = amount, point, data

    while batch := list(islice(rows, 4096)):
        # Never pass a point outside the world's i32 lattice to the wire.
        inside = [p for _, _, p, _ in batch if x0 <= p[0] <= x1 and y0 <= p[1] <= y1]
        samples = iter(())
        if inside:
            terrain = step.terrain_at([p[0] for p in inside], [p[1] for p in inside])
            samples = iter(zip(terrain["inside"], terrain["z"]))
        for segment, strip, point, expected in batch:
            count += 1
            key = (segment, strip)
            x, y = point
            present, value = next(samples) if x0 <= x <= x1 and y0 <= y <= y1 else (False, None)
            if not present:
                record("support", 1)
                previous.pop(key, None)
                continue
            z = float(value)
            error = abs(z - expected)
            if error > 0.001:
                record("profile", error, expected_m=round(expected, 6), actual_m=round(z, 6))
            if key in previous:
                last, height = previous[key]
                run = math.dist(point, last) / 1000
                rise = abs(z - height)
                if run and rise > limit * run + 0.001:
                    record("grade", rise / run, source="terrain", grade=round(rise / run, 6), max_grade=limit)
            previous[key] = point, z
    return count, worst


def lint(step):
    features = step.features("kind:road_section", columns=ATTRS)
    sections = samples = 0
    for i, name in enumerate(features.names):
        if "." in name:  # imported sections are checked in their own world
            continue
        subject = "feature." + name
        a = features.attrs(i, ATTRS)
        path = features.points(i).tolist()
        valid = all(type(a.get(k)) in (int, float) and math.isfinite(a[k]) for k in ATTRS)
        if (int(features["geometry"][i]) != 1 or len(path) < 2 or not valid
                or a["width"] <= 0 or min(a["camber"], a["shoulder"], a["max_grade"]) < 0
                or a["width"] / 2 + a["shoulder"] > 13):
            step.error("section", subject, f"invalid section {name}", EXPLAIN["section"],
                       explain=EXPLAIN["section"])
            continue
        count, errors = inspect(step, path, a)
        for code, (_, point, data) in errors.items():
            step.error(code, subject, f"{name} fails {code} at {data['strip']} on segment {data['segment']}",
                       EXPLAIN[code], position=[p / 1000 for p in point], data=data, explain=EXPLAIN[code])
        sections += 1
        samples += count
    step.info("checked", "step." + step.id, f"checked {sections} sections at {samples} samples",
              "none needed", data={"sections": sections, "strips": 5, "samples": samples},
              explain=EXPLAIN["checked"])
