"""Export the companion drawings from scratch with the optional Blender executable."""

import filecmp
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
        files = {p.name for p in first.iterdir()}
        self.assertEqual(files, {p.name for p in restored.iterdir()})
        for name in sorted(files):
            self.assertTrue(filecmp.cmp(first / name, restored / name, shallow=False), name)

    @staticmethod
    def parts(folder):
        return json.loads((folder / "close.json").read_text())["parts"]

    def test_meridian(self):
        base = self.draw("meridian", "base")
        self.draw("meridian", "unsupported", "--radius", "172", rejection="lower washer")
        wide = self.draw("meridian", "wide", "--radius", "172", "--land")
        for folder in (base, wide):
            points = compare.measure(folder, "close.glb", ["axis", "eye"])
            self.assertEqual(points, {"axis": (0, 18, 0), "eye": (58, -35, -180)})
        before = self.parts(base)
        after = self.parts(wide)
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

    def test_cathedral(self):
        base = self.draw("cathedral", "base")
        long = self.draw("cathedral", "long", "--edit")
        old, new = self.parts(base), self.parts(long)
        self.assertTrue(old.keys() < new.keys())
        for name, part in old.items():
            if name.startswith(("west.", "nave.")):
                self.assertEqual(new[name], part, name)
            elif name.startswith("east."):
                x, y, z = part["at_mm"]
                self.assertEqual(new[name], dict(part, at_mm=[x, y, z - 12000]), name)
        for folder, z in [(base, -42000), (long, -54000)]:
            marks = compare.measure(folder, "close.glb", ["door", "crossing"])
            self.assertEqual(marks, {"door": (0, 0, 0), "crossing": (0, z, 0)})
        self.draw("cathedral", "miss", "--unseat", rejection="nave.0.pier1 seat")
        self.unchanged(base, self.draw("cathedral", "restore"))

    def test_tourer(self):
        base = self.draw("tourer", "open")
        closed = self.draw("tourer", "closed", "--edit")
        before, after = self.parts(base), self.parts(closed)
        self.assertEqual(before, {k: v for k, v in after.items() if not k.startswith("roof.")})
        self.assertIn("roof.crown", after)
        expected = {
            "front": (0, 1320, 346),
            "rear": (0, -1270, 346),
            "seat_l": (-508, -870, 842),
            "seat_r": (508, -870, 842),
        }
        for folder in (base, closed):
            self.assertEqual(compare.measure(folder, "close.glb", expected), expected)
        self.draw("tourer", "lift", "--edit", "--lift", "6", rejection="roof gap 6.00 mm")
        self.unchanged(base, self.draw("tourer", "restore"))

    def test_banyan(self):
        base = self.draw("banyan", "base")
        wide = self.draw("banyan", "wide", "--edit")
        for folder, x in [(base, 3700), (wide, 5700)]:
            marks = compare.measure(folder, "close.glb", ["origin", "prop"])
            self.assertEqual(marks, {"origin": (0, 0, 0), "prop": (-x, 0, 0)})
        before, after = self.parts(base), self.parts(wide)
        self.assertEqual(before.keys(), after.keys())
        changed = {key for key in before if before[key] != after[key]}
        # The fern above the spring of the arch stays on the trunk side.
        moving = {k for k in before if k.startswith("east.") and not k.startswith("east.brow.")}
        self.assertTrue({"east.arch", "east.prop", "east.inner.cord0", "east.fore.green"} <= changed)
        self.assertTrue({"trunk", "west.arm", "east.brow.fern"} <= before.keys())
        self.assertEqual(changed, moving)
        self.draw("banyan", "blocked", "--obstruct", rejection="blocks the passage")
        self.unchanged(base, self.draw("banyan", "restore"))

    def test_ship(self):
        base = self.draw("ship", "base")
        storm = self.draw("ship", "storm", "--edit")
        expected = {"keel": (0, 0, 0), "main": (1000, 0, 29000), "bow": (-22200, 0, 8800)}
        for folder in (base, storm):
            self.assertEqual(compare.measure(folder, "close.glb", expected), expected)
        before, after = self.parts(base), self.parts(storm)
        self.assertEqual(before.keys(), after.keys())
        changes = {k for k in before if before[k] != after[k]}
        self.assertTrue({"main.course.cloth", "main.course.sheet.1", "main.course.sheet.-1"} <= changes)
        self.assertTrue(all(k.startswith("main.course.") for k in changes), changes)
        self.assertIn("main.course.yard", before)
        self.assertNotIn("main.course.yard", changes)
        self.draw(
            "ship", "broken", "--edit", "--miss-sheet", rejection="main.course.sheet.1 misses its corner"
        )
        self.unchanged(base, self.draw("ship", "restore"))
