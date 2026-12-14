"""Bounded CPU exercise for the installed review.surfaces iterator. No renderer."""

import cProfile
import hashlib
import json
import platform
import tracemalloc
from collections import Counter
from statistics import median
from time import perf_counter_ns

LIMIT = 125
RUNS = 3


def tiles(sites, copies):
    """Four faces per copy. Two heights and two complementary halves per site."""
    rows = []
    for site in range(sites):
        x = 200000 * site
        for z in (0, LIMIT):
            a, b, c, d = (x, 0, z), (x + 100000, 0, z), (x + 100000, 80000, z), (x, 80000, z)
            for i in range(copies):
                for half, tri in enumerate(((a, b, c), (a, c, d))):
                    rows.append((f"{site}/{z}/{i}", str(half), tri))
    return rows


def convert(s, rows):
    return [s.Face(*row, batch="sheet") for row in rows]


def consume(hits):
    """Stream full findings in order into a JSON Lines digest. No disk access."""
    counts = Counter()
    size = ns = 0
    digest = hashlib.sha256()
    for h in hits:
        counts[h.reason] += 1
        start = perf_counter_ns()
        line = (
            json.dumps(
                [
                    h.first,
                    h.second,
                    h.reason,
                    h.opposed,
                    h.patch_um,
                    h.area_mm2,
                    h.separation_um,
                    h.uncertainty_um,
                ],
                default=str,
                separators=(",", ":"),
            )
            + "\n"
        )
        data = line.encode()
        digest.update(data)
        size += len(data)
        ns += perf_counter_ns() - start
    return {"reasons": dict(counts), "bytes": size, "sha256": digest.hexdigest()}, ns


def drain(s, faces):
    stats = s.Stats()
    for _ in s.overlaps(faces, near_um=LIMIT, stats=stats):
        pass
    return stats


def diagnostic(s, faces):
    # Observe a separate drain of the public API. These implementation labels
    # are useful for this revision only. No private operation is called.
    p = cProfile.Profile()
    stats = p.runcall(drain, s, faces)
    entries = {
        e.code.co_qualname: e
        for e in p.getstats()
        if getattr(e.code, "co_filename", None) == s.__file__
    }
    labels = ("_Entry.__init__", "_Node.__init__", "_Node.query", "_pair")
    profile = {k: round(entries[k].totaltime * 1000, 3) for k in labels if k in entries}
    if "_pair" in entries and entries["_pair"].callcount != stats.candidates:
        raise ValueError("candidate total disagrees with profiled pair calls")
    tracemalloc.start()
    try:
        if drain(s, faces) != stats:
            raise ValueError("inconsistent drain")
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return {"profile_inclusive_ms": profile, "drain_peak_python_bytes": peak}


def run(s, sites, copies):
    # Of the 4k choose 2 bounding-box pairs, opposite halves share only an edge.
    k = copies
    want = s.Stats(4 * sites * k, sites * 4 * k * (4 * k - 1) // 2, sites * 2 * k * (2 * k - 1))
    reasons = Counter(near_parallel=sites * 2 * k * k, coplanar=sites * 2 * k * (k - 1))
    samples = []
    reference = None
    for _ in range(RUNS):
        a = perf_counter_ns()
        rows = tiles(sites, copies)
        b = perf_counter_ns()
        faces = convert(s, rows)
        c = perf_counter_ns()
        counts = drain(s, faces)
        d = perf_counter_ns()
        stats = s.Stats()
        output, sink_ns = consume(s.overlaps(faces, near_um=LIMIT, stats=stats))
        e = perf_counter_ns()
        if counts != want or stats != want or Counter(output["reasons"]) != reasons:
            raise ValueError(f"unexpected workload {stats} {output}")
        if reference is not None and output != reference:
            raise ValueError("unstable finding stream")
        reference = output
        samples.append(
            {
                "setup": b - a,
                "conversion": c - b,
                "drain": d - c,
                "stream_with_encoding": e - d,
                "encoding_inside_stream": sink_ns,
            }
        )
        del rows, faces
    medians = {k: round(median(row[k] for row in samples) / 1e6, 3) for k in samples[0]}
    return dict(
        sites=sites,
        copies=copies,
        faces=want.faces,
        candidates=want.candidates,
        findings=want.findings,
        output=reference,
        median_ms=medians,
        samples_ns=samples,
        **diagnostic(s, convert(s, tiles(sites, copies))),
    )


if __name__ == "__main__":
    import via

    surface = via.library("review.surfaces")
    print(
        json.dumps(
            {
                "python": platform.python_version(),
                "system": platform.system(),
                "machine": platform.machine(),
                "near_um": LIMIT,
                "runs": RUNS,
                "sparse": run(surface, 512, 1),
                "dense": run(surface, 64, 8),
            },
            indent=2,
            sort_keys=True,
        )
    )
