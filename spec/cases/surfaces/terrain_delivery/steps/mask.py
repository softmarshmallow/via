import json
from pathlib import Path


def export(step):
    (Path(step.out.folder) / "mask.json").write_text(json.dumps({"data": step.terrain_cut().tolist()}), encoding="utf-8")
    field = step.sample("height", [500, 1500], [500, 500])
    surfaces = step.surfaces_at([1500], [500])
    data = {
        "field": field["z"].tolist(),
        "surfaces": dict(zip(surfaces["surface"], surfaces["z"].tolist())),
    }
    (Path(step.out.folder) / "model.json").write_text(json.dumps({"data": data}), encoding="utf-8")
