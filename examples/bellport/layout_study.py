"""Replay two Bellport edits with three layout strategies and identical part emitters."""

import hashlib
import json
import sys
from pathlib import Path
from statistics import median
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).parent / "steps"))
import itertools

from architecture import bourse, cloth, counters, lease
from kit import Scene

# One author-entered station per moving pier. Store the crossing once.
DIRECT = {
    20000: (-10000, -6000, 5700, 10000),
    26000: (-13000, -7500, 7200, 13000),
    18000: (-9000, -5500, 5200, 9000),
    22000: (-11000, -6500, 6200, 11000),
}
KEYS = ("linen", "silk", "crossing", "sacks", "canvas")


def explicit(width, split):
    a, b, c, d = DIRECT[width]
    marks = (a, b, -1800, 1800, c, d)
    return dict(zip(KEYS, itertools.pairwise(marks))), (
        {"tea": (0, 3300), "ink": (3300, 7000)} if split else {"ink": (0, 7000)}
    )


def local(width, split):
    return cloth(width), lease(split)


def intervals(start, end, pieces):
    """Comparative implementation only. Share spare millimetres in equal whole units."""
    free = end - start - sum(length for _, length, _ in pieces)
    count = sum(flex for _, _, flex in pieces)
    if free < 0 or free and not count or count and free % count:
        raise ValueError("Choose a run that divides into whole increments")
    result = {}
    for key, length, flex in pieces:
        if not key or key in result or length <= 0:
            raise ValueError(f"Check interval {key!r}")
        stop = start + length + (free // count if flex else 0)
        result[key] = (start, stop)
        start = stop
    return result


def general(width, split):
    lengths = [
        ("linen", 3000, True),
        ("silk", 3200, True),
        ("crossing", 3600, False),
        ("sacks", 2900, True),
        ("canvas", 3300, True),
    ]
    leases = [("ink", 3700, True)]
    if split:
        leases.insert(0, ("tea", 3300, False))
    return intervals(-width // 2, width // 2, lengths), intervals(0, 7000, leases)


def build(layout):
    market, shops = layout
    s = Scene()
    bourse(s.at("bourse", 51, 32.3, 2), market, False)
    counters(s.at("plots#spice_1/shops", 43, 16, 2), shops)
    return s.groups, s.signs, s.lamps, {v: k for k, v in s.profiles.items()}


def verify(layout, width, split):
    market, shops = layout
    if list(market) != list(KEYS) or market["crossing"] != (-1800, 1800):
        raise ValueError("Recheck crossing")
    for run, start, end in ((market, -width // 2, width // 2), (shops, 0, 7000)):
        for name, (a, b) in run.items():
            if a != start or b <= a:
                raise ValueError(f"Recheck {name} start and span")
            start = b
        if start != end:
            raise ValueError("Recheck final station")
    if list(shops) != (["tea", "ink"] if split else ["ink"]):
        raise ValueError("Wrong lease")
    return build(layout)


def bench():
    # State, number of changed coordinate/parameter sites from base.
    # The interface of each alternative counts as written in this file.
    results = {}
    for name, width, split in (
        ("base", 20000, False),
        ("wider", 26000, False),
        ("short", 18000, False),
        ("long", 22000, False),
        ("insert", 20000, True),
    ):
        reference = verify(explicit(width, split), width, split)
        result = {}
        for solve in (explicit, local, general):
            solve_times = []
            emit_times = []
            for _ in range(9):
                start = perf_counter_ns()
                for _ in range(300):
                    layout = solve(width, split)
                ready = perf_counter_ns()
                parts = verify(layout, width, split)
                end = perf_counter_ns()
                if parts != reference or layout != explicit(width, split):
                    raise ValueError("Divergent joints or output")
                solve_times.append((ready - start) / 300)
                emit_times.append(end - ready)
            if verify(solve(20000, False), 20000, False) != build(
                explicit(20000, False)
            ):
                raise ValueError("Failed to restore original")
            result[solve.__name__] = {
                "layout_ns": round(median(solve_times)),
                "emit_and_check_us": round(median(emit_times) / 1000, 2),
                "restored": True,
            }
        payload = json.dumps(reference, sort_keys=True, separators=(",", ":")).encode()
        results[name] = {
            "runs": result,
            "sha256": hashlib.sha256(payload).hexdigest(),
            "rows": sum(map(len, reference[0].values())),
        }
    # Controlled omissions, kept separate from observed mistakes during development.
    failures = []
    for key in ("linen", "crossing"):
        trial = explicit(26000, False)
        trial[0][key] = (-10000, -6000) if key == "linen" else (-1700, 1900)
        try:
            verify(trial, 26000, False)
        except ValueError as e:
            failures.append(str(e))
    if len(failures) != 2:
        raise ValueError("Missed a layout error")
    results["injected_faults"] = failures
    return results


if __name__ == "__main__":
    print(json.dumps(bench(), indent=2))
