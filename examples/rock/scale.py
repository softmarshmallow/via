"""Validate a kilometre-scale rock survey and a mixed-resolution local seam."""

import argparse
from collections import Counter
import json
from time import perf_counter

from land.rock import RockStation, RouteExclusion, plan_rock
from land.rock_surface import RockSurfaceOptions, build_rock_surface

WORLD_X = 6_800_000_000
WORLD_Y = -1_103_000_000
SPACING = 100_000
STATION_COUNT = 49
SEAM_STEP = 650


class Ground:
    def __init__(self):
        self.batches = 0
        self.samples = 0
        self.min_x = None
        self.max_x = None

    def __call__(self, points):
        if points:
            low = min(x for x, _ in points)
            high = max(x for x, _ in points)
            self.min_x = low if self.min_x is None else min(low, self.min_x)
            self.max_x = high if self.max_x is None else max(high, self.max_x)
        self.batches += 1
        self.samples += len(points)
        return tuple(14_000 + (x - WORLD_X) // 250 + (y - WORLD_Y) // 70 for x, y in points)

    def stats(self):
        return {"batches": self.batches, "samples": self.samples, "x_bounds_mm": (self.min_x, self.max_x)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def survey():
    stations = tuple(
        RockStation(f"crest_{i:02}", (WORLD_X + i * SPACING, WORLD_Y + (i % 9 - 4) ** 2 * 180),
                    5600 + i % 7 * 560, 6600 + i % 5 * 850, 6400 + i % 4 * 720)
        for i in range(STATION_COUNT)
    )
    route = RouteExclusion("parallel_track",
                           tuple((x, y - 8900) for x, y in (s.crest_mm for s in stations)), 700)
    height = Ground()
    start = perf_counter()
    plan = plan_rock(stations, height, seed=17, dip_permille=135, routes=(route,), min_side_mm=2100)
    elapsed = perf_counter() - start
    require(plan.passed and plan.contact.passed, f"Survey refused: {plan.diagnostics}")
    trims = sum(row.code == "route_trimmed" for row in plan.diagnostics)
    require(trims > 0, "The parallel route should measurably trim the face side.")
    require(len(plan.sections) == STATION_COUNT, "The survey should retain the entire crest.")
    surveyed = {column.xy_mm for station in plan.sections for column in station.columns}
    surveyed.update(point.xy_mm for zone in plan.contact.bearing for point in zone.samples)
    require(height.samples == len(surveyed), "Survey ground batch totals differ from its distinct probes.")
    return plan, {
        "seconds": elapsed, "ground": height.stats(), "stations": len(plan.sections),
        "route_trims": trims, "crest_x_length_mm": stations[-1].crest_mm[0] - stations[0].crest_mm[0],
    }


def seam(shell, x):
    positions = {point: value for point, value in zip(shell.vertices, shell.vertex_strata)
                 if point[0] == x}
    edges = set()
    for face in shell.faces:
        for a, b in zip(face.indices, (*face.indices[1:], face.indices[0])):
            first, second = shell.vertices[a], shell.vertices[b]
            if first[0] == second[0] == x:
                edges.add(tuple(sorted((first, second))))
    return positions, edges


def rebuild(plan, index, step, bedding_continuity):
    left, right = plan.sections[index:index + 2]
    section_id = left.name, right.name
    height = Ground()
    options = RockSurfaceOptions(seed=17, sample_step_mm=step, seam_step_mm=SEAM_STEP,
                                 bedding_continuity_permille=bedding_continuity)
    start = perf_counter()
    shell = build_rock_surface(plan, heights=height, options=options, section_ids=(section_id,))
    elapsed = perf_counter() - start
    require(shell.passed, f"{section_id} rebuild refused: {shell.diagnostics}")
    require(tuple(section.id for section in shell.sections) == (section_id,), "Unexpected span output.")
    crest, next_crest = left.columns[2], right.columns[2]
    require(height.samples > 0 and crest.xy_mm[0] <= height.min_x <= height.max_x <= next_crest.xy_mm[0],
            f"{section_id} queried ground beyond its two station planes.")
    sampled = {point[:2] for point in shell.vertices}
    sampled.update(point.xy_mm for point in plan.contact.bearing[index].samples)
    require(height.samples == len(sampled), f"{section_id} ground batch totals differ from its distinct probes.")
    triangles = Counter(face.kind for face in shell.faces)
    require(triangles["top"] == triangles["bottom"] > 0 and triangles["side"] > 0
            and sum(triangles.values()) == len(shell.sections[0].face_indices),
            f"{section_id} has inconsistent counts for its top, underside or side triangles.")
    origin = shell.sections[0].origin_mm
    require(origin == (*crest.xy_mm, crest.layer_bounds_mm[-1]), f"{section_id} origin differs from its crest.")
    relative = tuple(tuple(value - base for value, base in zip(point, origin)) for point in shell.vertices)
    require(all(0 <= x <= SPACING and abs(y) < SPACING and abs(z) < SPACING
                for x, y, z in relative), f"{section_id} coordinates are outside its local extent.")
    return shell, {
        "seconds": elapsed, "section": section_id, "interior_step_mm": step, "ground": height.stats(),
        "origin_mm": origin, "vertices": len(shell.vertices),
        "triangles": dict(sorted(triangles.items())),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bedding-continuity", type=int, default=0, metavar="PERMILLE")
    args = parser.parse_args()
    try:
        plan, full = survey()
        middle = len(plan.sections) // 2
        (west, west_report), (east, east_report) = (
            rebuild(plan, middle - 1, 420, args.bedding_continuity),
            rebuild(plan, middle, 1100, args.bedding_continuity),
        )
        x = plan.sections[middle].columns[2].xy_mm[0]
        west_seam, west_edges = seam(west, x)
        east_seam, east_edges = seam(east, x)
        require(len(west_seam) >= 20 and west_edges, "The shared edge should contain a sampled cross section.")
        require(west_seam == east_seam, "Shared edge carries different positions or strata.")
        require(west_edges == east_edges, "The independently rebuilt shared edges have different topology.")
        require(len(west.faces) > len(east.faces), "The finer local rebuild should emit more triangles.")
        print(json.dumps({
            "full_survey": full,
            "local_generation": [west_report, east_report],
            "seam": {"step_mm": SEAM_STEP, "shared_vertices": len(west_seam),
                     "shared_edges": len(west_edges), "x_mm": x,
                     "bedding_continuity_permille": args.bedding_continuity},
        }, indent=2))
    except ValueError as error:
        raise SystemExit(f"rock scale: {error}") from error


if __name__ == "__main__":
    main()
