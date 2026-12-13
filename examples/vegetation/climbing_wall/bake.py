"""Bake a planted wall, its folded return and two support removal controls."""

import argparse
import hashlib
import random
import sys
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2] / "lib"), str(HERE.parent)]

import demo
from mesh import UP, Mesh, shade, stone
from vegetation.appearance.ivy import (
    LEAF_FINISHES,
    STAGES,
    dress,
    leaf_color,  # noqa: F401 - historical example import
    resolve_finish,
)
from vegetation.growth import Box, Face
from vegetation.growth.climbing import cling

VARIANTS = ("flat", "corner", "window", "moved", "removed")
RECIPE = {"seed": 1, "length": 3.5, "radius": 0.018, "free_tip": 0.12}
ROOT = ("front", (1.14, 0.02))
X, Y = (1, 0, 0), (0, 1, 0)
HALF, HEIGHT, DEPTH = 1.6, 3.2, 0.22


def support(variant):
    """The same rectangular courses supply the attachment planes and the stone."""
    faces, solids = [], []
    blockers = [Box("ground", (-4, -4, -1), (4, 4, 0))]

    def panel(name, x0, x1, z0=0, z1=HEIGHT, y=0):
        faces.append(Face(name, (x0, y, z0), X, UP, (x1 - x0, z1 - z0)))
        solids.append(Box(name, (x0, y, z0), (x1, y + DEPTH, z1)))

    if variant in ("window", "moved"):
        a = 0.55 if variant == "window" else -0.25
        b = a + 0.9
        panel("front", -HALF, HALF, 0, 0.8)
        panel("left", -HALF, a, 0.8, 2.4)
        panel("right", b, HALF, 0.8, 2.4)
        panel("lintel", -HALF, HALF, 2.4, HEIGHT)
        blockers.append(Box("opening", (a, -0.3, 0.8), (b, DEPTH, 2.4)))
    else:
        panel("front", -HALF, 0)
        if variant == "corner":
            faces.append(Face("return", (0, 0, 0), Y, UP, (HALF, HEIGHT)))
            # The first stone course fills the inside corner once.
            solids.append(Box("return", (-DEPTH, DEPTH, 0), (0, HALF, HEIGHT)))
        elif variant == "removed":
            panel("plate", 0.07, HALF, y=0.14)
        elif variant == "flat":
            panel("return", 0, HALF)
        else:
            raise ValueError(variant)
    return faces, solids, blockers


def masonry(solids):
    mesh = Mesh()
    mesh.feature = "limestone"
    for box in solids:
        x, y, z = box.low
        xx, yy, zz = box.high
        turn = yy - y > DEPTH + 1e-6
        start, end = (y, yy) if turn else (x, xx)
        # Recessed mortar connects the individual bevelled blocks.
        inset = 0.012
        stone(
            mesh,
            (x + inset, y + inset, z + inset),
            (xx - inset, yy - inset, zz - inset),
            (0.165, 0.17, 0.18),
            random.Random(box.id),
            0.004,
        )
        for row in range(round(z / 0.2), round(zz / 0.2)):
            rng = random.Random(f"course-{row}-{box.id}")
            pos = start
            while pos < end:
                width = rng.uniform(0.33, 0.55)
                if row % 2 and pos == start:
                    width *= 0.58
                stop = end if pos + width + 0.17 > end else pos + width
                low, high = (
                    ((x, pos + 0.002), (xx, stop - 0.002))
                    if turn
                    else ((pos + 0.002, y), (stop - 0.002, yy))
                )
                base = rng.choice(
                    (
                        (0.328, 0.34, 0.343),
                        (0.312, 0.325, 0.357),
                        (0.388, 0.39, 0.38),
                        (0.303, 0.31, 0.315),
                    )
                )
                stone(
                    mesh,
                    (*low, row * 0.2 + 0.004),
                    (*high, (row + 1) * 0.2 - 0.004),
                    shade(base, rng.uniform(0.90, 1.08)),
                    rng,
                    rng.uniform(0.007, 0.013),
                )
                pos = stop
    return mesh


def write_world(folder, parts):
    pack = demo.pack_text(
        [{"id": key, "file": key + ".glb"} for key in parts], stress=True
    )
    pack += "\n[material.gravel]\ncolour = [0.21, 0.228, 0.242]\n"
    demo.write_text(folder / "pack.toml", pack)
    world = """name = "climbing_wall"
extent = [-32, -16, 32, 16]
resolution = 0.5
seed = 1
pack = "pack.toml"

[field.height]
role = "surface"
base = "= 0"

[field.ground]
role = "material"
type = "weights"

[field.ground.then.gravel]
paint = "gravel"
"""
    for name, x, angle in [("planted", 0, 0), ("bare", -12, 0), ("rotated", 12, 125)]:
        for part in parts:
            if name == "bare" and part == "foliage":
                continue
            world += f"""
[instance.{name}_{part}]
asset = "{part}"
at = [{x}, 0]
face = {angle}
"""
    demo.write_text(folder / "world.toml", world)


def bake(
    folder,
    variant,
    *,
    autumn=False,
    via=None,
    stage="final",
    leaf_surface=False,
    leaf_finish=None,
):
    if stage not in STAGES:
        raise ValueError(f"Unknown stage: {stage}")
    finish = resolve_finish(stage, autumn, leaf_surface, leaf_finish)
    growth = RECIPE | ({"profile": "ivy"} if stage in ("branched", "final") else {})
    start = perf_counter()
    folder.mkdir(parents=True, exist_ok=True)
    faces, solids, blockers = support(variant)
    plant = cling("ivy", faces, ROOT, **growth, blockers=blockers)
    reverse = cling("ivy", faces[::-1], ROOT, **growth, blockers=blockers)
    if plant.axes != reverse.axes or plant.contacts != reverse.contacts:
        raise RuntimeError(f"{variant} changed when the support was reordered")
    diagnostic = probe_input = None
    if variant in ("removed", "moved"):
        target = "plate" if variant == "removed" else "right"
        # A short horizontal probe cannot reach the far jamb via the sill or lintel.
        probe = ("left", (1.19, 0.64)) if variant == "moved" else ROOT
        probe_input = {
            "root": probe,
            "length": 1.35,
            "guide": X,
            "required_face": target,
        }
        try:
            cling(
                "ivy",
                faces,
                blockers=blockers,
                **(growth | probe_input),
            )
        except ValueError as error:
            if target not in str(error):
                raise
            diagnostic = str(error)
        else:
            raise RuntimeError(f"Unexpected route to {target}")
    wood, foliage, counts = dress(
        plant,
        autumn,
        exclusions=solids + blockers,
        stage=stage,
        leaf_surface=leaf_surface,
        leaf_finish=leaf_finish,
    )
    parts = {"wall": masonry(solids), "wood": wood, "foliage": foliage}
    metrics = {"leaves": sum(counts.values()), "leaves_by_axis": counts, "models": {}}
    for name, mesh in parts.items():
        path = folder / f"{name}.glb"
        mesh.write(path)
        metrics["models"][name] = {
            "triangles": sum(len(p) // 9 for p, _, _ in mesh.streams.values()),
            "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    write_world(folder, parts)
    metrics["bake_seconds"] = round(perf_counter() - start, 4)
    report = {
        "stage": stage,
        "leaf_surface": leaf_surface,
        "leaf_finish": finish,
        "recipe": RECIPE,
        "root": ROOT,
        "faces": list(map(asdict, faces)),
        "solids": list(map(asdict, solids)),
        "blockers": list(map(asdict, blockers)),
        "axes": list(map(asdict, plant.axes)),
        "contacts": {
            key: [asdict(c) if c else None for c in path]
            for key, path in plant.contacts.items()
        },
        "metrics": metrics,
        "required_route_failure": diagnostic,
        "required_route_probe": probe_input,
        "appearance": "autumn" if autumn else "summer",
    }
    if via:
        logs = folder / "logs"
        index = 1
        while logs.exists():
            index += 1
            logs = folder / f"logs-{index}"
        metrics["build"] = demo.build_variant(folder, via, logs)
    metrics["pack_bytes"] = (
        sum(m["bytes"] for m in metrics["models"].values())
        + (folder / "pack.toml").stat().st_size
    )
    demo.write_json(folder / "geometry.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source-only", action="store_true")
    parser.add_argument("--autumn", action="store_true")
    parser.add_argument("--stage", choices=STAGES, default="final")
    parser.add_argument(
        "--leaf-surface",
        action="store_true",
        help="Bind the stock opaque leaf texture to final blades.",
    )
    parser.add_argument(
        "--leaf-finish",
        choices=LEAF_FINISHES,
        help="Final blade finish (default: tintable). Use matte for the original untextured blades.",
    )
    args = parser.parse_args()
    try:
        resolve_finish(args.stage, args.autumn, args.leaf_surface, args.leaf_finish)
    except ValueError as error:
        parser.error(str(error))
    via = None if args.source_only else demo.executable("VIA_BIN", "via")
    for variant in VARIANTS:
        folder = args.out.resolve() / variant
        report = bake(
            folder,
            variant,
            autumn=args.autumn,
            via=via,
            stage=args.stage,
            leaf_surface=args.leaf_surface,
            leaf_finish=args.leaf_finish,
        )
        print(folder, report["metrics"]["leaves"], "leaves")


if __name__ == "__main__":
    main()
