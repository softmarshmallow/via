"""Bake the vegetation garden with Via and capture fixed native Godot views."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter

import art
import verify_geometry
from vegetation.growth import RouteBlocked

ROOT = Path(__file__).resolve().parents[2]
VARIANTS = ("base", "rock-moved", "window-closed", "mosaic")
SIZE = "1280,800"
SUN = "221,47"
GROVE_COUNT = 256
GARDEN_CLEARANCE = 0.055
GARDEN_EXTENT = (-32, -24, 32, 42)
RESOLUTION = 0.5
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def write_json(path, value):
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def write_text(path, value):
    path.write_text(value, encoding="utf-8")


def pack_text(models, *, stress=False):
    header = """[defaults]
front = "-z"
up = "+y"
pivot = "origin"
solidity = "none"
collision = "none"

[material.meadow]
colour = [0.116, 0.179, 0.077]

[material.dry_grass]
colour = [0.172, 0.215, 0.105]

[material.path]
colour = [0.256, 0.194, 0.119]
"""
    for model in models:
        header += f"\n[asset.{model['id']}]\nfile = {json.dumps(str(model['file']))}\n"
        if not stress:
            elevation = -GARDEN_CLEARANCE
            if model["id"] == "garden":
                x, y, z = model["position"]
                elevation += art.height(x, y) - z
            header += f"sink = {round(elevation, 3)}\n"
    return header


def write_height_field(path, height_at=art.height):
    """Write Via's little-endian float32 terrain source on the exact world grid."""
    x0, y0, x1, y1 = GARDEN_EXTENT
    nx, ny = (round((b - a) / RESOLUTION) + 1 for a, b in ((x0, x1), (y0, y1)))
    preamble = b"\x93NUMPY\x01\x00"
    descriptor = (
        f"{{'descr': '<f4', 'fortran_order': False, 'shape': ({ny}, {nx}), }}".encode(
            "ascii"
        )
    )
    header = descriptor + b" " * ((-len(descriptor) - 11) % 64) + b"\n"
    with path.open("wb") as file:
        file.write(preamble + struct.pack("<H", len(header)) + header)
        for i in range(ny):
            y = y0 + RESOLUTION * i
            heights = (
                height_at(x0 + RESOLUTION * j, y) - GARDEN_CLEARANCE for j in range(nx)
            )
            file.write(struct.pack(f"<{nx}f", *heights))


def world_text(models, cameras, stress=False, *, height_at=art.height):
    extent = [0, 0, 96, 96] if stress else list(GARDEN_EXTENT)
    height = (
        'base = "= 0"'
        if stress
        else f'file = "height.npy"\nextent = {extent}\noutside = {-GARDEN_CLEARANCE}'
    )
    path = (
        [[0, 0], [0, 1]]
        if stress
        else [[round(art.path_x(y), 3), y] for y in range(-15, 9)]
    )
    world = f"""name = "vegetation_garden"
extent = {extent}
resolution = {RESOLUTION}
seed = 17
include = ["review"]
pack = "pack.toml"

[field.height]
role = "surface"
{height}

[field.path_cover]
tags = ["path_cover"]
unit = "ratio"
base = "= 1 - smoothstep(1.15, 1.6, dist('garden_path', 4))"

[field.meadow_cover]
tags = ["cover"]
unit = "ratio"
base = "= (1 - f('path_cover')) * smoothstep(-0.2, 0.4, fbm(5, 3, seed = 'meadow'))"

[field.ground]
role = "material"
type = "weights"

[field.ground.then.meadow]
paint = "meadow"

[field.ground.then.dry_grass]
order = 1
paint = "dry_grass"
mask = "= f('meadow_cover')"

[field.ground.then.path]
order = 2
paint = "path"
mask = "= f('path_cover')"

[feature.garden_path]
path = {path}
"""
    if stress:
        # A 16 × 16 lattice, with a guaranteed candidate in every cell.
        return (
            world
            + """
[scatter.grove]
assets = ["grove_tree"]
spacing = 6
jitter = 0
density = "= 1"
scale = [0.75, 1.25]
"""
        )
    for model in models:
        placements = model.get("placements", [model.get("position", [0, 0, 0])])
        scales = model.get("scales", [1] * len(placements))
        for index, ((x, y, _), scale) in enumerate(zip(placements, scales)):
            key = model["id"] if len(placements) == 1 else f"{model['id']}_{index}"
            face = 0 if model["id"] == "garden" else index * 137.5 % 360
            world += f"""
[instance.{key}]
asset = "{model["id"]}"
at = [{x}, {y}]
face = {face}
scale = {scale}
"""
    for camera in cameras:
        key = camera["id"].replace("-", "_")
        eye, target = camera["eye"], camera["target"]
        world += f"""
[feature.{key}_target]
at = [{target[0]}, {target[1]}]

[feature.{key}]
kind = "bookmark"
at = [{eye[0]}, {eye[1]}]
toward = "{key}_target"
eye_height = {round(eye[2] - height_at(*eye[:2]) + GARDEN_CLEARANCE, 3)}
"""
    return world


def model_metrics(path):
    with path.open("rb") as file:
        magic, version, length, json_length, kind = struct.unpack(
            "<4sIII4s", file.read(20)
        )
        if (
            magic != b"glTF"
            or version != 2
            or kind != b"JSON"
            or length != path.stat().st_size
        ):
            raise ValueError(f"Invalid GLB header: {path}")
        gltf = json.loads(file.read(json_length))
    accessors = gltf["accessors"]
    primitives = [
        primitive for mesh in gltf["meshes"] for primitive in mesh["primitives"]
    ]
    positions = {primitive["attributes"]["POSITION"] for primitive in primitives}
    lows = [accessors[index]["min"] for index in positions]
    highs = [accessors[index]["max"] for index in positions]
    sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "bytes": length,
        "sha256": sha256,
        "footprint_bounds": [
            min(point[0] for point in lows),
            -max(point[2] for point in highs),
            max(point[0] for point in highs),
            -min(point[2] for point in lows),
        ],
        "vertices": sum(accessors[entry]["count"] for entry in positions),
        "triangles": sum(
            accessors[p.get("indices", p["attributes"]["POSITION"])]["count"] // 3
            for p in primitives
            if p.get("mode", 4) == 4
        ),
    }


def generate_variant(folder, variant, *, diagnostic=False, height_at=art.height):
    folder.mkdir(parents=True)
    start = perf_counter()
    result = art.generate(folder, variant, diagnostic=diagnostic, height_at=height_at)
    models = [
        {**model, **model_metrics(folder / model["file"])} for model in result["models"]
    ]
    write_text(folder / "pack.toml", pack_text(models))
    write_height_field(folder / "height.npy", height_at)
    write_text(
        folder / "world.toml",
        world_text(models, result["cameras"], height_at=height_at),
    )
    geometry = verify_geometry.verify(folder / "garden.glb", variant)
    return {
        **result,
        "models": models,
        "geometry": geometry,
        "author_and_verify_seconds": round(perf_counter() - start, 4),
        "status": "diagnostic_preview" if diagnostic else "authored",
    }


def expected_block(folder):
    folder.mkdir(parents=True, exist_ok=True)
    try:
        art.generate(folder, "window-closed")
    except RouteBlocked as failure:
        contact = failure.result.contact
        if (failure.branch_id, contact.obstacle_id) != ("window-limb", "window-infill"):
            raise RuntimeError(f"Unexpected required obstacle: {failure}") from failure
        if any(folder.iterdir()):
            raise RuntimeError(
                "The required window route left strict outputs"
            ) from failure
        result = {
            "status": "expected_block",
            "branch": failure.branch_id,
            "host": contact.obstacle_id,
            "point": contact.point,
            "segment": contact.segment,
            "fraction": contact.fraction,
            "message": str(failure),
        }
        write_json(folder / "diagnostic.json", result)
        return result
    raise RuntimeError("The required closed-window route completed unexpectedly")


def geometry_changes(base, edited):
    a = base["geometry"]["geometry_digests"]
    b = edited["geometry"]["geometry_digests"]
    return sorted(key for key in a.keys() | b.keys() if a.get(key) != b.get(key))


def compare_variants(variants):
    base = variants["base"]
    rock = variants["rock-moved"]
    mosaic = variants["mosaic"]
    closed = variants["window-closed"]["preview"]

    def model_digest(variant, name):
        return next(
            model["sha256"] for model in variant["models"] if model["id"] == name
        )

    results = {
        "fixed_cameras": all(
            base["cameras"] == case["cameras"] for case in (rock, mosaic, closed)
        ),
        "fixed_grove_prototype": all(
            model_digest(base, "grove_tree") == model_digest(case, "grove_tree")
            for case in (rock, mosaic, closed)
        ),
        "fixed_flat_control": all(
            base["growth"]["flat_control_digest"]
            == case["growth"]["flat_control_digest"]
            for case in (rock, mosaic, closed)
        ),
        "fixed_style_skeleton": base["growth"]["skeleton_digest"]
        == mosaic["growth"]["skeleton_digest"],
        "fixed_style_attachments": (
            base["growth"]["ivy_digest"] == mosaic["growth"]["ivy_digest"]
            and base["growth"]["moss_attachments"]
            == mosaic["growth"]["moss_attachments"]
        ),
        "fixed_style_placement": all(
            {key: model.get(key) for key in ("id", "position", "placements", "scales")}
            == {
                key: other.get(key)
                for key in ("id", "position", "placements", "scales")
            }
            for model, other in zip(base["models"], mosaic["models"])
        ),
        "mosaic_changes_only_crowns": geometry_changes(base, mosaic)
        == ["flat-control.crown", "slope-tree.crown"],
        "rock_move_changes_only_rock_and_local_growth": geometry_changes(base, rock)
        == ["rock-east", "rock-moss", "rock-shoot", "rock-shoot.foliage"],
        "closed_preview_changes_only_window_and_local_growth": geometry_changes(
            base, closed
        )
        == ["window-infill", "window-limb", "window-limb.foliage"],
        "open_rock_route": base["growth"]["rock"]["route"]["complete"],
        "blocked_rock_route": (
            not rock["growth"]["rock"]["route"]["complete"]
            and rock["growth"]["rock"]["route"]["blocked_by"] == "rock-east"
        ),
        "rock_only_edit_leaves_window_route": base["growth"]["window"]
        == rock["growth"]["window"],
        "open_window_route": base["growth"]["window"]["route"]["complete"],
        "preview_truncates_window_route": (
            not closed["growth"]["window"]["route"]["complete"]
            and closed["growth"]["window"]["route"]["blocked_by"] == "window-infill"
        ),
    }
    results["all_passed"] = all(results.values())
    return results


def executable(variable, name, fallbacks=()):
    override = os.environ.get(variable)
    if override:
        binary = shutil.which(override)
        if binary:
            return str(Path(binary).resolve())
        raise RuntimeError(f"{variable} does not name an executable: {override}")
    for candidate in (name, *fallbacks):
        binary = shutil.which(candidate)
        if binary:
            return str(Path(binary).resolve())
    raise RuntimeError(f"Cannot find {name}; set {variable} or add {name} to PATH")


def run_command(command, log, *, timeout=240):
    env = dict(os.environ, VIA_LIB=str(ROOT / "lib"))
    start = perf_counter()
    with log.open("wb") as transcript:
        try:
            subprocess.run(
                command,
                cwd=ROOT,
                env=env,
                check=True,
                stdout=transcript,
                stderr=subprocess.STDOUT,
                timeout=timeout,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as failure:
            raise RuntimeError(
                f"{Path(command[0]).name} failed. See {log}"
            ) from failure
    return round(perf_counter() - start, 4)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_variant(folder, via, logs):
    pack, world = folder / "pack.toml", folder / "world.toml"
    built = folder / "built"
    logs.mkdir(parents=True)
    seconds = {}
    for stage, args in (
        ("pack_accept", ["pack", "accept", str(pack)]),
        ("pack_check", ["pack", "check", str(pack)]),
        (
            "build",
            [
                "build",
                str(world),
                "--out",
                str(built),
                "--store",
                str(folder / "store"),
            ],
        ),
        ("check", ["check", str(built)]),
    ):
        seconds[stage] = run_command([via, *args], logs / f"{stage}.log")
    manifest = load_json(built / "manifest.json")
    diagnostic_counts = load_json(built / "diagnostics.json")["counts"]
    assets = {
        name: {
            "count": sum(
                chunk.get("instances", {}).get(name, [0, 0])[1]
                for chunk in manifest["chunks"]
            ),
            "digests": [file["digest"] for file in asset["files"]],
        }
        for name, asset in manifest["assets"].items()
    }
    return {
        "id": manifest["id"],
        "instances": manifest["instances"]["count"],
        "extent_m": manifest["frame"]["extent"],
        "resolution_m": manifest["frame"]["resolution"],
        "fields": {
            name: {key: field[key] for key in ("unit", "min", "max") if key in field}
            for name, field in manifest["fields"].items()
            if name in ("path_cover", "meadow_cover")
        },
        "assets": assets,
        "unique_model_files": len(
            {digest for asset in assets.values() for digest in asset["digests"]}
        ),
        "build_bytes": sum(p.stat().st_size for p in built.rglob("*") if p.is_file()),
        "seconds": seconds,
        "diagnostics": diagnostic_counts,
    }


def capture(folder, godot, cameras, log_folder, *, sun=SUN):
    views = folder / "views"
    views.mkdir(exist_ok=True)
    result = {}
    for camera in cameras:
        key = camera["id"]
        image = views / f"{key}.png"
        command = [
            godot,
            "--path",
            str(ROOT / "engines/godot"),
            "--rendering-method",
            "forward_plus",
            "--audio-driver",
            "Dummy",
            "res://showcase.tscn",
            "--",
            "--build",
            str(folder / "built"),
            "--out",
            str(image),
            "--eye",
            ",".join(map(str, camera["eye"])),
            "--at",
            ",".join(map(str, camera["target"])),
            "--fov",
            str(camera["fov"]),
            "--size",
            SIZE,
            "--sun",
            sun,
        ]
        timing = views / f"{key}.timing.json"
        if key == "overview":
            command.extend(("--frame-timing", str(timing)))
        seconds = run_command(command, log_folder / f"render_{key}.log", timeout=120)
        with image.open("rb") as file:
            header = file.read(24)
        if header[:8] != PNG_MAGIC or struct.unpack(">II", header[16:24]) != (
            1280,
            800,
        ):
            raise RuntimeError(f"Missing or invalid native review image: {image}")
        result[key] = {"image": str(image.relative_to(folder)), "seconds": seconds}
        if key == "overview":
            sample = load_json(timing)
            if (
                sample.get("metric") != "frame_post_draw_wall_interval"
                or sample.get("interval_count", 0) <= 0
                or not 0 < sample.get("median_ms", 0) <= sample.get("p95_ms", 0)
            ):
                raise RuntimeError(f"Invalid native frame timing sample: {timing}")
            result[key]["frame_timing"] = sample
    return result


def review_table(report):
    rows = [
        "# Ruin Garden review",
        "",
        f"Run status **{report['status']}**. [Full measurements](report.json)",
        "",
        (
            "| Case | Rock gap (mm) | Stem to rock (mm) | Rock route | Window route "
            "| Garden triangles | Via build |"
        ),
        "| --- | ---: | ---: | --- | --- | ---: | --- |",
    ]
    entries = report["variants"]
    cases = {}
    for variant in VARIANTS:
        row = entries.get(variant, {})
        folder = variant
        name = variant.replace("-", " ").capitalize()
        if variant == "window-closed":
            folder = row.get("preview", {}).get("directory")
            row = row.get("preview", {})
            name = "Closed window diagnostic preview"
        if not row:
            continue
        cases[folder] = (name, row)
        geometry = row["geometry"]
        gap = geometry["rock_rendered_gap_m"] * 1000
        clearance = min(geometry["rock_shoot_rendered_clearance_m"].values()) * 1000
        rock_route = (
            "Through" if row["growth"]["rock"]["route"]["complete"] else "Stopped"
        )
        window_route = (
            "Through" if row["growth"]["window"]["route"]["complete"] else "Stopped"
        )
        triangles = next(
            model["triangles"] for model in row["models"] if model["id"] == "garden"
        )
        built = row.get("build")
        build = f"[{built['id'][:12]}]({folder}/built/manifest.json)" if built else "—"
        rows.append(
            f"| {name} | {gap:.1f} | {clearance:.1f} | {rock_route} | {window_route} "
            f"| {triangles:,} | {build} |"
        )

    if base := entries.get("base"):
        geometry = base["geometry"]
        angle = geometry["slope_tree_upper_leader_angle_deg"]
        distance = geometry["slope_tree_uphill_root_ground_gap_m"] * 1000
        rows.extend(
            (
                "",
                (
                    f"The uphill root gap is {distance:.1f} mm. The upper leader is "
                    f"{angle:.4f}° from vertical."
                ),
            )
        )
    if flat := report.get("slope_flat"):
        grade = base["geometry"]["slope_tree_rendered_grade_deg"]
        flat_grade = flat["geometry"]["slope_tree_rendered_grade_deg"]
        rows.extend(
            (
                "",
                f"The bank measures {grade:.2f}°. The flattened anchorage measures "
                f"{flat_grade:.2f}° with the same camera and tree seed. "
                "[Bank profile](base/views/slope_profile.png) · "
                "[Flat profile](slope-flat/views/slope_profile.png)",
            )
        )
    if blocked := entries.get("window-closed"):
        rows.extend(
            (
                "",
                f"{blocked['message']}. [Strict diagnostic](window-closed/diagnostic.json)",
            )
        )
    if reuse := report.get("reuse"):
        rows.extend(
            (
                "",
                (
                    f"The [scatter build](grove-256/built/manifest.json) places "
                    f"{reuse['instances']} instances from {reuse['unique_model_files']} model file."
                ),
            )
        )
    views = sorted(
        {view for _, entry in cases.values() for view in entry.get("views", {})}
    )
    if views:
        rows.extend(("", "## Fixed Godot views", ""))
        rows.append("| View | " + " | ".join(name for name, _ in cases.values()) + " |")
        rows.append("| --- | " + " | ".join("---" for _ in cases) + " |")
        for view in views:
            links = []
            for folder, (_, entry) in cases.items():
                frame = entry.get("views", {}).get(view)
                links.append(f"[PNG]({folder}/{frame['image']})" if frame else "—")
            rows.append(
                f"| {view.replace('_', ' ').capitalize()} | " + " | ".join(links) + " |"
            )
    timings = [
        (name, timing)
        for name, entry in cases.values()
        if (timing := entry.get("views", {}).get("overview", {}).get("frame_timing"))
    ]
    if timings:
        first = timings[0][1]
        rows.extend(
            (
                "",
                "## Native overview frame timing",
                "",
                (
                    f"Wall time between Godot frame post-draw signals over "
                    f"{first['interval_count']} intervals after {first['warmup_frames']} warmup frames. "
                    "The viewer requests disabled VSync and reports the active mode. "
                    "Measurements describe the cadence of the whole viewer."
                ),
                "",
                "| Case | Median (ms) | p95 (ms) | VSync |",
                "| --- | ---: | ---: | --- |",
            )
        )
        rows.extend(
            f"| {name} | {timing['median_ms']:.2f} | {timing['p95_ms']:.2f} | {timing['vsync_mode']} |"
            for name, timing in timings
        )
    return "\n".join(rows) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--review", action="store_true", help="Capture native Godot fixed views."
    )
    parser.add_argument(
        "--source-only",
        action="store_true",
        help="Write GLBs and source without invoking Via.",
    )
    args = parser.parse_args(argv)
    if args.source_only and args.review:
        parser.error("--source-only cannot be combined with --review")
    args.out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=args.out.resolve()))
    report = {
        "status": "started",
        "system": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "cpu_count": os.cpu_count(),
        },
        "review_settings": {"renderer": "Godot Forward+", "size": SIZE, "sun": SUN},
        "variants": {},
    }
    print(f"Vegetation demo output: {run}", flush=True)
    try:
        for variant in VARIANTS:
            folder = run / variant
            if variant == "window-closed":
                entry = expected_block(folder)
                report["variants"][variant] = entry
                preview = folder / "preview"
                entry["preview"] = generate_variant(preview, variant, diagnostic=True)
                entry["preview"]["directory"] = str(preview.relative_to(run))
            else:
                report["variants"][variant] = generate_variant(folder, variant)
        entries = report["variants"]
        report["geometry_changes"] = {
            variant: geometry_changes(entries["base"], entry.get("preview", entry))
            for variant, entry in entries.items()
            if variant != "base"
        }
        report["comparisons"] = compare_variants(entries)
        if not report["comparisons"]["all_passed"]:
            failed = ", ".join(
                key
                for key, passed in report["comparisons"].items()
                if not passed and key != "all_passed"
            )
            raise RuntimeError(f"Variant comparison failed: {failed}")
        if not args.source_only:
            via = executable(
                "VIA_BIN",
                "via",
                (str(ROOT / "target/debug/via"), str(ROOT / "target/release/via")),
            )
            targets = [
                (run / variant, entry)
                if variant != "window-closed"
                else (run / entry["preview"]["directory"], entry["preview"])
                for variant, entry in report["variants"].items()
            ]
            for folder, entry in targets:
                entry["build"] = build_variant(folder, via, folder / "logs")
            report["reuse"] = build_reuse(
                run, via, report["variants"]["base"]["models"]
            )
            report["status"] = "built"
            if args.review:
                godot = executable(
                    "GODOT", "godot", ("/Applications/Godot.app/Contents/MacOS/Godot",)
                )
                run_command([godot, "--version"], run / "godot-version.log")
                version = (
                    (run / "godot-version.log").read_text(encoding="utf-8").strip()
                )
                pinned = (
                    (ROOT / "engines/godot/GODOT_VERSION")
                    .read_text(encoding="utf-8")
                    .strip()
                )
                if not version.startswith(pinned):
                    raise RuntimeError(
                        f"Godot {version} does not match Via's pin ({pinned})"
                    )
                report["review_settings"]["godot_version"] = version
                for folder, entry in targets:
                    entry["views"] = capture(
                        folder, godot, entry["cameras"], folder / "logs"
                    )
                flat_folder = run / "slope-flat"
                flat = generate_variant(
                    flat_folder, "base", height_at=art.flat_basal_height
                )
                flat["build"] = build_variant(flat_folder, via, flat_folder / "logs")
                profile = [c for c in flat["cameras"] if c["id"] == "slope_profile"]
                flat["views"] = capture(
                    flat_folder, godot, profile, flat_folder / "logs"
                )
                report["slope_flat"] = flat
                report["status"] = "rendered"
        else:
            report["status"] = "authored"
    except (OSError, RuntimeError, ValueError) as failure:
        report["status"] = "failed"
        report["error"] = str(failure)
        print(f"Vegetation demo: {failure}", file=sys.stderr)
    write_json(run / "report.json", report)
    write_text(run / "report.md", review_table(report))
    return int(report["status"] == "failed")


def build_reuse(run, via, models):
    folder = run / "grove-256"
    folder.mkdir()
    prototype = next(model for model in models if model["id"] == "grove_tree")
    model_path = folder / prototype["file"]
    model_path.parent.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(run / "base" / prototype["file"], model_path)
    write_text(folder / "pack.toml", pack_text([prototype], stress=True))
    write_text(folder / "world.toml", world_text([prototype], [], stress=True))
    result = build_variant(folder, via, folder / "logs")
    if (result["instances"], result["unique_model_files"]) != (GROVE_COUNT, 1):
        raise RuntimeError(
            f"Scatter expected {GROVE_COUNT} instances from one file: {result}"
        )
    return result


if __name__ == "__main__":
    sys.exit(main())
