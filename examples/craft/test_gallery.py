"""Export the two companion drawings from scratch with the optional Blender executable."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import compare

HERE = Path(__file__).resolve().parent


@unittest.skipUnless(os.environ.get("BLENDER"), "Set BLENDER to replay the drawings")
class Gallery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def draw(self, script, name, *args, rejection=None):
        folder = self.root / name
        cmd = [
            os.environ["BLENDER"],
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "-P",
            HERE / (script + ".py"),
            "--",
            folder,
            *args,
        ]
        result = subprocess.run(
            cmd, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        )
        if rejection:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(rejection, result.stdout)
            self.assertFalse(folder.exists())
            return
        self.assertEqual(result.returncode, 0, result.stdout)
        via = os.environ.get("VIA_BIN", "via")
        subprocess.run([via, "pack", "check", folder / "pack.toml"], check=True)
        return folder

    def unchanged(self, first, restored):
        self.assertEqual(
            {p.name: p.read_bytes() for p in first.iterdir()},
            {p.name: p.read_bytes() for p in restored.iterdir()},
        )

    def test_meridian(self):
        base = self.draw("meridian", "base")
        self.draw("meridian", "unsupported", "--radius", "172", rejection="lower washer")
        wide = self.draw("meridian", "wide", "--radius", "172", "--land")
        for folder in (base, wide):
            points = compare.measure(folder, "close.glb", ["axis", "eye"])
            self.assertEqual(points, {"axis": (0, 18, 0), "eye": (58, -35, -180)})
        before = json.loads((base / "close.json").read_text())["parts"]
        after = json.loads((wide / "close.json").read_text())["parts"]
        self.assertEqual(before.keys(), after.keys())
        for key in before:
            if key.startswith(("grip.", "scope.", "saddle.", "pivot.")):
                self.assertEqual(before[key], after[key], key)
        for key in ("limb.web", "limb.dial", "rib.-30", "index.arm", "index.shoe"):
            self.assertNotEqual(before[key], after[key], key)
        self.unchanged(base, self.draw("meridian", "restore"))

    def test_rush(self):
        base = self.draw("rush", "base")
        high = self.draw("rush", "high", "--lift", "133")
        narrow = self.draw("rush", "narrow", "--lift", "133", "--narrow")
        for folder, height in [(base, 200), (high, 230), (narrow, 230)]:
            points = compare.check(folder / "pack.toml", ["foot", "east", "west", "grip"])
            self.assertEqual(
                points,
                {"foot": (0, 0, 0), "east": (-124, 0, 97), "west": (124, 0, 97), "grip": (0, 0, height)},
            )
        for level in ("close", "play", "far"):
            before = json.loads((base / (level + ".json")).read_text())["parts"]
            after = json.loads((high / (level + ".json")).read_text())["parts"]
            self.assertEqual(before.keys(), after.keys())
            flare = json.loads((narrow / (level + ".json")).read_text())["parts"]
            self.assertEqual(after.keys(), flare.keys())
            fixed = {k for k in after if after[k] == flare[k]}
            protected = {"hoop108", "bow", "wrap", "end1", "end-1", "end1.rivet", "end-1.rivet"}
            self.assertEqual(fixed, protected | {k for k in after if k.startswith("cord")})
            expected = {"bow", "wrap"}
            if level == "close":
                expected.update(f"cord{j}" for j in range(17))
            self.assertEqual({k for k in before if before[k] != after[k]}, expected)
        self.unchanged(base, self.draw("rush", "restore"))
