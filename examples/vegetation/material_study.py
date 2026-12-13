"""Export a bark and foliage material study, optionally with a matched tree comparison."""

from __future__ import annotations

import argparse
import math
import sys
import tempfile
from itertools import pairwise
from pathlib import Path

import tomllib
from demo import (
    ROOT,
    SIZE,
    build_variant,
    executable,
    model_metrics,
    write_json,
    write_text,
)
from mesh import Mesh
from plant_surfaces import (
    BARK_ACROSS_M,
    BARK_ALONG_M,
    BARK_SURFACE,
    LEAF_SURFACE,
    LEAF_TISSUE_SURFACE,
    bind_vegetation_materials,
    leaf_tile,
)
from standard_tree import (
    DEFAULT_SEED,
    NATIVE_HEIGHT,
    SUN,
    camera_setup,
    render,
    write_source,
    write_specimen,
)

SWATCH_ASSET = "material_swatches"
SWATCH_CAMERAS = [
    {
        "id": "swatches",
        "eye": [-0.12, 5.9, 2.15],
        "target": [-0.03, 0, 1.30],
        "fov": 33,
    },
]
TREE_CAMERAS = [
    camera_setup(NATIVE_HEIGHT)[0],
    {
        "id": "trunk",
        "eye": [-0.88, 3.70, 1.40],
        "target": [0, 0, 1.14],
        "fov": 34,
    },
]


def swatch_mesh():
    """Apply the production surfaces to a cylinder and four folded spray cards and a custom blade."""
    mesh = Mesh()
    bind_vegetation_materials(mesh, BARK_SURFACE, LEAF_SURFACE, LEAF_TISSUE_SURFACE)
    mesh.feature = "bark-cylinder"
    sides, radius, height = 24, 0.56, 2.60
    repeats = round(math.tau * radius / BARK_ACROSS_M)
    base = [
        (
            -1.69 + radius * math.cos(math.tau * side / sides),
            radius * math.sin(math.tau * side / sides),
            0,
        )
        for side in range(sides)
    ]
    top = [(x, y, height) for x, y, _ in base]
    for side in range(sides):
        following = (side + 1) % sides
        u0, u1 = repeats * side / sides, repeats * (side + 1) / sides
        mesh.face(
            (base[side], base[following], top[following], top[side]),
            (0.94, 0.94, 0.94),
            surface=BARK_SURFACE,
            uvs=(
                (u0, 0),
                (u1, 0),
                (u1, -height / BARK_ALONG_M),
                (u0, -height / BARK_ALONG_M),
            ),
        )
    mesh.feature = "cylinder-cap"
    mesh.face(top, (0.29, 0.19, 0.12))

    mesh.feature = "folded-cards"
    samples = (
        (-0.50, 1.95, (0.24, 0.48, 0.15)),
        (0.54, 1.95, (0.35, 0.56, 0.17)),
        (-0.50, 0.70, (0.19, 0.42, 0.23)),
        (0.54, 0.70, (0.43, 0.53, 0.15)),
    )
    for tile, (x, z, color) in enumerate(samples):
        u0, v0, u1, v1 = leaf_tile(tile)
        mid = (u0 + u1) / 2
        tl, tr = (x - 0.49, 0, z + 0.55), (x + 0.49, 0, z + 0.50)
        bl, br = (x - 0.49, -0.04, z - 0.55), (x + 0.49, -0.12, z - 0.50)
        bt, bb = (x, 0.18, z + 0.54), (x, 0.13, z - 0.52)
        mesh.face(
            (bl, tl, bt, bb),
            color,
            surface=LEAF_SURFACE,
            uvs=((u0, v1), (u0, v0), (mid, v0), (mid, v1)),
        )
        mesh.face(
            (bb, bt, tr, br),
            color,
            surface=LEAF_SURFACE,
            uvs=((mid, v1), (mid, v0), (u1, v0), (u1, v1)),
        )
    mesh.feature = "leaf-tissue-blade"
    blade = [
        (1.48, 0.16, 0.16, 0.035),
        (1.58, 0.05, 0.69, 0.31),
        (1.78, 0.00, 1.22, 0.39),
        (1.93, 0.00, 1.67, 0.32),
        (2.05, -0.04, 2.04, 0.17),
        (2.14, -0.17, 2.43, 0.018),
    ]
    for i, (low, high) in enumerate(pairwise(blade)):
        lx, ly, lz, lw = low
        hx, hy, hz, hw = high
        low_ridge = (lx, ly + 0.23 * lw, lz)
        high_ridge = (hx, hy + 0.23 * hw, hz)
        v0, v1 = 1 - i / (len(blade) - 1), 1 - (i + 1) / (len(blade) - 1)
        for sign in (-1, 1):
            edge_u = (sign + 1) / 2
            vertices = (
                low_ridge,
                high_ridge,
                (hx + sign * hw, hy - 0.27 * hw, hz),
                (lx + sign * lw, ly - 0.27 * lw, lz),
            )
            uvs = ((0.5, v0), (0.5, v1), (edge_u, v1), (edge_u, v0))
            mesh.face(
                vertices if sign == 1 else vertices[::-1],
                (0.32, 0.53, 0.18),
                surface=LEAF_TISSUE_SURFACE,
                uvs=uvs if sign == 1 else uvs[::-1],
            )
    return mesh


def write_swatches(folder):
    folder.mkdir(parents=True)
    path = folder / f"{SWATCH_ASSET}.glb"
    swatch_mesh().write(path)
    write_source(
        folder,
        2.6,
        trunk_half_width=2.30,
        asset=SWATCH_ASSET,
        taxon="study/material",
        world="material_study",
    )
    return {"model": path.name, **model_metrics(path)}


def review_report(report):
    rows = [
        "# Vegetation material study",
        "",
        "A bark cylinder, four folded spray cards, and a custom blade show the three reusable surfaces.",
        "",
        "[Measurements and build results](report.json)",
        "",
        "| Specimen | Standalone GLB | Triangles | Vertices | GLB bytes |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    specimens = report["specimens"]
    for name, specimen in specimens.items():
        model = specimen["model"]
        rows.append(
            f"| {name} | [GLB]({name}/{model}) | {specimen['triangles']:,} | "
            f"{specimen['vertices']:,} | {specimen['bytes']:,} |"
        )
    if report.get("godot_version"):
        rows.extend(("", "![Bark and leaf swatches](swatches/views/swatches.png)"))
    if "tree_seed" in report:
        rows.extend(
            (
                "",
                f"The trees share seed {report['tree_seed']} and a {NATIVE_HEIGHT:g} m wood height.",
            )
        )
        if report.get("godot_version"):
            rows.extend(
                (
                    "",
                    "| View | Fine leaf | Leaf cards |",
                    "| --- | --- | --- |",
                )
            )
            for camera in report["tree_cameras"]:
                key = camera["id"]
                rows.append(
                    f"| {key} | ![Fine leaf {key}](fine-leaf/views/{key}.png) | "
                    f"![Leaf cards {key}](leaf-cards/views/{key}.png) |"
                )
    return "\n".join(rows) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--source-only",
        action="store_true",
        help="Write GLBs and Via sources without rendering.",
    )
    parser.add_argument(
        "--compare-tree",
        action="store_true",
        help="Include the reference fine-leaf tree and the textured leaf-cards tree.",
    )
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="run-", dir=args.out.resolve()))
    print(folder, flush=True)
    specimens = {"swatches": write_swatches(folder / "swatches")}
    report = {
        "specimens": specimens,
        "swatch_cameras": SWATCH_CAMERAS,
        "resolution": SIZE,
        "sun_bearing_elevation": SUN,
    }
    tree_cases = {}
    if args.compare_tree:
        from vegetation.growth.broadleaf import broadleaf

        axes = broadleaf(seed=DEFAULT_SEED, height=NATIVE_HEIGHT)
        for look in ("fine-leaf", "leaf-cards"):
            tree_cases[look] = {
                "model": "tree_oak.glb",
                **write_specimen(
                    folder / look,
                    axes,
                    seed=DEFAULT_SEED,
                    height=NATIVE_HEIGHT,
                    look=look,
                ),
            }
        specimens.update(tree_cases)
        report.update(tree_seed=DEFAULT_SEED, tree_cameras=TREE_CAMERAS)
    if not args.source_only:
        via = executable(
            "VIA_BIN",
            "via",
            (str(ROOT / "target/debug/via"), str(ROOT / "target/release/via")),
        )
        for name, specimen in specimens.items():
            path = folder / name
            specimen["build"] = build_variant(path, via, path / "logs")
            facts = tomllib.loads(
                (path / "pack.facts.toml").read_text(encoding="utf-8")
            )
            specimen["pack_facts"] = facts["asset"][Path(specimen["model"]).stem]
        godot = executable(
            "GODOT", "godot", ("/Applications/Godot.app/Contents/MacOS/Godot",)
        )
        report["godot_version"] = render(
            folder, {"swatches": specimens["swatches"]}, SWATCH_CAMERAS, godot
        )
        if tree_cases:
            render(folder, tree_cases, TREE_CAMERAS, godot)
    write_json(folder / "report.json", report)
    write_text(folder / "report.md", review_report(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
