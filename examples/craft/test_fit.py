"""Joint decisions over a probe reading. The drawings also test real Blender rays."""

import unittest
from importlib.util import find_spec
from types import SimpleNamespace
from unittest.mock import patch


@unittest.skipUnless(find_spec("numpy"), "NumPy is needed for the mesh controls")
class Fits(unittest.TestCase):
    def setUp(self):
        from fit import Joints

        self.faces = {"pin": object(), "bush": object()}
        self.joints = Joints(self.faces, "play")
        self.tree = self.enterContext(patch("fit.tree"))
        self.probe = self.enterContext(patch("fit.probe"))

    def check(self, gap, target=3, tolerance=0.15, end=(12, 0, 0)):
        self.probe.return_value = None if gap is None else SimpleNamespace(gap=gap)
        return self.joints.require_gap(
            "pin", "bush", (0, 0, 0), end, target=target, tolerance=tolerance, remedy="Recentre the bore."
        )

    def test_signed_bounds_and_tree_lifetime(self):
        from fit import Joints

        for gap in (2.85, 3.1, 3.15):
            self.assertEqual(self.check(gap), gap)
        self.assertEqual(self.check(0, 0, 0), 0)
        self.assertEqual(self.check(-2, -2, 0), -2)
        self.assertEqual(self.tree.call_count, 2)
        self.joints = Joints(self.faces, "far")
        self.check(3)
        self.assertEqual(self.tree.call_count, 4)

    def test_measured_discrepancy(self):
        for gap in (11, 2.84, -3):
            with self.subTest(gap=gap), self.assertRaises(ValueError) as caught:
                self.check(gap)
            message = str(caught.exception)
            for fact in ("pin", "bush", "play", "(12, 0, 0)", f"{gap:.2f} mm", "3", "0.15", "Recentre"):
                self.assertIn(fact, message)
            self.assertNotIn("unknown", message)

    def test_unknown_is_not_a_gap(self):
        from fit import Joints

        for gap in (None, float("nan"), float("inf")):
            with self.subTest(gap=gap), self.assertRaisesRegex(ValueError, "unknown"):
                self.check(gap)
        self.probe.reset_mock()
        self.joints = Joints({"pin": object()}, "far")
        with self.assertRaisesRegex(ValueError, "unknown") as caught:
            self.check(3)
        for fact in ("pin", "bush", "far", "(12, 0, 0)", "Recentre"):
            self.assertIn(fact, str(caught.exception))
        self.probe.assert_not_called()

    def test_missing_pad_or_collar_cannot_skip_the_joint(self):
        import powerkit
        import pump

        receipt = {"level": "far", "parts": {"west.drive.foot0": {"at_mm": (0, 530, -1081)}}}
        with (
            patch("pump.geometry", return_value={"west.skid": object()}),
            self.assertRaisesRegex(ValueError, "unknown.*west.drive.foot0.pad"),
        ):
            pump.inspect(None, receipt, {"west": 0}, False)

        receipt = {"level": "far", "mounts": {"cell": {"at_mm": (0, 0, 0)}}}
        slide = dict.fromkeys(("cell.key", "cell.deck", "runner0", "runner1"), object())
        self.probe.side_effect = [SimpleNamespace(gap=g) for g in (0.5, 0) * 4]
        with (
            patch("powerkit.geometry", return_value=slide),
            self.assertRaisesRegex(ValueError, "unknown.*collar"),
        ):
            powerkit.check(None, receipt, powerkit.STANDARD, "hammer")

    def test_invalid_requests_stop_before_sampling(self):
        for bad in (float("nan"), float("inf"), -float("inf")):
            with self.assertRaisesRegex(ValueError, "finite"):
                self.check(3, target=bad)
            with self.assertRaisesRegex(ValueError, "finite"):
                self.check(3, tolerance=bad)
            with self.assertRaisesRegex(ValueError, "finite"):
                self.check(3, end=(bad, 0, 0))
        with self.assertRaisesRegex(ValueError, "tolerance"):
            self.check(3, tolerance=-1)
        self.probe.assert_not_called()
