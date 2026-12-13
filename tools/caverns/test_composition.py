"""Exercise two cavern frames through the public command-line authoring path."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EXE = os.environ.get("VIA_TEST_EXE")
SOURCE = os.environ.get("VIA_TEST_SOURCE")
AUTHOR = Path(__file__).with_name("author.py").resolve()

HOST = """\
name = "cavern_frame_pair"
extent = [0, 0, 180, 150]
resolution = 0.5
include = ["land"]

[field.height]
role = "surface"
base = 0

[feature.north_gate]
path = [[34, 20], [34, 30]]

[feature.east_gate]
path = [[99, 90], [110, 90]]
"""
CHAMBER = """\
[feature.gallery]
kind = "cavern"
on = "north_gate.end"
layout = "low_entry_chamber"
"""
CLEFT = """\
[feature.ravine]
kind = "cavern"
on = "east_gate.end"
layout = "opposed_ledges"
"""


def _records(path):
    return json.loads(path.with_name(f"{path.name}.caverns.json").read_text())[
        "features"
    ]


def _payload(output, manifest, record):
    pack = output / manifest["locations"]["pack_root"]
    names = (output / manifest["instances"]["names"]).read_text().splitlines()
    instance_ids = set(record["instances"])
    assets = {
        asset
        for chunk in manifest["chunks"]
        for asset, (first, count) in chunk["instances"].items()
        if instance_ids.intersection(names[first : first + count])
    }
    asset_files = {
        file["path"]: (pack / file["path"]).read_bytes()
        for asset in assets
        for file in manifest["assets"][asset]["files"]
    }
    walks = {walk["surface"] for walk in record["walks"].values()}
    native_walk_files = {
        mesh["name"]: (output / mesh["file"]).read_bytes()
        for mesh in manifest["meshes"]
        if mesh["name"] in walks
    }
    return asset_files, native_walk_files


@unittest.skipUnless(EXE and SOURCE, "set VIA_TEST_EXE and VIA_TEST_SOURCE")
class CavernComposition(unittest.TestCase):
    def test_two_frames_edit_isolation_and_overlap_refusal(self):
        source = Path(SOURCE).resolve()
        with tempfile.TemporaryDirectory() as scratch:
            work = Path(scratch)
            world = work / "world.toml"
            recipe = work / "recipe.toml"
            output = work / "pair"
            manifest_file = output / "manifest.json"
            receipt_file = output.with_name("pair.caverns.json")
            world.write_text(HOST)
            command = [
                sys.executable,
                "-I",
                str(AUTHOR),
                str(world),
                str(recipe),
                "--via",
                EXE,
                "--out",
                str(output),
                "--lib",
                str(source / "lib"),
            ]

            recipe.write_text(f"{CHAMBER}\n{CLEFT}")
            result = subprocess.run(
                command, capture_output=True, text=True, check=False
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            records = _records(output)
            chamber, cleft = records["gallery"], records["ravine"]
            self.assertEqual(chamber["anchor"], [34, 30, 0])
            self.assertEqual(chamber["bearing"], 0)
            self.assertEqual(chamber["mounts"]["landmark"], [36.5, 63, 3])
            self.assertEqual(cleft["anchor"], [110, 90, 0])
            self.assertEqual(cleft["bearing"], 90)
            self.assertEqual(cleft["mounts"]["landmark"], [134, 100.4, 3])
            self.assertEqual(cleft["mounts"]["opposed"], [134, 80.5, 3.95])
            manifest = json.loads(manifest_file.read_text())
            chamber_assets, chamber_walks = _payload(output, manifest, chamber)
            cleft_assets, cleft_walks = _payload(output, manifest, cleft)
            self.assertEqual(len(chamber_assets), 4)
            self.assertEqual(len(chamber_walks), 3)
            self.assertEqual(len(cleft_assets), 4)
            self.assertEqual(len(cleft_walks), 4)

            recipe.write_text(f"{CHAMBER}width = 6\n\n{CLEFT}")
            result = subprocess.run(
                command, capture_output=True, text=True, check=False
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            edited = _records(output)
            self.assertEqual(edited["ravine"], cleft)
            self.assertNotEqual(edited["gallery"], chamber)
            self.assertEqual(edited["gallery"]["mounts"]["right_jamb"], [37, 30, 0])
            edited_manifest = json.loads(manifest_file.read_text())
            self.assertEqual(
                _payload(output, edited_manifest, edited["ravine"]),
                (cleft_assets, cleft_walks),
            )
            self.assertNotEqual(
                _payload(output, edited_manifest, edited["gallery"]),
                (chamber_assets, chamber_walks),
            )
            before_refusal = (manifest_file.read_bytes(), receipt_file.read_bytes())

            recipe.write_text(
                f"{CHAMBER}\n{CLEFT.replace('east_gate.end', 'north_gate.end')}"
            )
            result = subprocess.run(
                command, capture_output=True, text=True, check=False
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(
                "cavern.overlap: 'ravine' intersects the plan bounds of 'gallery'",
                result.stderr,
            )
            self.assertEqual(
                before_refusal, (manifest_file.read_bytes(), receipt_file.read_bytes())
            )
            self.assertEqual(world.read_text(), HOST)


if __name__ == "__main__":
    unittest.main()
