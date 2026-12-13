"""Lower cavern intentions to a native Via change, pack and checked build."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if not __package__:
    # Both the checkout and the install keep the planner under the same root.
    sys.path.insert(0, str(ROOT))

from lib.land.caverns.plan import build_plan

ID = re.compile(r"[a-z][a-z0-9_]*\Z")
OPTIONS = {
    "kind",
    "on",
    "layout",
    "heading",
    "width",
    "ledge_height",
    "skylight_offset",
    "ramp",
    "seed",
    "section",
    "landmark",
    "profile_edits",
}
DEFAULTS = {
    "width": 4.0,
    "ledge_height": 3.0,
    "skylight_offset": 0.0,
    "ramp": True,
    "seed": 0,
}


class CavernError(ValueError):
    pass


def read_toml(path):
    with path.open("rb") as stream:
        return tomllib.load(stream)


def relative(path, directory):
    return Path(os.path.relpath(path, directory)).as_posix()


def value(item):
    if isinstance(item, dict):
        return (
            "{ "
            + ", ".join(f"{value(key)} = {value(val)}" for key, val in item.items())
            + " }"
        )
    if isinstance(item, (tuple, list)):
        return "[" + ", ".join(map(value, item)) + "]"
    if isinstance(item, float) and not math.isfinite(item):
        raise CavernError("cavern.number: dimensions and bearings must be finite")
    return json.dumps(item, ensure_ascii=False, allow_nan=False)


def write_tables(path, root, sections):
    lines = [f"{key} = {value(val)}" for key, val in root.items()]
    for section, tables in sections.items():
        for key, table in tables.items():
            lines.append(f"\n[{section}.{value(key)}]")
            lines.extend(f"{attr} = {value(val)}" for attr, val in table.items())
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_via(via, *args, capture=False):
    result = subprocess.run(
        [via, *map(str, args)],
        check=False,
        text=True,
        stdout=subprocess.PIPE if capture else None,
    )
    if result.returncode:
        raise CavernError(
            f"cavern.via: via {args[0]} exited with status {result.returncode}"
        )
    return result.stdout


def locate_pack(name, world, roots):
    if not name:
        return None
    if name.endswith(".toml") or "/" in name:
        return Path(os.path.abspath(world.parent / name))
    for root in roots:
        candidate = root / "packs" / (name + ".toml")
        if candidate.is_file():
            return candidate
    raise CavernError(
        f"cavern.pack: cannot locate {name!r}; pass its library root with --lib"
    )


def merge_pack(base, output, working, assets, *, destination, probe=None):
    sections = read_toml(base) if base else {}
    base_root = (
        Path(os.path.abspath(base.parent / sections.pop("root", ".")))
        if base
        else working
    )
    common = Path(os.path.commonpath([base_root, working]))
    defaults = sections.pop("defaults", {})
    for table in sections.get("include", {}).values():
        target = Path(os.path.abspath(base.parent / table["pack"]))
        table["pack"] = relative(target, output.parent)
    for table in (
        *sections.get("asset", {}).values(),
        *sections.get("material", {}).values(),
    ):
        if "file" in table:
            table["file"] = relative(base_root / table["file"], common)
        if "detail" in table:
            table["detail"] = [
                relative(base_root / entry, common) for entry in table["detail"]
            ]
    host_assets = sections.get("asset", {})
    kit_assets = {}
    for asset, file in assets.items():
        if asset in host_assets:
            raise CavernError(
                f"cavern.id_clash: generated asset {asset!r} exists in the host pack"
            )
        kit_assets[asset.removeprefix("cavern_")] = {
            "file": relative(file, working),
            "front": "+z",
            "up": "+y",
            "pivot": "origin",
            "solidity": "none",
            "collision": "mesh",
            "sink": 0,
            "colour": [1, 1, 1],
            "params": {},
        }
    if probe:
        kit_assets[probe.removeprefix("cavern_")] = {
            "primitive": "box",
            "size": [0.1, 0.1, 0.1],
            "solidity": "none",
            "collision": "none",
            "sink": 0,
        }
    kit = output.with_name("cavern_models.toml")
    includes = sections.setdefault("include", {})
    if "cavern" in includes:
        raise CavernError(
            "cavern.id_clash: host pack already uses the reserved include prefix cavern"
        )
    includes["cavern"] = {"pack": kit.name}
    write_tables(destination.with_name(kit.name), {}, {"asset": kit_assets})
    write_tables(
        destination,
        {"root": relative(common, output.parent), "defaults": defaults},
        sections,
    )


def anchor_placement(spec):
    anchor = spec["on"]
    if isinstance(anchor, str):
        anchor = {"ref": anchor}
    if (
        not isinstance(anchor, dict)
        or "ref" not in anchor
        or anchor.keys() - {"ref", "t", "offset"}
    ):
        raise CavernError(
            "cavern.anchor: use a named host point, mount, path end or path fraction"
        )
    return {"on": anchor, "face": spec.get("heading", "along")}


def read_column(path, format_code):
    data = path.read_bytes()
    if data[:8] != b"\x93NUMPY\x01\x00":
        raise CavernError(f"cavern.build_format: invalid Via column {path.name}")
    header_length = struct.unpack_from("<H", data, 8)[0]
    return [
        item[0] for item in struct.iter_unpack(format_code, data[10 + header_length :])
    ]


def anchor_frames(native, probes):
    columns = native / "instances"
    names = (columns / "names.txt").read_text().splitlines()
    x = read_column(columns / "x.npy", "<i")
    y = read_column(columns / "y.npy", "<i")
    z = read_column(columns / "z.npy", "<f")
    face = read_column(columns / "face.npy", "<i")
    by_name = {
        name: ([east / 1000, north / 1000, up], bearing / 1000)
        for name, east, north, up, bearing in zip(names, x, y, z, face, strict=True)
    }
    if set(probes.values()) - by_name.keys():
        raise CavernError(
            "cavern.anchor: Via did not place every resolved anchor probe"
        )
    return {key: by_name[name] for key, name in probes.items()}


def point_in_frame(point, origin, bearing):
    x, y = point[:2]
    angle = math.radians(bearing)
    a, b = math.cos(angle), math.sin(angle)
    position = [
        round(origin[0] + a * x + b * y, 3),
        round(origin[1] - b * x + a * y, 3),
    ]
    if len(point) == 3:
        position.append(round(origin[2] + point[2], 3))
    return position


def pack_writer(path):
    spec = importlib.util.spec_from_file_location("via_cavern_packgen", path)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module.glb


def coordinates(vertex):
    x, y, z = vertex
    return -x, z, y


def write_model(path, meshes, mounts, glb):
    parts = []
    for name, (vertices, triangles) in meshes.items():
        vertices = list(map(coordinates, vertices))
        parts.append(
            (
                "stone" if "ramp" not in name else "slate",
                [
                    tuple(vertices[index] for index in triangle)
                    for triangle in triangles
                ],
            )
        )
    data = glb(
        parts, [(name, coordinates(point), 0.0) for name, point in mounts.items()]
    )
    path.write_bytes(matte_model(data))


def matte_model(data):
    """Keep packgen geometry and mounts, replacing its starter-grid materials."""
    header_length = struct.unpack_from("<I", data, 12)[0]
    document = json.loads(data[20 : 20 + header_length])
    binary = data[20 + header_length :]
    for material in document["materials"]:
        pbr = material["pbrMetallicRoughness"]
        pbr.pop("baseColorTexture", None)
        pbr["baseColorFactor"] = (
            [0.30, 0.27, 0.23, 1.0]
            if material["name"] == "stone"
            else [0.36, 0.31, 0.26, 1.0]
        )
        pbr["roughnessFactor"] = 0.97
    for key in ("textures", "images", "samplers"):
        document.pop(key, None)
    header = json.dumps(document, sort_keys=True, separators=(",", ":")).encode()
    header += b" " * (-len(header) % 4)
    return (
        struct.pack("<III", 0x46546C67, 2, 20 + len(header) + len(binary))
        + struct.pack("<II", len(header), 0x4E4F534A)
        + header
        + binary
    )


def recipe_plans(recipe):
    document = read_toml(recipe)
    if set(document) != {"feature"} or not document["feature"]:
        raise CavernError("cavern.recipe: expected at least one [feature.<id>]")
    for key, spec in sorted(document["feature"].items()):
        if not ID.fullmatch(key) or spec.get("kind") != "cavern" or set(spec) - OPTIONS:
            raise CavernError(f"cavern.recipe: invalid id, kind or keys for {key!r}")
        if not {"layout", "on"} <= spec.keys():
            raise CavernError(f"cavern.recipe: {key!r} requires layout and on")
        config = {
            option: spec.get(option, fallback) for option, fallback in DEFAULTS.items()
        }
        for option in ("width", "ledge_height", "skylight_offset"):
            if type(config[option]) not in (int, float) or not math.isfinite(
                config[option]
            ):
                raise CavernError(f"cavern.recipe: {option} must be a finite number")
        if type(config["ramp"]) is not bool or type(config["seed"]) is not int:
            raise CavernError(
                "cavern.recipe: ramp must be a boolean and seed an integer"
            )
        if "profile_edits" in spec:
            config["profile_edits"] = spec["profile_edits"]
        yield key, spec, build_plan(spec["layout"], **config)


def section_fit(asset, plan, pack_facts):
    if not isinstance(asset, str) or asset not in pack_facts:
        raise CavernError(
            f"cavern.section_missing: {asset!r} is absent from the host pack"
        )
    facts = pack_facts[asset]
    mouth = plan["mouth_profile"]
    seam = plan["section_profile"]
    sockets = {
        "left_jamb": mouth[0],
        "right_jamb": mouth[-1],
        "seam_left": seam[0],
        "seam_right": seam[-1],
        "crown": max(mouth, key=lambda point: point[2]),
        "seam_crown": max(seam, key=lambda point: point[2]),
    }
    if (
        facts["source"] != "model"
        or facts["pivot"] != "origin"
        or facts["collision"] != "mesh"
        or facts["sink"]
    ):
        raise CavernError(
            f"cavern.section_facts: {asset!r} requires a model "
            "with origin pivot, mesh collision and zero sink"
        )
    for name, expected in sockets.items():
        mount = facts["mounts"].get(name)
        actual = [*mount["at"], mount.get("rise", 0)] if mount else None
        if actual is None or math.dist(expected, actual) > 0.015:
            expected = [round(axis, 3) for axis in expected]
            raise CavernError(
                f"cavern.section_mismatch: {asset}.{name}: expected {expected} m, "
                f"found {actual}; tolerance 0.015 m"
            )


def lower(
    key, spec, plan, origin, bearing, working, glb, pack_facts, extent, max_height
):
    def position(local):
        return point_in_frame(local, origin, bearing)

    feature, instance, assets = {}, {}, {}
    floor = key + "_floor.grade"
    local_walks = {walk["id"]: walk for walk in plan["walks"]}
    entry_cut = [position(point) for point in plan["approach_cut"]]
    feature[key] = {"on": anchor_placement(spec)["on"]}
    aperture_depth = max(max_height - origin[2] + 1.0, 1.0)
    chamber = spec["layout"] == "low_entry_chamber"
    for walk_id, walk in local_walks.items():
        name = key + "_" + walk_id
        if "polygon" in walk:
            feature[name] = {
                "kind": "cavern_recipe_shelf",
                "region": [position(point) for point in walk["polygon"]],
                "level": round(origin[2] + walk["level"] - 0.035, 3),
            }
            if not chamber:
                feature[name].update(
                    kind="cavern_recipe_floor", headroom=aperture_depth
                )
        else:
            start, finish = walk["path"]
            start_name, finish_name = name + "_foot", name + "_head"
            feature[start_name] = {"at": position(start), "surface": floor}
            feature[finish_name] = {
                "at": position(finish),
                "surface": key + "_shelf.grade",
            }
            feature[name] = {
                "kind": "cavern_recipe_ramp",
                "path": [position(point) for point in walk["path"][1:-1]],
                "width": walk["width"],
                "z0": round(origin[2] + walk["z0"] - 0.035, 3),
                "z1": round(origin[2] + walk["z1"] - 0.035, 3),
                "starts_at": start_name,
                "ends_at": finish_name,
            }
    for index, band in enumerate(plan.get("terrain_bands", [])):
        feature[f"{key}_terrain_band_{index:02}"] = {
            "kind": "cavern_recipe_aperture",
            "region": [position(point) for point in band["polygon"]],
            "level": round(origin[2] - 0.09, 3),
            "headroom": band["ceiling"] + 0.09,
        }
    contact = key + "_entry_contact"
    feature[contact] = {"at": position((0, 1.0)), "surface": floor}
    feature[key + "_entry_walk"] = {
        "kind": "cavern_recipe_ramp",
        "path": [],
        "width": 0.8,
        "z0": round(origin[2], 3),
        "z1": round(origin[2] - 0.035, 3),
        "starts_at": key,
        "ends_at": contact,
    }
    skylight = [position(point) for point in plan["skylight"]]
    if skylight:
        feature[key + "_skylight"] = {
            "kind": "cavern_recipe_aperture",
            "region": skylight,
            "level": round(origin[2] - 0.1, 3),
            "headroom": aperture_depth,
        }

    mounts = {name: position(point) for name, point in plan["mounts"].items()}
    views = {
        name: {label: position(point) for label, point in view.items()}
        for name, view in plan["views"].items()
    }
    for name, view in views.items():
        feature[f"{key}_{name}_view"] = {
            "kind": "cavern_recipe_view",
            "at": view["eye"][:2],
            **view,
        }
    for name, at in mounts.items():
        if name not in {"mouth", "landmark", "shelf", "opposed", "end"}:
            continue
        landing = (
            "shelf"
            if name == "landmark"
            else name
            if name in {"shelf", "opposed"}
            else "floor"
        )
        if name == "end" and chamber:
            landing = "shelf"
        feature[key + "_" + name + "_station"] = {
            "at": at[:2],
            "surface": f"{key}_{landing}.grade",
        }

    for part, mesh in plan["meshes"].items():
        name = key + ("_ramp_mesh" if part == "ramp" else "_" + part)
        asset = "cavern_" + name
        if part == "mouth" and "section" in spec:
            asset = spec["section"]
            section_fit(asset, plan, pack_facts)
        else:
            file = working / (asset + ".glb")
            markers = (
                {
                    ("terminal" if name == "end" else name): point
                    for name, point in plan["mounts"].items()
                }
                if part == "shell"
                else {}
            )
            write_model(file, {part: mesh}, markers, glb)
            assets[asset] = file
        instance[name] = {"asset": asset, **anchor_placement(spec)}

    if "landmark" in spec:
        landmark = spec["landmark"]
        if not isinstance(landmark, str) or landmark not in pack_facts:
            raise CavernError(
                f"cavern.landmark_missing: {landmark!r} is absent from the host pack"
            )
        instance[key + "_landmark_prop"] = {
            "asset": landmark,
            "at": mounts["landmark"][:2],
            "surface": key + "_shelf.grade",
            "face": bearing,
        }

    vertices = [position(p) for verts, _ in plan["meshes"].values() for p in verts]
    if any(
        not (extent[0] <= x <= extent[2] and extent[1] <= y <= extent[3])
        for x, y, _ in vertices
    ):
        raise CavernError(f"cavern.extent: {key!r} extends outside the world")
    bounds = [
        min(p[0] for p in vertices),
        min(p[1] for p in vertices),
        max(p[0] for p in vertices),
        max(p[1] for p in vertices),
    ]
    walk_receipt = {}
    for walk_id, walk in local_walks.items():
        shape_key = "polygon" if "polygon" in walk else "path"
        shape = [position(point) for point in walk[shape_key]]
        walk_receipt[walk_id] = {
            **walk,
            shape_key: shape,
            "surface": f"{key}_{walk_id}.grade",
        }
    receipt = {
        "on": spec["on"],
        "anchor": origin,
        "bearing": bearing,
        "layout": spec["layout"],
        "mounts": mounts,
        "views": views,
        "walks": walk_receipt,
        "links": plan["links"],
        "skylight": skylight,
        "approach_cut": entry_cut,
        "bounds": bounds,
        "instances": list(instance),
    }
    return feature, instance, assets, receipt


def publish(build, receipt, out, previous):
    destination = out.with_name(out.name + ".caverns.json")
    lock = out.with_name(out.name + ".publishing")
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise CavernError(
            f"cavern.out: another invocation is publishing {out}"
        ) from error
    try:
        if out.exists():
            if not (destination.is_file() and (out / "manifest.json").is_file()):
                raise CavernError(f"cavern.out: {out} exists and is not a cavern build")
            out.rename(previous)
        try:
            build.rename(out)
            receipt.replace(destination)
        except OSError:
            if out.exists():
                out.rename(build)
            if previous.exists():
                previous.rename(out)
            raise
    finally:
        lock.rmdir()


def author(world, recipe, out, *, via, libraries, packgen, changes=()):
    plans = list(recipe_plans(recipe))
    library = Path(__file__).resolve().parents[2]
    libraries = list(dict.fromkeys([*(root.resolve() for root in libraries), library]))
    options = [item for root in libraries for item in ("--lib", root)]
    for change in changes:
        if "pack" in read_toml(change):
            raise CavernError(
                "cavern.pack_change: set the host pack in the world before authoring"
            )
        options.extend(("--change", change))
    merged = json.loads(run_via(via, "merge", world, *options, capture=True))
    if "land" not in merged.get("include", []):
        raise CavernError('cavern.include: add "land" to the host world include list')
    env_roots = [
        Path(item) for item in os.environ.get("VIA_LIB", "").split(os.pathsep) if item
    ]
    exe = shutil.which(via)
    shipped = Path(exe).resolve().parent.parent / "lib" if exe else library
    roots = [world.parent / "lib", *libraries, *env_roots, shipped]
    base_pack = locate_pack(merged.get("pack"), world, roots)
    facts = {}
    if (
        any({"section", "landmark"} & spec.keys() for _, spec, _ in plans)
        and base_pack is not None
    ):
        rows = run_via(via, "pack", "list", base_pack, capture=True)
        facts = {asset["id"]: asset for asset in map(json.loads, rows.splitlines())}
    glb = pack_writer(packgen)
    out.parent.mkdir(parents=True, exist_ok=True)
    # Via records filesystem relationships permitted to climb above the build.
    # The staging build and the final build are siblings of the immutable input versions.
    with (
        tempfile.TemporaryDirectory(prefix=".cavern-work-", dir=out.parent) as temp,
        tempfile.TemporaryDirectory(
            prefix=".cavern-build-", dir=out.parent
        ) as staged_output,
    ):
        stage = Path(temp)
        native = stage / "native"
        probe_pack = stage / "anchors.pack.toml"
        probe_change = stage / "cavern_anchors.toml"
        probe_asset = "cavern_resolution_probe"
        probes = {key: f"cavern_{key}_probe" for key, _, _ in plans}
        instance_names = merged.get("instance", {})
        if set(probes.values()) & instance_names.keys():
            raise CavernError(
                "cavern.id_clash: a generated anchor probe conflicts with a host instance"
            )
        if base_pack and probe_asset in read_toml(base_pack).get("asset", {}):
            raise CavernError(
                "cavern.id_clash: host pack defines cavern_resolution_probe"
            )
        merge_pack(
            base_pack, probe_pack, stage, {}, destination=probe_pack, probe=probe_asset
        )
        write_tables(
            probe_change,
            {"pack": relative(probe_pack, world.parent)},
            {
                "instance": {
                    probes[key]: {"asset": probe_asset, **anchor_placement(spec)}
                    for key, spec, _ in plans
                },
            },
        )
        run_via(
            via,
            "build",
            world,
            *options,
            "--change",
            probe_change,
            "--out",
            native,
            "--store",
            stage / "store",
        )
        frames = anchor_frames(native, probes)
        host_features = {
            feature["name"]: feature
            for feature in json.loads((native / "features.json").read_text())[
                "features"
            ]
        }
        manifest = json.loads((native / "manifest.json").read_text())
        terrain_name = manifest.get("terrain")
        if not isinstance(terrain_name, str):
            terrain_name = next(
                (
                    key
                    for key, field in manifest["fields"].items()
                    if field.get("role") == "surface"
                ),
                None,
            )
        if terrain_name is None:
            raise CavernError("cavern.terrain: the host must deliver a terrain field")
        max_height = manifest["fields"][terrain_name]["max"]
        outdir = Path(staged_output)
        working = stage / "cavern_inputs"
        working.mkdir()
        change = working / "caverns.toml"
        generated_features, generated_instances, generated_assets, records = (
            {},
            {},
            {},
            {},
        )
        for key, spec, plan in plans:
            origin, bearing = frames[key]
            feature, instance, assets, receipt = lower(
                key,
                spec,
                plan,
                origin,
                bearing,
                working,
                glb,
                facts,
                merged["extent"],
                max_height,
            )
            collisions = feature.keys() & (
                generated_features.keys() | host_features.keys()
            )
            collisions |= instance.keys() & (
                generated_instances.keys() | merged.get("instance", {}).keys()
            )
            if collisions:
                raise CavernError(f"cavern.id_clash: {', '.join(sorted(collisions))}")
            a, b, c, d = receipt["bounds"]
            for other, entry in records.items():
                w, x, y, z = entry["bounds"]
                if a < y and c > w and b < z and d > x:
                    raise CavernError(
                        f"cavern.overlap: {key!r} intersects the plan bounds of {other!r}"
                    )
            generated_features.update(feature)
            generated_instances.update(instance)
            generated_assets.update(assets)
            records[key] = receipt
        lowered = {"feature": generated_features, "instance": generated_instances}
        signature = hashlib.sha256(Path(__file__).read_bytes())
        signature.update(json.dumps(lowered, sort_keys=True).encode())
        if base_pack:
            signature.update(str(base_pack).encode())
            signature.update(base_pack.read_bytes())
        for item in sorted(working.iterdir()):
            signature.update(item.name.encode())
            signature.update(item.read_bytes())
        editions = out.with_name(out.name + ".inputs")
        editions.mkdir(exist_ok=True)
        version = editions / signature.hexdigest()[:24]
        # Pack path fields are computed for publication even while the bytes are staged.
        pack = version / "pack.toml"
        assets = {name: version / file.name for name, file in generated_assets.items()}
        merge_pack(base_pack, pack, version, assets, destination=working / pack.name)
        write_tables(change, {"pack": relative(pack, world.parent)}, lowered)
        try:
            working.rename(version)
        except OSError:
            if not version.is_dir():
                raise
        try:
            run_via(
                via,
                "build",
                world,
                *options,
                "--change",
                version / change.name,
                "--out",
                outdir,
                "--store",
                stage / "store",
            )
            receipt = stage / "caverns.json"
            receipt.write_text(
                json.dumps(
                    {
                        "features": records,
                        "change": relative(version / change.name, out.parent),
                    },
                    indent=2,
                    sort_keys=True,
                )
                + "\n"
            )
            run_via(via, "check", outdir)
            # Keep previous generations so independent native builds retaining this pack can load.
            publish(outdir, receipt, out, stage / "previous")
        finally:
            for suffix in (".lock", ".run.json"):
                outdir.with_name(outdir.name + suffix).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("world", type=Path)
    parser.add_argument("recipe", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--via", default="via")
    parser.add_argument("--lib", type=Path, action="append", default=[])
    parser.add_argument("--change", type=Path, action="append", default=[])
    parser.add_argument(
        "--packgen", type=Path, help="path to Via's tools/packgen/packgen.py"
    )
    args = parser.parse_args()
    packgen = args.packgen or ROOT / "tools" / "packgen" / "packgen.py"
    try:
        if not packgen.is_file():
            raise CavernError(
                "cavern.packgen: pass Via's pack generator with --packgen"
            )
        author(
            args.world.resolve(),
            args.recipe.resolve(),
            args.out.resolve(),
            via=args.via,
            libraries=[path.resolve() for path in args.lib],
            packgen=packgen.resolve(),
            changes=[path.resolve() for path in args.change],
        )
    except (ValueError, TypeError, OSError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
