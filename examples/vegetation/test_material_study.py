"""Contracts for the independent vegetation material study."""

import json
import tempfile
import unittest
from pathlib import Path

import tomllib
from material_study import SWATCH_ASSET, main


class MaterialStudy(unittest.TestCase):
    def test_source_only_writes_an_independent_via_asset(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            self.assertEqual(main(["--out", directory, "--source-only"]), 0)
            (run,) = output.iterdir()
            report = json.loads((run / "report.json").read_text())
            self.assertEqual(set(report["specimens"]), {"swatches"})
            folder = run / "swatches"
            pack = tomllib.loads((folder / "pack.toml").read_text())
            world = tomllib.loads((folder / "world.toml").read_text())
            self.assertEqual(world["instance"]["specimen"]["asset"], SWATCH_ASSET)
            payload = (folder / pack["asset"][SWATCH_ASSET]["file"]).read_bytes()
            end = 20 + int.from_bytes(payload[12:16], "little")
            gltf = json.loads(payload[20:end])
            surfaces = {}
            for primitive in gltf["meshes"][0]["primitives"]:
                feature = primitive["extras"]["feature"]
                if feature == "cylinder-cap":
                    continue
                material = gltf["materials"][primitive["material"]]
                self.assertIn("TEXCOORD_0", primitive["attributes"])
                texture = material["pbrMetallicRoughness"]["baseColorTexture"]["index"]
                source = gltf["textures"][texture]["source"]
                self.assertEqual(gltf["images"][source]["mimeType"], "image/png")
                surfaces[feature] = material.get("alphaMode", "OPAQUE")
            self.assertEqual(
                surfaces,
                {
                    "bark-cylinder": "OPAQUE",
                    "folded-cards": "MASK",
                    "leaf-tissue-blade": "OPAQUE",
                },
            )
