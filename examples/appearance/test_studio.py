"""Exercise the editable PNG and protected margin outside the material author."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

import studio
import enamel


class Handoff(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.art = Path(studio.__file__).parent / "rail/art"

    def test_change_art_and_minimum_without_integration_code(self):
        before = None
        for name, src, margin in (("start", "ash", 3), ("image", "walnut", 3), ("wide", "walnut", 7)):
            source = self.root / name
            dest = self.root / (name+"-finish")
            subprocess.run([sys.executable, "-B", studio.__file__, source, "--image", self.art / (src+".png"),
                            "--margin", str(margin)], check=True, capture_output=True)
            # Only the handoff and the consumer are passed to the isolated interpreter.
            subprocess.run([sys.executable, "-IB", enamel.__file__, source, dest],
                           check=True, capture_output=True)
            data = json.loads((source / "handoff.json").read_bytes())
            self.assertEqual(data["minimum_margin"]["margin_mm"], margin)
            self.assertEqual((source / "input.png").read_bytes(), (self.art / (src+".png")).read_bytes())
            model = json.loads((dest / "studio.gltf").read_bytes())
            mat = model["materials"][0]["pbrMetallicRoughness"]

            def read(key):
                image = model["textures"][mat[key]["index"]]["source"]
                with Image.open(dest / model["images"][image]["uri"]) as texture:
                    return np.asarray(texture)

            face, orm = read("baseColorTexture"), read("metallicRoughnessTexture")
            y, x = np.indices((120, 160))
            nearest = np.hypot(np.maximum(0, abs(x+.5-80)-50.5), np.maximum(0, abs(y+.5-60)-30.5))
            glossy = orm[:, :, 1] < round(.73*255)
            self.assertFalse(np.any(glossy & (nearest <= margin)))
            self.assertTrue(np.any(glossy))
            if name == "image":
                self.assertFalse(np.array_equal(face, before[0]))
                np.testing.assert_array_equal(orm, before[1])
            if name == "wide":
                np.testing.assert_array_equal(face, before[0])
                self.assertLess(np.count_nonzero(glossy), before[2])
            before = face, orm, np.count_nonzero(glossy)

    def test_stale_table_cannot_drive_the_material(self):
        folder = self.root / "data"
        studio.write(folder, self.art / "ash.png", margin=3)
        (folder / "samples.csv").write_bytes(b"old")
        with self.assertRaises(ValueError):
            enamel.make(folder, self.root / "wrong")
        self.assertFalse((self.root / "wrong").exists())
