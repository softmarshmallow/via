"""Read actual placements from the Via build before resolving the town's pieces."""

import json
from pathlib import Path


def export(step):
    columns = step.instances("*")
    positions = {
        name: [
            int(columns["x"][i]) / 1000,
            int(columns["y"][i]) / 1000,
            round(float(columns["z"][i]), 5),
            int(columns["face"][i]) / 1000,
        ]
        for i, name in enumerate(columns["name"])
    }
    features = step.features("*")
    paths = {
        key: (features.points(i) / 1000).tolist()
        for i, key in enumerate(features.names)
    }
    data = {"positions": positions, "paths": paths, "params": step.params}
    try:
        build(data, step)
    except ValueError as error:
        step.error(
            "assembly",
            f"step.{step.id}",
            str(error),
            "Check the named member, lease width and fitted seats in the building step.",
            explain="The assembly must fit before the site can be selected.",
        )
        return
    Path(step.out.folder, "town.json").write_text(
        json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False),
        encoding="utf-8",
    )


def build(data, step):
    import architecture
    import descent

    plan = data['descent'] = descent.blueprint(data['params'])
    from fronts import house
    from kit import Scene
    from palace import court, gate, hall, square
    from plots import lots
    import saffron

    s = Scene()
    s.params = data["params"]
    data["footprints"] = []
    passage = None
    if s.params.get("passage"):
        passage = data["passage"] = saffron.plan(data["positions"], s.params)
        saffron.district(s, passage, s.params)
        x, y, _ = (v / 1000 for v in passage["tea"])
        data["footprints"].append([[x-3.5,y],[x+3.5,y],[x+3.5,y+3.6],[x-3.5,y+3.6]])
    for name, _, _, _, w, d, use, left, right in lots():
        key = "plots#" + name
        f = s.at(key, *data["positions"][key])
        if passage and key == saffron.SHOP:
            d = (passage["rear"] - passage["shop"][1]) / 1000
        data["footprints"].append(
            [
                f.world((a, b, 0))[:2]
                for a, b in ((-w / 2, 0), (w / 2, 0), (w / 2, d), (-w / 2, d))
            ]
        )
        if passage and key in (saffron.GATE, saffron.SHOP):
            continue
        variant = sum((i + 3) * ord(ch) for i, ch in enumerate(name))
        if name == "copper_1":
            architecture.dwelling(
                f, s.params["levels"], s.params["oriel"], s.params["damage"]
            )
            continue
        house(f, w, d, use, left, right, variant, s.params)
    for a, b, c, d in [
        (-16, 39, 6, 48),
        (6, 33, 12, 48),
        (16, 26, 23, 32),
        (-12, 0, 8, 9),
        (17, 0, 25, 9),
        (-20, 114, -8, 132),
        (-19.562, 132, -15.478, 136.162),
        (82, -13, 100, 15),
        (-109, 0, -92, 8),
        (-109, 8, -103, 19),
    ]:
        data["footprints"].append([[a, b], [c, b], [c, d], [a, d]])
    run = architecture.cloth(s.params["exchange_mm"])
    architecture.bourse(s.at("bourse", 51, 32.3, 2), run, s.params["closed"])
    from salt import store

    store(s, step)
    for key, (left, right) in run.items():
        if key != "crossing":
            a, b = 51 + left / 1000, 51 + right / 1000
            data["footprints"].append([[a, 32.3], [b, 32.3], [b, 35], [a, 35]])
    data["footprints"].append([[-50, -26], [-42, -26], [-42, -32], [-50, -32]])
    gate(s)
    hall(s)
    square(s)
    court(s, plan)
    descent.fixtures(s, plan, s.params)
    from harbour import port

    port(s, data["positions"])
    from upland import upland

    upland(s, data["positions"])
    from street import street

    street(s, step)
    from trade import details

    details(s)
    data.update(
        groups=s.groups,
        signs=s.signs,
        lamps=s.lamps,
        profiles={key: list(shape) for shape, key in s.profiles.items()},
    )
