"""Focused native integration tests. Set VIA_TEST_EXE and VIA_TEST_SOURCE."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import tomllib

from .author import (
    CavernError,
    author,
    pack_writer,
    point_in_frame,
    read_column,
    write_model,
)
from lib.land.caverns.plan import build_plan

EXE = os.environ.get("VIA_TEST_EXE")
SOURCE = os.environ.get("VIA_TEST_SOURCE")
HOST = """\
name = "test_cavern"
extent = [0, 0, 130, 130]
resolution = 0.5
include = ["land"]
pack = "host_pack.toml"

[field.height]
role = "surface"
base = 0

[feature.approach]
path = [[40, 40], [50, 40]]

[instance.prop]
asset = "prop"
at = [10, 36]
"""
RECIPE = """\
[feature.cave]
kind = "cavern"
on = "approach.end"
layout = "low_entry_chamber"
section = "fitted"
landmark = "prop"
"""
BASE_PACK = """\
[asset.prop]
primitive = "box"
size = [1, 1, 1]
collision = "box"

[asset.fitted]
file = "fitted.glb"
pivot = "origin"
solidity = "none"
collision = "mesh"
"""


@unittest.skipUnless(EXE and SOURCE, "set VIA_TEST_EXE and VIA_TEST_SOURCE")
class ViaCavernTest(unittest.TestCase):
    def test_native_pack_and_fitted_section(self):
        via = Path(SOURCE)
        packgen = via / "tools" / "packgen" / "packgen.py"
        config = {"via": EXE, "libraries": [via / "lib"], "packgen": packgen}
        with tempfile.TemporaryDirectory() as scratch:
            work = Path(scratch)
            world = work / "world.toml"
            recipe = work / "cave.toml"
            base_pack = work / "host_pack.toml"
            model = work / "fitted.glb"
            out = work / "out"
            world.write_text(HOST)
            recipe.write_text(RECIPE)
            base_pack.write_text(BASE_PACK)
            plan = build_plan("low_entry_chamber")
            markers = {
                key: value
                for key, value in plan["mounts"].items()
                if key
                in {
                    "left_jamb",
                    "right_jamb",
                    "crown",
                    "seam_left",
                    "seam_right",
                    "seam_crown",
                }
            }
            write_model(
                model, {"mouth": plan["meshes"]["mouth"]}, markers, pack_writer(packgen)
            )

            author(world, recipe, out, **config)
            manifest_file = out / "manifest.json"
            before = manifest_file.read_bytes()
            manifest = json.loads(before)
            receipt = json.loads(out.with_name(out.name + ".caverns.json").read_text())
            self.assertEqual(90, receipt["features"]["cave"]["bearing"])
            self.assertEqual([50, 40, 0], receipt["features"]["cave"]["anchor"])
            columns = out / "instances"
            names = (columns / "names.txt").read_text().splitlines()
            landmark = names.index("cave_landmark_prop")
            self.assertAlmostEqual(
                2.965, read_column(columns / "z.npy", "<f")[landmark], places=4
            )
            self.assertIn("prop", manifest["assets"])
            self.assertIn("fitted", manifest["assets"])
            self.assertNotIn("cavern_cave_mouth", manifest["assets"])
            root = out / manifest["locations"]["pack_root"]
            for asset in ("fitted", "cavern_cave_shell"):
                for metadata in manifest["assets"][asset]["files"]:
                    self.assertTrue((root / metadata["path"]).is_file())
            self.assertNotIn(b".cavern-work-", before)
            self.assertNotIn(b".cavern-build-", before)

            author(world, recipe, out, **config)
            self.assertEqual(before, manifest_file.read_bytes())
            recipe.write_text(RECIPE + "width = 5\n")
            with self.assertRaisesRegex(CavernError, "cavern.section_mismatch"):
                author(world, recipe, out, **config)
            self.assertEqual(before, manifest_file.read_bytes())

            self.assertEqual(world.read_text(), HOST)
            self.assertEqual(base_pack.read_text(), BASE_PACK)

    def test_native_profile_edit(self):
        source = Path(SOURCE)
        config = {
            "via": EXE,
            "libraries": [source / "lib"],
            "packgen": source / "tools" / "packgen" / "packgen.py",
        }
        recipe_text = RECIPE.split("section =", 1)[0]
        edit = "profile_edits = [{at = 12, radius = 5, ceiling_drop = 4, right_inset = 2}]\n"
        with tempfile.TemporaryDirectory() as scratch:
            work = Path(scratch)
            world = work / "world.toml"
            recipe = work / "cave.toml"
            out = work / "out"
            receipt_path = out.with_suffix(".caverns.json")
            host = HOST.split("[instance.prop]", 1)[0]
            host = host.replace('pack = "host_pack.toml"\n', "")
            world.write_text(
                host.replace("base = 0", 'base = "= 4 * smoothstep(59, 61, x)"')
            )
            recipe.write_text(recipe_text)

            # East-facing placement: local right points south in the host.
            anchor = [50, 40, 0]
            local_points = [(5.25, 11.75), (0.25, 11.75), (0.25, 3.25), (0.25, 22.25)]
            query = work / "points.json"
            points = [point_in_frame(point, anchor, 90) for point in local_points]
            query.write_text(
                json.dumps(
                    dict(
                        zip(
                            ("x", "y"),
                            (
                                [round(axis * 1000) for axis in row]
                                for row in zip(*points)
                            ),
                            strict=True,
                        )
                    )
                )
            )
            report = work / "surfaces.json"

            def read_build():
                receipt = json.loads(receipt_path.read_text())
                change = work / receipt["change"]
                subprocess.run(
                    [
                        EXE,
                        "query",
                        world,
                        "surfaces_at",
                        "--lib",
                        source / "lib",
                        "--change",
                        change,
                        "--in",
                        query,
                        "--out",
                        report,
                    ],
                    check=True,
                )
                columns = json.loads(report.read_text())
                surfaces = [{} for _ in points]
                for index, name, z in zip(
                    columns["point"], columns["surface"], columns["z"], strict=True
                ):
                    surfaces[index][name] = z
                return (
                    receipt["features"]["cave"],
                    surfaces,
                    tomllib.loads(change.read_text()),
                )

            def asset_digests():
                manifest = json.loads((out / "manifest.json").read_text())
                digests = {}
                for part in ("mouth", "shell", "end", "ramp_mesh"):
                    asset = manifest["assets"][f"cavern_cave_{part}"]
                    self.assertEqual("mesh", asset["collision"])
                    digests[part] = asset["files"][0]["digest"]
                return digests

            def terrain_cuts():
                mask = read_column(out / "fields" / "height.cut.npy", "<B")
                quads_across = 260  # 130 m world at 0.5 m spacing.
                return [
                    mask[int(y / 0.5) * quads_across + int(x / 0.5)] for x, y in points
                ]

            author(world, recipe, out, **config)
            base, before_surfaces, base_change = read_build()
            before_assets, before_cuts = asset_digests(), terrain_cuts()
            recipe.write_text(recipe_text + edit)
            author(world, recipe, out, **config)
            revised, after_surfaces, edited_change = read_build()
            after_assets, after_cuts = asset_digests(), terrain_cuts()
            self.assertEqual([1, 1, 1, 1], before_cuts)
            self.assertEqual([0, 0, 1, 1], after_cuts)
            for part in ("mouth", "end", "ramp_mesh"):
                self.assertEqual(before_assets[part], after_assets[part])
            self.assertNotEqual(before_assets["shell"], after_assets["shell"])
            self.assertEqual(anchor, revised["anchor"])
            self.assertEqual(90, revised["bearing"])
            for field in ("mounts", "skylight", "approach_cut", "links"):
                self.assertEqual(base[field], revised[field])

            floor = "cave_floor.grade"
            self.assertIn(floor, before_surfaces[0])
            self.assertNotIn(floor, after_surfaces[0])
            band_prefix = "cave_terrain_band_"
            self.assertTrue(
                any(name.startswith(band_prefix) for name in before_surfaces[0])
            )
            self.assertFalse(
                any(name.startswith(band_prefix) for name in after_surfaces[0])
            )

            # Subdivision may assign different IDs to spatially equivalent bands.
            def cut_height(rows, change):
                bands = [
                    change["feature"][name.removesuffix(".grade")]
                    for name in rows
                    if name.startswith(band_prefix)
                ]
                self.assertEqual(1, len(bands))
                return bands[0]["level"] + bands[0]["headroom"]

            for index in (1, 2, 3):
                self.assertEqual(
                    before_surfaces[index][floor], after_surfaces[index][floor]
                )
                baseline_height = cut_height(before_surfaces[index], base_change)
                edited_height = cut_height(after_surfaces[index], edited_change)
                if index == 1:
                    self.assertLess(edited_height, baseline_height)
                else:
                    self.assertEqual(edited_height, baseline_height)

            meetings = json.loads((out / "meets.json").read_text())["meets"]
            gaps = {row["a"]: row["gap"] for row in meetings}
            for name in ("cave_entry_walk", "cave_ramp"):
                for end in ("start", "end"):
                    self.assertEqual(0, gaps[f"{name}.{end}"])

            manifest = out / "manifest.json"
            published = manifest.read_bytes(), receipt_path.read_bytes()
            recipe.write_text(
                recipe_text + edit.replace("ceiling_drop = 4", "ceiling_drop = 100")
            )
            with self.assertRaisesRegex(ValueError, "profile_edit"):
                author(world, recipe, out, **config)
            self.assertEqual(
                published, (manifest.read_bytes(), receipt_path.read_bytes())
            )


if __name__ == "__main__":
    unittest.main()
