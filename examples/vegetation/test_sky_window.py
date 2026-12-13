"""Source-only regression checks for the native window trial."""

import tempfile
import unittest
from pathlib import Path

import demo
import sky_window


class SkyWindowTest(unittest.TestCase):
    def test_shutters_switch_skylit_growth_and_keep_collision_only_tree(self):
        with tempfile.TemporaryDirectory() as destination:
            output = Path(destination) / "window"
            self.assertEqual(
                sky_window.main(["--source-only", "--out", str(output)]), 0
            )
            report = demo.load_json(output / "report.json")
            check = report["comparison"]
            for name in (
                "same_axis_ids",
                "root_unchanged",
                "stem_envelopes_clear",
                "full_stem_tapers",
                "rendered_mesh_clear",
                "paired_fixed_solids_identical",
                "unguided_stems_fit_both_rooms",
                "collision_only_control_mesh_invariant",
                "left_control_room_identical",
                "right_control_room_identical",
            ):
                self.assertTrue(check[name], name)
            self.assertLess(check["left_lit_minus_control_mean_tip_x_m"], 0)
            self.assertGreater(check["right_lit_minus_control_mean_tip_x_m"], 0)
            self.assertGreater(
                check["right_minus_left_branch_tip_x_from_attachment_m"], 0
            )
