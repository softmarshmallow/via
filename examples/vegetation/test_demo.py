"""End-to-end source and build checks for the vegetation demonstration."""

import json
import os
import tempfile
import tomllib
import unittest
from pathlib import Path

import demo


def model_digests(record):
    return {entry["id"]: entry["sha256"] for entry in record["models"]}


class DemoTest(unittest.TestCase):
    def test_reproducible_source_and_variants(self):
        with tempfile.TemporaryDirectory() as destination:
            root = Path(destination)
            variants = {
                variant: demo.generate_variant(root / variant, variant)
                for variant in ("base", "rock-moved", "mosaic")
            }
            same = demo.generate_variant(root / "repeat", "base")
            base = variants["base"]
            self.assertEqual(model_digests(base), model_digests(same))
            for filename in ("world.toml", "pack.toml", "height.npy"):
                self.assertEqual(
                    (root / "base" / filename).read_bytes(),
                    (root / "repeat" / filename).read_bytes(),
                )
            pack = tomllib.loads(
                (root / "base" / "pack.toml").read_text(encoding="utf-8")
            )
            self.assertEqual(pack["defaults"]["front"], "-z")
            self.assertEqual(pack["defaults"]["up"], "+y")
            self.assertEqual(set(pack["asset"]), set(model_digests(base)))
            for variant in ("rock-moved", "mosaic"):
                self.assertEqual(base["cameras"], variants[variant]["cameras"])
                self.assertNotEqual(
                    model_digests(base), model_digests(variants[variant])
                )
            after_edits = {
                entry["id"]: demo.model_metrics(root / "base" / entry["file"])["sha256"]
                for entry in base["models"]
            }
            self.assertEqual(after_edits, model_digests(same))
            self.assertEqual(
                model_digests(base)["grove_tree"],
                model_digests(variants["rock-moved"])["grove_tree"],
            )

    def test_strict_block_leaves_only_diagnostic(self):
        with tempfile.TemporaryDirectory() as destination:
            folder = Path(destination)
            blocked = demo.expected_block(folder)
            self.assertEqual(
                sorted(p.name for p in folder.iterdir()), ["diagnostic.json"]
            )
            self.assertEqual(blocked["status"], "expected_block")
            self.assertEqual(blocked["branch"], "window-limb")
            self.assertEqual(blocked["host"], "window-infill")
            self.assertEqual(len(blocked["point"]), 3)
            self.assertEqual(
                json.loads((folder / "diagnostic.json").read_text())["host"],
                blocked["host"],
            )
            preview = demo.generate_variant(
                folder / "preview", "window-closed", diagnostic=True
            )
            self.assertEqual(preview["status"], "diagnostic_preview")
            self.assertTrue((folder / "preview" / "world.toml").exists())
            self.assertFalse((folder / "world.toml").exists())

    @unittest.skipUnless(
        os.environ.get("VIA_BIN"), "Set VIA_BIN to exercise the CLI integration."
    )
    def test_real_pack_build_check_and_scatter_reuse(self):
        via = demo.executable("VIA_BIN", "via")
        with tempfile.TemporaryDirectory() as destination:
            root = Path(destination)
            base = demo.generate_variant(root / "base", "base")
            build = demo.build_variant(root / "base", via, root / "logs")
            self.assertTrue(build["id"])
            self.assertEqual(build["diagnostics"]["error"], 0)
            self.assertGreater(build["instances"], 1)
            self.assertEqual(build["fields"]["path_cover"]["unit"], "ratio")
            self.assertEqual(build["fields"]["meadow_cover"]["unit"], "ratio")
            repeat = demo.generate_variant(root / "repeat", "base")
            repeated_build = demo.build_variant(
                root / "repeat", via, root / "repeat-logs"
            )
            self.assertEqual(build["id"], repeated_build["id"])
            self.assertEqual(model_digests(base), model_digests(repeat))
            grove = demo.build_reuse(root, via, base["models"])
            self.assertEqual(grove["instances"], 256)
            self.assertEqual(grove["assets"]["grove_tree"]["count"], 256)
            self.assertEqual(grove["unique_model_files"], 1)


if __name__ == "__main__":
    unittest.main()
