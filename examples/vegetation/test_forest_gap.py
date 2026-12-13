"""Checks the matched forest trajectory and the authored canopy proxies."""

import unittest
from itertools import product

import forest_gap


class ForestGapTest(unittest.TestCase):
    def test_crown_blockers_fit_inside_authored_lobes(self):
        for host in forest_gap.standing_for(None):
            for index, proxy in enumerate(forest_gap.crown_boxes(host)):
                lobe = host.crown()[index // 3]
                for corner in product(*zip(proxy.low, proxy.high)):
                    distance = sum(
                        ((p - c) / r) ** 2
                        for p, c, r in zip(corner, lobe.center, lobe.radii)
                    )
                    self.assertLess(distance, 1.0, proxy.id)

    def test_gap_response_shifts_branch_tips_with_matching_controls(self):
        variants = {}
        for side in forest_gap.SIDES:
            variants[f"{side}-gap"] = forest_gap.measure(side, 1.0)[1]
            variants[f"{side}-gap-control"] = forest_gap.measure(side, 0.0)[1]
        result = forest_gap.compare(variants)
        for key in (
            "same_axis_ids",
            "root_unchanged",
            "full_stem_tapers",
            "stem_envelopes_clear",
            "unguided_stems_fit_both_gaps",
            "collision_only_axes_invariant",
        ):
            self.assertTrue(result[key], key)
        self.assertLess(result["left_lit_minus_control_mean_tip_x_m"], 0.0)
        self.assertGreater(result["right_lit_minus_control_mean_tip_x_m"], 0.0)
        self.assertGreater(
            result["right_minus_left_branch_tip_x_from_attachment_m"], 0.0
        )
