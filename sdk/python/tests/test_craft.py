"""Offline authoring through the same imports in source and wheel tests."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest
from dataclasses import replace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from via import craft


def panel(name, width):
    rows = [[(0, y, 0), (width, y, 0)] for y in (0, 6)]
    return craft.grid(name, "plain", rows, row_first=False)


def draw(reach, level="close"):
    grip = panel("grip", 4).translated((reach, 0, 0))
    return craft.encode([panel("arm", reach), grip], {"tip": grip.at}, level)


class Craft(unittest.TestCase):
    def setUp(self):
        self.dest = Path(self.enterContext(tempfile.TemporaryDirectory())) / "drawing"

    def test_edit_and_undo(self):
        base, longer = draw(30), draw(42)
        delta = craft.compare(base[1], longer[1])
        self.assertEqual(delta["parts"]["grip"], {"moved_mm": [12, 0, 0]})
        self.assertTrue(delta["parts"]["arm"]["reshaped"])
        self.assertEqual(delta["mounts"]["tip"], {"moved_mm": [12, 0, 0]})
        with self.assertRaisesRegex(ValueError, "grip moved"):
            craft.compare(base[1], longer[1], protected=["grip"])
        self.assertEqual(draw(30), base)
        craft.write_pack(self.dest, "panel", {"far": draw(42, "far"), "close": longer})
        self.assertEqual(craft.load(self.dest), longer[1])
        asset = tomllib.loads((self.dest / "pack.toml").read_text())["asset"]["panel"]
        self.assertEqual(asset["detail"], ["far.glb"])
        placed = dict(craft.geometry(*longer))
        self.assertAlmostEqual(placed["grip"][:, :, 0].min(), 42, places=4)
        self.assertIn("grip", craft.load(self.dest, "far")["parts"])
        with self.assertRaisesRegex(ValueError, "unknown"):
            craft.load(self.dest, "play")

    def test_untextured_copy_omits_empty_collections(self):
        import struct

        model, _ = draw(30)
        length = struct.unpack_from("<I", model, 12)[0]
        scene = json.loads(model[20:20 + length])
        self.assertNotIn("images", scene)
        self.assertNotIn("textures", scene)

    def test_owner_and_level_bound_before_writing(self):
        a = craft.encode([panel("cap", 8)], {})
        b = craft.encode([panel("cover", 8)], {})
        stale = (b[0], dict(a[1], sha256=b[1]["sha256"]))
        with self.assertRaisesRegex(ValueError, "stale"):
            list(craft.geometry(*stale))
        for copies in ({"close": stale}, {"close": a, "far": a}):
            with self.assertRaises(ValueError):
                craft.write_pack(self.dest, "panel", copies)
            self.assertFalse(self.dest.exists())

    def test_bad_request_never_writes_a_pack(self):
        pair = draw(30)
        for bad in ("a.b", "bad]\nx = 1", "x" * 49):
            with self.assertRaisesRegex(ValueError, "asset"):
                craft.write_pack(self.dest, bad, {"close": pair})
            self.assertFalse(self.dest.exists())
        with self.assertRaisesRegex(ValueError, "part"):
            craft.encode([], {})
        face = panel("arm", 30)
        for malformed in (replace(face, finish=""), replace(face, uv=face.uv * float("nan"))):
            with self.assertRaisesRegex(ValueError, "arm"):
                craft.encode([malformed], {})
        with self.assertRaisesRegex(ValueError, "tip"):
            craft.encode([face], {"tip": (1, 2)})
        with self.assertRaisesRegex(ValueError, "level"):
            craft.load(self.dest, "../other")

    def test_reserved_mount_rejected_before_export(self):
        for name in ("start", "end", "ground"):
            with self.subTest(mount=name), self.assertRaisesRegex(ValueError, f"{name}.*reserved"):
                craft.encode([panel("arm", 12)], {name: (12, 0, 0)})

    def test_installed_panel_pack(self):
        import via

        try:
            via.runtime_path()
        except FileNotFoundError:
            self.skipTest("The installed wheel supplies the pack reader")
        craft.write_pack(self.dest, "panel", {"close": draw(42)})
        subprocess.run(
            [sys.executable, "-IB", "-m", "via", "pack", "check", self.dest / "pack.toml"],
            check=True,
        )

    def test_finish_binding_has_one_owner(self):
        calls = []

        def paint(name, level, texture):
            calls.append((name, level))
            return {"name": name, "pbrMetallicRoughness": {"metallicFactor": 0.25}}

        a = draw(30)
        b = craft.encode([panel("arm", 30), panel("grip", 4).translated((30, 0, 0))],
                         {"tip": (30, 0, 0)}, material=paint)
        self.assertEqual(calls, [("plain", "close")])
        self.assertEqual(craft.compare(a[1], b[1])["parts"]["arm"], {"refinished": True})
        self.assertEqual(json.loads(json.dumps(b[1])), b[1])

    def test_each_finish_records_what_was_written(self):
        template = {"extras": {"index": 0}}

        def bind(name, level, texture):
            template["extras"]["index"] += 1
            return template

        parts = [panel("arm", 4), replace(panel("cap", 4), finish="red")]
        model, receipt = craft.encode(parts, {}, material=bind)
        scene, _ = craft.verify(model, receipt)
        self.assertEqual([m["extras"]["index"] for m in scene["materials"]], [1, 2])

    def test_host_surface_inspection(self):
        import via
        try:
            via.runtime_path()
        except FileNotFoundError:
            self.skipTest("The installed wheel supplies the review library")
        pair = craft.encode([panel("cap", 4), panel("cover", 4)], {})
        craft.write_pack(self.dest, "panel", {"close": pair})
        report = craft.surface_report(self.dest, limit=1)
        self.assertEqual(report["same"]["pairs"], 2)
        self.assertEqual(list(report["same"]["groups"][0]["owners"]), ["cap", "cover"])
        self.assertEqual(report["opposed"]["pairs"], 0)
        self.assertEqual(report["sha256"], pair[1]["sha256"])

    def test_pack_text_has_the_same_bytes_on_every_system(self):
        craft.write_pack(self.dest, "panel", {"close": draw(42), "far": draw(42, "far")})
        for name in ("pack.toml", "close.json", "far.json"):
            self.assertNotIn(b"\r", (self.dest / name).read_bytes(), name)
