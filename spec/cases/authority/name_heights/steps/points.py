"""Read named points on the finished build using the worker projection."""

import json
from pathlib import Path


def export(step):
    rows = step.features("kind:marker", columns=["seat"], resolve_names=["seat"])
    samples = [
        [int(x), int(y), float(z), int(present)]
        for x, y, z, present in zip(rows["seat.x"], rows["seat.y"], rows["seat.z"], rows["seat.z?"])
    ]
    Path(step.out.folder, "seats.json").write_text(json.dumps(samples) + "\n", encoding="utf-8", newline="\n")
