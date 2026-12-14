"""Inspect one displayed Godot draw readback from --views DIR --surface-dump."""

import argparse
import json
import struct
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import monotonic

import numpy as np
import via

s = via.library("review.surfaces")


def sample(hits, faces):
    """Two eyes per subject. Only the supplied architectural triangles block a ray."""
    points = np.array([f.vertices_um for f in faces], dtype=np.int64)
    lo, hi = points.min(axis=1), points.max(axis=1)
    result = []
    for prefix, eyes in (
        ("plots#spice", ((39.2, 12.05, 3.62), (45.64, 12.36, 3.62))),
        ("plots#copper", ((26.3, 42, 3.62), (23, 41, 16))),
        ("abbey/", ((-13, 98.2, 11.62), (-2, 88, 17.3))),
        ("bourse/", ((43, 27.4, 3.62), (49.96, 29, 3.62))),
        ("salt/", ((-41.7, -18.3, 3.62), (-34.1, -36, 3.68))),
    ):
        chosen = set()
        for pair in hits:
            if not pair.first[0].startswith(prefix):
                continue
            owners = (pair.first[0], pair.second[0])
            if owners in chosen:
                continue
            chosen.add(owners)
            for eye in eyes:
                start = tuple(round(v * 1e6) for v in eye)
                # Conservative box of the segment to any point on the patch.
                patch = np.asarray(pair.patch_um, dtype=float)
                lower = np.minimum(start, np.floor(patch.min(axis=0)) - 1)
                upper = np.maximum(start, np.ceil(patch.max(axis=0)) + 1)
                keep = np.flatnonzero(((lo <= upper) & (hi >= lower)).all(axis=1))
                ray = s.exposure(pair, start, (faces[i] for i in keep))
                result.append(
                    {
                        "pair": (pair.first, pair.second),
                        "eye_m": eye,
                        "area_mm2": str(pair.area_mm2),
                        "blocker": ray.blocker,
                    }
                )
            if len(chosen) == 3:
                break
    return result


def inspect(folder):
    raw = (folder / "draw.bin").read_bytes()
    owners = set()
    slots = set()
    counts = Counter()
    batches = {}
    offset = 0
    start = monotonic()
    faces = []
    while offset < len(raw):
        (length,) = struct.unpack_from("<I", raw, offset)
        offset += 4
        owner = raw[offset : offset + length].decode()
        offset += length
        batch, slot, size = struct.unpack_from("<III", raw, offset)
        offset += 12
        pos = offset
        if size % 3 or not size or owner in owners or (batch, slot) in slots:
            raise ValueError(f"Check native face association at {owner}")
        owners.add(owner)
        slots.add((batch, slot))
        batches[owner] = batch
        offset += 12 * size
        vertices = np.frombuffer(raw, dtype="<f4", count=size * 3, offset=pos).reshape(
            -1, 3
        )
        coords = vertices[:, [0, 2, 1]].astype(float) * [1e6, -1e6, 1e6]
        if not np.isfinite(coords).all():
            raise ValueError(owner)
        # One µm bounds the last conversion from float32 readback only.
        for i, t in enumerate(
            np.rint(coords).astype("int64").reshape(-1, 3, 3).tolist()
        ):
            try:
                faces.append(
                    s.Face(
                        owner,
                        str(i),
                        tuple(map(tuple, t)),
                        batch=str(batch),
                        uncertainty_um=1,
                    )
                )
            except ValueError as e:
                if "zero area" not in str(e):
                    raise
                counts["degenerate_or_lost"] += 1
    if offset != len(raw) or not faces:
        raise ValueError("Incomplete draw records")
    stats = s.Stats()
    print(len(faces), "triangles", len(owners), "members", flush=True)
    cooriented = []
    with (folder / "pairs.jsonl").open("w") as out:
        for h in s.overlaps(faces, stats=stats):
            if not h.opposed:
                cooriented.append(h)
            same = batches[h.first[0]] == batches[h.second[0]]
            counts["opposed" if h.opposed else "cooriented"] += 1
            counts["within_batch" if same else "across_batches"] += 1
            if h.separation_um == 0:
                counts["nominal_zero"] += 1
            out.write(
                json.dumps(
                    {
                        "a": h.first,
                        "b": h.second,
                        "area_mm2": str(h.area_mm2),
                        "opposed": h.opposed,
                        "separation_um": str(h.separation_um),
                        "reason": h.reason,
                        "witness_um": h.patch_um[0],
                        "same_batch": same,
                    },
                    default=str,
                )
                + "\n"
            )
    cooriented.sort(key=lambda h: h.area_mm2, reverse=True)
    samples = sample(cooriented, faces)
    (folder / "rays.json").write_text(json.dumps(samples, indent=2) + "\n")
    result = {
        "sample_rays": len(samples),
        "blocked_samples": sum(r["blocker"] is not None for r in samples),
        "records_sha256": sha256(raw).hexdigest(),
        "members": len(owners),
        "seconds": round(monotonic() - start, 3),
        "faces": stats.faces,
        "candidates": stats.candidates,
        "pairs": stats.findings,
        "counts": dict(counts),
    }
    print(result)
    (folder / "draw-summary.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    inspect(parser.parse_args().folder)
