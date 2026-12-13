import json
from pathlib import Path


def export(step):
    x = [500, 750, 250, 1500, 1000, 1000, 4000, 4001, -1]
    y = [500, 250, 750, 500, 500, 0, 3000, 3000, 0]
    got = step.terrain_at(x, y)
    data = {key: got[key].tolist() for key in ("inside", "z")}
    (Path(step.out.folder) / "points.json").write_text(json.dumps({"data": data}), encoding="utf-8")
