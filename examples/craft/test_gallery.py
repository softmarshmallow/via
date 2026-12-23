"""Export the companion drawings from scratch using the active Python SDK."""

import filecmp
import os
import subprocess
import sys
import tempfile
import unittest
from importlib import import_module
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

import changes
import compare
from _sdk import craft

HERE = Path(__file__).resolve().parent


def storm_edit(before, after):
    # The cut includes the applique and lashings, but not the spar or its supports.
    cut = ("cloth", "sheet.", "leech.", "hem", "seam", "lashing", "border", "sun", "ray")
    permitted = tuple("main.course." + family for family in cut)
    fixed = [name for name in before["parts"] if not name.startswith(permitted)]
    return changes.compare(before, after, protected=fixed)


def run_drawing(script, *args):
    """Keep the selected SDK in child processes, including a direct checkout run."""
    command = [sys.executable, "-IB" if sys.flags.isolated else "-B", "-m", "via.craft"]
    return subprocess.run(
        [*command, HERE / (script + ".py"), *args],
        env=dict(os.environ, PYTHONPATH=str(Path(craft.__file__).resolve().parents[2])),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )


def review_library(name):
    """Use checkout libraries only when the test is running that checkout's SDK."""
    import via

    root = HERE.parents[1]
    if not sys.flags.isolated and Path(via.__file__).resolve() == root / "sdk/python/via/__init__.py":
        with patch.object(sys, "path", [str(root), *sys.path]):
            return import_module("lib.review." + name)
    return via.library("review." + name)


class DrawingCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def draw(self, script, name, *args, rejection=None):
        folder = self.root / name
        result = run_drawing(script, folder, *args)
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


class Gallery(DrawingCase):
    def test_meridian(self):
        base = self.draw("meridian", "base")
        self.draw("meridian", "unsupported", "--radius", "172", rejection="lower washer")
        wide = self.draw("meridian", "wide", "--radius", "172", "--land")
        for folder in (base, wide):
            points = compare.measure(folder, "close.glb", ["axis", "eye"])
            self.assertEqual(points, {"axis": (0, 18, 0), "eye": (58, -35, -180)})
        before, after = changes.load(base), changes.load(wide)
        fixed = [k for k in before["parts"] if k.startswith(("grip.", "scope.", "saddle.", "pivot."))]
        diff = changes.compare(before, after, protected=fixed)
        self.assertEqual(before["parts"].keys(), after["parts"].keys())
        self.assertEqual(diff["mounts"], {})
        for key in ("limb.web", "limb.dial", "rib.-30", "index.arm"):
            self.assertTrue(diff["parts"][key]["reshaped"], key)
        for key in ("index.clamp", "index.shoe", "index.fork.1", "index.vermilion"):
            self.assertEqual(set(diff["parts"][key]), {"moved_mm"}, key)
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
            before, raised, flare = [changes.load(folder, level) for folder in (base, high, narrow)]
            self.assertEqual(before["parts"].keys(), raised["parts"].keys())
            self.assertEqual(raised["parts"].keys(), flare["parts"].keys())
            fixed = {"hoop108", "bow", "wrap", "end1", "end-1", "end1.rivet", "end-1.rivet"}
            cords = {f"cord{j}" for j in range(17)} if level == "close" else set()
            changed = changes.compare(raised, flare, protected=fixed | cords)
            self.assertEqual(set(raised["parts"]) - changed["parts"].keys(), fixed | cords)
            diff = changes.compare(before, raised)
            self.assertEqual(diff["mounts"], {"grip": {"moved_mm": [0, 30, 0]}})
            self.assertEqual(set(diff["parts"]), {"bow", "wrap"} | cords)
            for key in cords:
                self.assertEqual(set(diff["parts"][key]), {"moved_mm"}, key)
        self.unchanged(base, self.draw("rush", "restore"))

    def test_cathedral(self):
        base = self.draw("cathedral", "base")
        long = self.draw("cathedral", "long", "--edit")
        old, new = changes.load(base), changes.load(long)
        fixed = [name for name in old["parts"] if name.startswith(("west.", "nave."))]
        diff = changes.compare(old, new, protected=fixed)
        self.assertEqual(diff["mounts"], {"crossing": {"moved_mm": [0, 0, -12000]}})
        self.assertTrue(old["parts"].keys() < new["parts"].keys())
        for name in new["parts"]:
            if name.startswith("east.") or name == "paving.ashlar":
                self.assertEqual(diff["parts"][name], {"moved_mm": [0, 0, -12000]}, name)
            if name not in old["parts"]:
                self.assertTrue(name.startswith(("nave.5.", "nave.6.")), name)
                self.assertEqual(diff["parts"][name], {"added": True})
        for folder, z in [(base, -42000), (long, -54000)]:
            marks = compare.measure(folder, "close.glb", ["door", "crossing"])
            self.assertEqual(marks, {"door": (0, 0, 0), "crossing": (0, z, 0)})
        self.draw("cathedral", "miss", "--unseat", rejection="nave.0.pier1 seat")
        self.unchanged(base, self.draw("cathedral", "restore"))

    def test_tourer(self):
        base = self.draw("tourer", "open")
        closed = self.draw("tourer", "closed", "--edit")
        before, after = changes.load(base), changes.load(closed)
        diff = changes.compare(before, after, protected=before["parts"])
        self.assertEqual(diff["mounts"], {})
        self.assertIn("roof.crown", diff["parts"])
        self.assertTrue(
            all(k.startswith("roof.") and v == {"added": True} for k, v in diff["parts"].items())
        )
        self.assertTrue(any(before["triangles"][k] != after["triangles"][k] for k in before["parts"]))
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
        before, after = changes.load(base), changes.load(wide)
        self.assertEqual(before["parts"].keys(), after["parts"].keys())
        diff = changes.compare(before, after)
        self.assertEqual(diff["mounts"], {"prop": {"moved_mm": [2000, 0, 0]}})
        # The fern above the spring of the arch stays on the trunk side.
        east = {k for k in before["parts"] if k.startswith("east.") and not k.startswith("east.brow.")}
        self.assertEqual(set(diff["parts"]), east)
        self.assertTrue({"trunk", "west.arm", "east.brow.fern"} <= before["parts"].keys())
        for name, edit in diff["parts"].items():
            if name.startswith(("east.arch", "east.rear", "east.spire", "east.fold", "east.brace")):
                self.assertTrue(edit["reshaped"], name)
            elif name.startswith("east.inner."):
                self.assertEqual(set(edit), {"moved_mm"})
                dx, dy, dz = edit["moved_mm"]
                self.assertTrue(0 < dx < 1080 and dy == dz == 0)
            else:
                dx = 1060 if name.startswith("east.crop.") else 2000
                self.assertEqual(edit, {"moved_mm": [dx, 0, 0]}, name)
        if find_spec("numpy"):
            from fit import geometry, integer_mm

            # The supplied mesh passes its own checks. A coarser query can still lose faces.
            for folder, record in [(base, before), (wide, after)]:
                with self.assertRaisesRegex(ValueError, "triangle .*integer mm"):
                    for name, faces in geometry((folder / "close.glb").read_bytes(), record):
                        integer_mm(name, faces)
        self.draw("banyan", "blocked", "--obstruct", rejection="blocks the passage")
        self.unchanged(base, self.draw("banyan", "restore"))

    def test_ship(self):
        base = self.draw("ship", "base")
        storm = self.draw("ship", "storm", "--edit")
        expected = {"keel": (0, 0, 0), "main": (1000, 0, 29000), "bow": (-22200, 0, 8800)}
        for folder in (base, storm):
            self.assertEqual(compare.measure(folder, "close.glb", expected), expected)
        before, after = changes.load(base), changes.load(storm)
        self.assertEqual(before["parts"].keys(), after["parts"].keys())
        diff = storm_edit(before, after)
        self.assertEqual(diff["mounts"], {})
        self.assertTrue(
            {"main.course.cloth", "main.course.sheet.1", "main.course.sheet.-1"} <= diff["parts"].keys()
        )
        self.assertTrue(all(edit.get("reshaped") for edit in diff["parts"].values()))
        self.draw(
            "ship", "broken", "--edit", "--miss-sheet", rejection="main.course.sheet.1 misses its corner"
        )
        self.unchanged(base, self.draw("ship", "restore"))
