"""Small authoring controls. The gallery suite exercises the same rules at full size."""

import tempfile
import tomllib
import unittest
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

import changes


@unittest.skipUnless(find_spec("numpy"), "NumPy is needed for the mesh controls")
class Construction(unittest.TestCase):
    def setUp(self):
        import numpy as np
        from shapes import Part

        self.foot = Part(
            "foot",
            "paint",
            np.array([[0, 0, 0], [10, 0, 0], [0, 10, 0]], float),
            np.array([[0, 0, 1]] * 3, float),
            np.array([[0, 0], [1, 0], [0, 1]], float),
            np.array([[0, 1, 2]]),
            (0, 0, 0),
        )

    def draw(self, *parts, colour="9F0000", height=0, maps=None, level="close"):
        from export import encode

        paint = {"paint": (colour, 0.1, 0.5, maps)}
        return encode(parts, {"pin": (0, height, 0)}, level, palette=paint)

    def test_owner_and_ranges_travel_with_model(self):
        from fit import geometry

        old, first = self.draw(self.foot)
        new, second = self.draw(replace(self.foot, name="rest"))

        # Even a pure rename has a new owner. The vertex and index payload is identical.
        def payload(glb):
            length = int.from_bytes(glb[12:16], "little")
            return glb[28 + length :]

        self.assertEqual(payload(old), payload(new))
        self.assertNotEqual(first["sha256"], second["sha256"])
        self.assertEqual(list(dict(geometry(new, second))), ["rest"])
        with self.assertRaisesRegex(ValueError, "Re-export"):
            list(geometry(new, first))
        with self.assertRaisesRegex(ValueError, "Re-export"):
            list(geometry(new, dict(first, sha256=second["sha256"])))
        second["triangles"]["rest"]["first"] += 1
        with self.assertRaisesRegex(ValueError, "Re-export"):
            list(geometry(new, second))
        with self.assertRaisesRegex(ValueError, "Repeated part foot"):
            self.draw(self.foot, self.foot)

    def test_static_regrouping_and_rename(self):
        _, base = self.draw(self.foot)
        _, more = self.draw(self.foot, replace(self.foot, name="cap"))
        self.assertNotEqual(base["triangles"]["foot"], more["triangles"]["foot"])
        self.assertEqual(changes.compare(base, more)["parts"], {"cap": {"added": True}})
        _, renamed = self.draw(replace(self.foot, name="support"))
        self.assertEqual(
            changes.compare(base, renamed)["parts"], {"foot": {"removed": True}, "support": {"added": True}}
        )

    def test_combined_edit_and_effective_finish(self):
        _, base = self.draw(self.foot)
        moving = replace(self.foot, at=(22, 0, 0))
        _, carried = self.draw(moving)
        self.assertEqual(changes.compare(base, carried)["parts"], {"foot": {"moved_mm": [22, 0, 0]}})
        _, edited = self.draw(replace(moving, points=moving.points * 2), colour="00009F", height=6)
        self.assertEqual(
            changes.compare(base, edited),
            {
                "parts": {"foot": {"moved_mm": [22, 0, 0], "reshaped": True, "refinished": True}},
                "mounts": {"pin": {"moved_mm": [0, 6, 0]}},
            },
        )
        _, uv = self.draw(replace(self.foot, uv=self.foot.uv * 2))
        self.assertEqual(changes.compare(base, uv)["parts"], {"foot": {"reshaded": True}})

    def test_map_content_and_slot_independence(self):
        from finishes import png

        _, base = self.draw(self.foot, maps="turned")
        with patch("export.png", return_value=png("turned-r")):
            _, changed = self.draw(self.foot, maps="turned")
        self.assertEqual(changes.compare(base, changed)["parts"], {"foot": {"refinished": True}})
        _, regrouped = self.draw(
            self.foot, replace(self.foot, name="counter", finish="ivory"), maps="turned"
        )
        self.assertNotIn("foot", changes.compare(base, regrouped)["parts"])

    def test_loss_at_export_or_conversion(self):
        from fit import geometry, integer_mm

        near = replace(self.foot, points=self.foot.points * 0.01)
        triangles = dict(geometry(*self.draw(near)))["foot"]
        self.assertGreater(triangles[0, 1, 0], 0.099)
        with self.assertRaisesRegex(ValueError, "foot.*triangle 0.*mm"):
            integer_mm("foot", triangles)
        with self.assertRaisesRegex(ValueError, "foot triangle 0 has no area in GLB float32 metres"):
            self.draw(replace(near, at=(1e8, 0, 0)))

    def test_placed_winding_after_rounding(self):
        import numpy as np
        from fit import geometry
        from shapes import Frame

        def strip(rise, at):
            part = replace(
                self.foot,
                name="trim",
                points=np.array([[0, 0, 0], [5, 0, 0], [2, rise, 0]], float),
            )
            return next(Frame.turn("z", 55, at).carry([part]))

        # Rounding creates the same nonzero face from a narrow tip and a straight edge.
        far = (55000, 20000, 0)
        for rise, problem in [(0.001, "reversed"), (0, "unknown")]:
            with (
                self.subTest(rise=rise),
                self.assertRaisesRegex(ValueError, f"trim triangle 0.*{problem}.*GLB float32.*refit"),
            ):
                self.draw(self.foot, strip(rise, far))
        for part in (strip(0.001, (0, 0, 0)), strip(0.01, far)):
            a, b, c = dict(geometry(*self.draw(part)))["trim"][0]
            self.assertGreater(np.cross(b - a, c - a)[2], 0)

    def test_placed_backs_and_custom_shading(self):
        import numpy as np
        from fit import geometry
        from shapes import Frame

        # A deliberate back shares the front's shading normals.
        panel = replace(self.foot, faces=np.array([[0, 1, 2], [2, 1, 0]]))
        (turned,) = Frame.turn("x", 180).carry([panel])
        front, back = dict(geometry(*self.draw(turned)))["foot"]
        np.testing.assert_array_equal(back, front[::-1])
        self.assertLess(np.cross(front[1] - front[0], front[2] - front[0])[2], 0)

    def test_nonfinite_face(self):
        import numpy as np

        points = self.foot.points.copy()
        points[1, 0] = np.nan
        with self.assertRaisesRegex(ValueError, "foot triangle 0 has non-finite positions"):
            self.draw(replace(self.foot, points=points))

    def test_storm_edit_protects_the_lift(self):
        from export import encode
        from ship import PAINT, set_sail
        from test_gallery import storm_edit

        lift = next(p for p in set_sail("main", 0, False, False) if p.name == "main.course.lift.1")
        lift.points *= 1000
        _, base = encode([lift], {}, "close", palette=PAINT)
        _, slipped = encode([replace(lift, at=(0, 100, 0))], {}, "close", palette=PAINT)
        with self.assertRaisesRegex(ValueError, r"main\.course\.lift\.1.*100.*mm"):
            storm_edit(base, slipped)

    def test_nested_translation_keeps_local_geometry(self):
        child = self.foot.translated((0, 4, 0))
        carried = child.translated((22, 2, -3))
        self.assertIs(carried.points, child.points)
        self.assertEqual(carried.at, (22, 6, -3))
        self.assertEqual(child.at, (0, 4, 0))
        self.assertEqual(self.foot.at, (0, 0, 0))

    def test_no_cross_member_indices(self):
        # Negative indices have a Python meaning but cannot refer outside the authored part.
        for i in (-1, 3):
            bad = replace(self.foot, faces=self.foot.faces.copy())
            bad.faces[0, 2] = i
            with self.assertRaisesRegex(ValueError, "foot.*index"):
                self.draw(bad, replace(self.foot, name="toe"))

    def test_pack_binds_only_requested_copies(self):
        from export import write_pack

        close = self.draw(self.foot)
        play = self.draw(self.foot, level="play")
        far = self.draw(self.foot, level="far")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for copies, detail in [
                ({"play": play}, ["play.glb"]),
                ({"far": far, "play": play}, ["play.glb", "far.glb"]),
                ({"play": play}, ["play.glb"]),  # The old far copy is still present.
                ({"far": far}, ["far.glb"]),
                ({}, []),
            ]:
                with self.subTest(detail=detail):
                    write_pack(folder, "leg", {"close": close, **copies})
                    asset = tomllib.loads((folder / "pack.toml").read_text())["asset"]["leg"]
                    self.assertEqual(asset["file"], "close.glb")
                    self.assertEqual(asset.get("detail", []), detail)
                    for name, (_, receipt) in copies.items():
                        self.assertEqual(changes.load(folder, name), receipt)
            # The close-only rewrite must leave the earlier files unbound and untouched.
            self.assertEqual(changes.load(folder, "play"), play[1])
            self.assertEqual(changes.load(folder, "far"), far[1])

    def test_bad_copies_fail_before_writing(self):
        from export import write_pack

        close = self.draw(self.foot)
        play = self.draw(self.foot, level="play")
        for copies, error in [
            ({}, "close"),
            ({"play": play}, "close"),
            ({"close": close, "draft": self.draw(self.foot, level="draft")}, "draft"),
            ({"close": close, "play": close}, "play"),
            ({"close": close, "play": (close[0], play[1])}, "stale"),
        ]:
            with self.subTest(levels=list(copies), error=error), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp) / "pack"
                with self.assertRaisesRegex(ValueError, error):
                    write_pack(folder, "leg", copies)
                self.assertFalse(folder.exists())

    def test_read_requires_the_matching_copy(self):
        from export import write_pack

        pair = self.draw(self.foot)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with self.assertRaisesRegex(ValueError, "unknown"):
                changes.load(folder)
            write_pack(folder, "leg", {"close": pair})
            base = changes.load(folder)
            self.assertEqual(changes.compare(base, pair[1]), {"parts": {}, "mounts": {}})
            with self.assertRaisesRegex(ValueError, "heel missing"):
                changes.compare(base, base, protected=["heel"])
            with self.assertRaisesRegex(ValueError, "Different detail"):
                changes.compare(base, dict(base, level="play"))
            (folder / "close.glb").write_bytes(pair[0][:-1])
            with self.assertRaisesRegex(ValueError, "stale"):
                changes.load(folder)
