"""Export a standard broadleaf oak, or compare both foliage looks in Godot."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

import tomllib
from demo import (
    ROOT,
    SIZE,
    build_variant,
    capture,
    executable,
    model_metrics,
    run_command,
    write_json,
    write_text,
)
from plant_surfaces import DEFAULT_BARK_TINT, bark_tint_factor

BASELINE = ROOT / "lib/packs/starter/tree_oak.glb"
NATIVE_HEIGHT = 7.0
DEFAULT_SEED = 17
SUN = "205,51"
LOOKS = ("stylized", "fine-leaf")
EXPORT_LOOKS = ("natural", *LOOKS, "leaf-cards")
VIEWS = (
    ("front", (-0.52, 2.19, 0.86)),
    ("side", (2.19, 0.51, 0.76)),
    ("rear", (0, -2.25, 0.86)),
)


def camera_setup(height):
    # World X east, Y north, Z up, aimed near the midpoint of the specimen.
    return [
        {
            "id": name,
            "eye": [round(height * value, 4) for value in eye],
            "target": [0, 0, round(height * 0.51, 4)],
            "fov": 35,
        }
        for name, eye in VIEWS
    ]


def write_source(
    folder,
    height,
    *,
    baseline=False,
    trunk_half_width=0.5,
    asset="tree_oak",
    taxon="plant/tree",
    world="standard_tree",
):
    front = "+z" if baseline else "-z"
    pivot = "base_centre" if baseline else "origin"
    # The crown should not create a broad hull under its drip line.
    collision = "hull" if baseline else "none"
    r = max(0.001, round(trunk_half_width, 3))
    write_text(
        folder / "pack.toml",
        f"""[material.review_ground]
colour = [0.22, 0.22, 0.22]

[taxon."{taxon}"]

[asset.{asset}]
file = "{asset}.glb"
taxon = "{taxon}"
front = "{front}"
up = "+y"
pivot = "{pivot}"
solidity = "solid"
collision = "{collision}"
footprint = [[{-r}, {-r}], [{r}, {-r}], [{r}, {r}], [{-r}, {r}]]
""",
    )
    extent = max(40, math.ceil(height * 6))
    write_text(
        folder / "world.toml",
        f"""name = "{world}"
extent = [{-extent}, {-extent}, {extent}, {extent}]
resolution = 1
pack = "pack.toml"

[field.height]
role = "surface"
base = "= 0"

[field.ground]
role = "material"
type = "weights"

[field.ground.then.review_ground]
paint = "review_ground"

[instance.specimen]
asset = "{asset}"
at = [0, 0]
face = 0
scale = 1
""",
    )


def geometry_digests(mesh):
    """Hash emitted surface positions, normals and colors by semantic stream."""
    wood, leaves = hashlib.sha256(), hashlib.sha256()
    features = {feature for feature, _ in mesh.streams}
    if "broadleaf-wood" not in features or not features - {"broadleaf-wood"}:
        raise ValueError("The tree mesh needs both wood and foliage geometry.")
    for key, buffers in sorted(mesh.streams.items(), key=lambda item: repr(item[0])):
        target = wood if key[0] == "broadleaf-wood" else leaves
        target.update(repr(key).encode("utf-8"))
        for values in buffers:
            payload = memoryview(values).cast("B")
            target.update(len(payload).to_bytes(8, "little"))
            target.update(payload)
    return {"wood_sha256": wood.hexdigest(), "foliage_sha256": leaves.hexdigest()}


def write_specimen(folder, axes, *, seed, height, look, bark_tint=None):
    from vegetation.appearance import broadleaf_model

    folder.mkdir(parents=True)
    mesh = broadleaf_model(axes, seed=seed, look=look, bark_tint=bark_tint)
    path = folder / "tree_oak.glb"
    mesh.write(path)
    write_source(folder, height, trunk_half_width=axes[0].radii[0])
    return {
        **model_metrics(path),
        **geometry_digests(mesh),
        "bounds_z_m": [
            min(min(positions[1::3]) for positions, _, _ in mesh.streams.values()),
            max(max(positions[1::3]) for positions, _, _ in mesh.streams.values()),
        ],
    }


def write_baseline(folder, height):
    folder.mkdir(parents=True)
    path = folder / "tree_oak.glb"
    shutil.copyfile(BASELINE, path)
    write_source(folder, height, baseline=True)
    return {**model_metrics(path), "bounds_z_m": [0.0, NATIVE_HEIGHT]}


def render(folder, cases, cameras, godot):
    run_command([godot, "--version"], folder / "godot-version.log")
    version = (folder / "godot-version.log").read_text(encoding="utf-8").strip()
    pinned = (ROOT / "engines/godot/GODOT_VERSION").read_text(encoding="utf-8").strip()
    if not version.startswith(pinned):
        raise RuntimeError(f"Godot {version} does not match Via's pin ({pinned})")
    for name, specimen in cases.items():
        specimen["views"] = capture(
            folder / name, godot, cameras, folder / name / "logs", sun=SUN
        )
    return version


def review_report(report):
    cases = report["specimens"]
    rows = [
        "# Standard broadleaf tree",
        "",
        f"Seed {report['seed']} · Woody height {report['height_m']:g} m",
        "",
        "[Measurements and build results](report.json)",
        "",
        "The generated pack claims the trunk footprint for placement. A game can supply its own trunk collider.",
        "",
        "| Specimen | Standalone GLB | Pack | Top above ground (m) | Triangles |",
        "| --- | --- | --- | ---: | ---: |",
    ]
    for name, specimen in cases.items():
        rows.append(
            f"| {name} | [GLB]({name}/tree_oak.glb) | [TOML]({name}/pack.toml) | "
            f"{specimen['bounds_z_m'][1]:.2f} | {specimen['triangles']:,} |"
        )
    if report.get("shared_wood"):
        rows.extend(("", "Both foliage looks use identical emitted wood geometry."))
    if report.get("godot_version"):
        rows.extend(("", "## Fixed Godot views", ""))
        rows.append("| View | " + " | ".join(cases) + " |")
        rows.append("| --- | " + " | ".join("---" for _ in cases) + " |")
        for camera in report["cameras"]:
            key = camera["id"]
            links = [f"![{name} {key}]({name}/views/{key}.png)" for name in cases]
            rows.append(f"| {key} | " + " | ".join(links) + " |")
    return "\n".join(rows) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--height",
        type=float,
        default=NATIVE_HEIGHT,
        help="Height of the wood above ground in metres.",
    )
    parser.add_argument("--look", choices=EXPORT_LOOKS, default="natural")
    parser.add_argument(
        "--bark-tint",
        metavar="#RRGGBB",
        help=f"sRGB bark multiplier for natural (default #FFFFFF) or leaf-cards (default {DEFAULT_BARK_TINT}).",
    )
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--source-only", action="store_true", help="Write the GLB and pack without Via."
    )
    modes.add_argument(
        "--review", action="store_true", help="Render the starter oak and both looks."
    )
    args = parser.parse_args(argv)
    if not math.isfinite(args.height) or args.height <= 0:
        parser.error("--height must be positive and finite")

    if args.bark_tint is not None:
        if args.look not in ("leaf-cards", "natural") or args.review:
            parser.error(
                "--bark-tint requires a single --look leaf-cards or --look natural export"
            )
        try:
            bark_tint_factor(args.bark_tint)
        except ValueError as error:
            parser.error(str(error))

    from vegetation.growth.broadleaf import broadleaf

    args.out.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="run-", dir=args.out.resolve()))
    print(folder, flush=True)
    axes = broadleaf(seed=args.seed, height=args.height)
    cameras = camera_setup(
        max(args.height, NATIVE_HEIGHT) if args.review else args.height
    )
    cases = {}
    report = {
        "seed": args.seed,
        "height_m": args.height,
        "axis_count": len(axes),
        "skeleton_sha256": hashlib.sha256(
            json.dumps([asdict(axis) for axis in axes], sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "cameras": cameras,
        "resolution": SIZE,
        "sun_bearing_elevation": SUN,
        "specimens": cases,
    }
    if args.look in ("leaf-cards", "natural") and not args.review:
        default_tint = "#FFFFFF" if args.look == "natural" else DEFAULT_BARK_TINT
        report["bark_tint_srgb"] = (args.bark_tint or default_tint).upper()
    if args.review:
        cases["starter-oak"] = write_baseline(folder / "starter-oak", args.height)
    for look in LOOKS if args.review else (args.look,):
        cases[look] = write_specimen(
            folder / look,
            axes,
            seed=args.seed,
            height=args.height,
            look=look,
            bark_tint=args.bark_tint,
        )
    if args.review:
        report["shared_wood"] = (
            cases["stylized"]["wood_sha256"] == cases["fine-leaf"]["wood_sha256"]
        )
        if not report["shared_wood"] or (
            cases["stylized"]["foliage_sha256"] == cases["fine-leaf"]["foliage_sha256"]
        ):
            raise RuntimeError(
                "The two looks must share wood and use different foliage."
            )
    if not args.source_only:
        via = executable(
            "VIA_BIN",
            "via",
            (str(ROOT / "target/debug/via"), str(ROOT / "target/release/via")),
        )
        for name, specimen in cases.items():
            path = folder / name
            specimen["build"] = build_variant(path, via, path / "logs")
            facts = tomllib.loads(
                (path / "pack.facts.toml").read_text(encoding="utf-8")
            )
            specimen["pack_facts"] = facts["asset"]["tree_oak"]
    if args.review:
        godot = executable(
            "GODOT", "godot", ("/Applications/Godot.app/Contents/MacOS/Godot",)
        )
        report["godot_version"] = render(folder, cases, cameras, godot)
    write_json(folder / "report.json", report)
    write_text(folder / "report.md", review_report(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
