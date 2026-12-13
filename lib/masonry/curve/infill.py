"""Adjust a nominal stock bond to fit solid remnants at opening shoulders."""

from bisect import bisect_left, bisect_right
from decimal import localcontext
from fractions import Fraction
from functools import lru_cache
from itertools import pairwise

from .outline import _OutlineHole, cut_outlines
from .planner import _CONTEXT, _TICKS, _ceil, _input_ticks, _stock_ticks
from .profile import _area2, _polygon_input


def _section(opening, z):
    """Intersect a convex profile with a level line on the coordinate lattice."""
    xs = []
    for (x, y), (u, v) in pairwise(opening + opening[:1]):
        if y == z:
            xs.append(x)
        elif min(y, v) < z < max(y, v):
            xs.append(round(x + Fraction((z - y) * (u - x), v - y)))
    return (min(xs), max(xs)) if xs else ()


def _band(opening, bottom, top):
    """Return the projection, the full-height void, and the shoulder ranges."""
    if min(z for _, z in opening) >= top or max(z for _, z in opening) <= bottom:
        return None
    base = _section(opening, bottom)
    cap = _section(opening, top)
    xs = (*base, *cap, *(x for x, z in opening if bottom < z < top))
    bounds = min(xs), max(xs)
    if base and cap:
        left, right = max(base[0], cap[0]), min(base[1], cap[1])
        if left < right:
            return bounds, (left, right), ((bounds[0], left), (right, bounds[1]))
    return bounds, (), (bounds,)


def _thin_ligaments(opening, bottom, top):
    floor = min(z for _, z in opening)
    crown = max(z for _, z in opening)
    height = top - bottom
    for edge, near, far in ((floor, bottom, top), (crown, top, bottom)):
        depth = abs(edge - near)
        if not bottom < edge < top or 3 * depth >= height:
            continue
        face = _section(opening, edge)
        opposite = _section(opening, far)
        if face and opposite:
            yield max(face[0], opposite[0]), min(face[1], opposite[1])


def _station_spans(intervals, minimum, pitch):
    runs = []
    for i, interval in enumerate(intervals, 1):
        try:
            left, right = interval
        except (TypeError, ValueError) as exc:
            raise ValueError(f"course interval {i} needs two stations in mm") from exc
        a = _input_ticks(left, f"course interval {i} start")
        b = _input_ticks(right, f"course interval {i} end")
        if not minimum <= b - a <= pitch:
            raise ValueError(f"course interval [{a / _TICKS:g}, {b / _TICKS:g}] mm does not fit "
                             f"{minimum / _TICKS:g}–{pitch / _TICKS:g} mm stock")
        if not runs or a > runs[-1][-1]:
            runs.append([a, b])
        elif a == runs[-1][-1]:
            runs[-1].append(b)
        else:
            raise ValueError(f"course interval {i} overlaps its predecessor or is out of order")
    return runs


def _neighborhoods(stations, shoulders, pad):
    """Keep at least one adjustable course joint outside each affected shoulder."""
    ranges = []
    for a, b in shoulders:
        if a >= stations[-1] or b <= stations[0]:
            continue
        first = max(0, bisect_left(stations, a) - 1 - pad)
        last = min(len(stations) - 1, bisect_right(stations, b) + pad)
        if ranges and first <= ranges[-1][1]:
            ranges[-1] = ranges[-1][0], max(last, ranges[-1][1])
        else:
            ranges.append((first, last))
    return ranges


def _separation(station, joints):
    i = bisect_left(joints, station)
    nearest = joints[max(0, i - 1):i + 1]
    return min((abs(station - other) for other in nearest), default=float("inf"))


def _stations(original, features, lower, step, pitch, minimum, joint, stagger):
    start, end = original[0], original[-1]
    choices = set(original)
    choices.update(range(start + step, end, step))
    local = features[bisect_left(features, start - pitch):bisect_right(features, end + pitch)]
    for x in (start, end, *local):
        for offset in (0, joint // 2, minimum // 2, minimum, pitch):
            choices.update((x - offset, x + offset))
    for x in lower[bisect_left(lower, start):bisect_right(lower, end)]:
        choices.update((x - stagger, x + stagger))
    return sorted(x for x in choices if start <= x <= end)


def _fit(original, features, lower, usable, visible, pitch, minimum, joint):
    """Solve a local bond as a shortest path across candidate joint stations."""
    stagger = max(joint, min(pitch // 6, minimum // 2), 1)
    overlap = max(joint, 1)
    clashes = sum(
        visible(x) and _separation(x, lower) < overlap for x in original[1:-1]
    )
    intact = all(usable(a, b) for a, b in pairwise(original))
    if intact and (clashes == 0 or pitch == minimum):
        return original, clashes
    if pitch == minimum:
        return None

    fallback = None
    span = original[-1] - original[0]
    for divisions in (16, 48, 144):
        # Keep the sampling dense on local repairs and bound the grid for large runs.
        step = max(1, pitch // divisions, _ceil(span, 4096))
        points = _stations(
            original, features, lower, step, pitch, minimum, joint, stagger
        )
        scores = {points[0]: (0, 0, 0, 0)}
        previous = {}
        for i, b in enumerate(points[1:], 1):
            first = bisect_left(points, b - pitch, 0, i)
            last = bisect_right(points, b - minimum, first, i)
            choices = sorted((scores[a], a) for a in points[first:last] if a in scores)
            for score, a in choices:
                if not usable(a, b):
                    continue
                separation = _separation(b, lower) if b != points[-1] and visible(b) else float("inf")
                drift = _separation(b, original)
                scores[b] = (
                    score[0] + (separation < overlap),
                    score[1] + max(0, stagger - separation),
                    score[2] + (drift != 0),
                    score[3] + drift,
                )
                previous[b] = a
                break
        if points[-1] in previous:
            bond = [points[-1]]
            while bond[-1] in previous:
                bond.append(previous[bond[-1]])
            candidate = tuple(reversed(bond))
            score = scores[points[-1]]
            if score[0] == 0:
                return candidate, 0
            if fallback is None or score < fallback[0]:
                fallback = score, candidate
    if fallback is not None:
        score, candidate = fallback
        return candidate, score[0]
    return None


def fit_opening_course(
    intervals_mm, bottom_mm, top_mm, openings_mm, *, stock, lower_joints_mm=(), joint_mm=0
) -> tuple[tuple[float, float], ...]:
    """Refit stock locally where convex CCW openings cross a level course.

    Return nominal intervals including stock wholly removed by a cut. Gaps in
    the starting bond are fixed run boundaries. The course heights are the
    actual cut heights. Half of the total `joint_mm` is inset at each stock end
    when measuring the cut. A connected remnant needs at least half a minimum
    inset stock's face area and one third of the course height.

    The local search prefers solid joints separated from those below, and uses
    the best sound fit it finds if stock limits leave an aligned joint.
    """
    with localcontext(_CONTEXT):
        pitch, minimum = _stock_ticks(stock)
        joint = _input_ticks(joint_mm, "joint_mm")
        bottom = _input_ticks(bottom_mm, "course bottom")
        top = _input_ticks(top_mm, "course top")
        runs = _station_spans(intervals_mm, minimum, pitch)
        lower = sorted({_input_ticks(x, "lower joint") for x in lower_joints_mm})
    if not 0 <= joint < minimum:
        raise ValueError("joint_mm must be nonnegative and smaller than the minimum stock cut")
    if bottom >= top:
        raise ValueError("opening course needs a top above its bottom")
    profiles = []
    shoulders = []
    ligaments = []
    for i, polygon in enumerate(openings_mm, 1):
        opening = _polygon_input(polygon, f"opening {i}")
        band = _band(opening, bottom, top)
        if band is not None:
            bounds, full, edges = band
            ligaments.extend((len(profiles), a, b) for a, b in _thin_ligaments(opening, bottom, top))
            profiles.append((bounds, full, tuple((x / _TICKS, z / _TICKS) for x, z in opening)))
            shoulders.extend(edges)
    shoulders.sort()
    features = sorted({x for edge in shoulders for x in edge})
    height = top - bottom
    min_area2 = (minimum - joint) * height

    def visible(station):
        return not any(full and full[0] <= station <= full[1] for _, full, _ in profiles)

    @lru_cache(maxsize=16384)
    def usable(a, b):
        left = round(Fraction(2 * a + joint, 2)) if joint else a
        right = round(Fraction(2 * b - joint, 2)) if joint else b
        if left >= right:
            return False
        polygons = []
        for (lo, hi), full, polygon in profiles:
            if left < hi and lo < right:
                if full and full[0] <= left and right <= full[1]:
                    return True
                polygons.append(polygon)
        if not polygons:
            return True
        rectangle = (
            (left / _TICKS, bottom / _TICKS),
            (right / _TICKS, bottom / _TICKS),
            (right / _TICKS, top / _TICKS),
            (left / _TICKS, top / _TICKS),
        )
        try:
            outlines = cut_outlines(rectangle, polygons)
        except _OutlineHole:
            return False
        for contour in outlines:
            points = tuple((round(x * _TICKS), round(z * _TICKS)) for x, z in contour)
            zs = [z for _, z in points]
            if _area2(points) < min_area2 or 3 * (max(zs) - min(zs)) < height:
                return False
        return True

    result = []
    for run in runs:
        for source, a, b in ligaments:
            left, right = max(a, run[0]), min(b, run[-1])
            # An interval wider than two pitches must contain a whole stock slot.
            if right - left > 2 * pitch and not any(
                i != source and lo < right and left < hi
                for i, ((lo, hi), _, _) in enumerate(profiles)
            ):
                raise ValueError(
                    f"opening course span [{left / _TICKS:g}, {right / _TICKS:g}] mm at "
                    f"{bottom / _TICKS:g}–{top / _TICKS:g} mm leaves an unavoidable thin remnant; "
                    "align the course edge with the opening floor or lintel"
                )
        best = None
        for pad in ((1,) if pitch == minimum else (1, 2, 4)):
            stopped = 0
            replacement = []
            clashes = 0
            for first, last in _neighborhoods(run, shoulders, pad):
                replacement.extend(run[stopped:first])
                original = run[first:last + 1]
                fitted = _fit(original, features, lower, usable, visible, pitch, minimum, joint)
                if fitted is None:
                    break
                bond, alignments = fitted
                replacement.extend(bond[:-1])
                clashes += alignments
                stopped = last
            else:
                replacement.extend(run[stopped:])
                if best is None or clashes < best[0]:
                    best = clashes, replacement
                if clashes == 0:
                    break
        if best is None:
            raise ValueError(
                f"opening course span [{original[0] / _TICKS:g}, {original[-1] / _TICKS:g}] mm at "
                f"{bottom / _TICKS:g}–{top / _TICKS:g} mm cannot fit sound remnants with "
                f"{minimum / _TICKS:g}–{pitch / _TICKS:g} mm stock "
                f"and a {joint / _TICKS:g} mm joint; "
                "change the opening, adjust the course, or allow different stock lengths"
            )
        result.extend((a / _TICKS, b / _TICKS) for a, b in pairwise(best[1]))
    return tuple(result)
