"""Independent feet and protected clearance on sampled ground."""

import unittest

if not __package__:
    __package__ = "lib.land"

from .contact import BearingZone, ClearanceZone, ContactSample, audit_contact


def solid(x, y, bottom, top):
    return ContactSample((x, y), ((bottom, top),))


class ContactAudit(unittest.TestCase):
    def test_distinct_feet_bear_on_a_slope_without_averaging(self):
        seen = []

        def height(points):
            seen.append(points)
            return tuple(x // 4 for x, _ in points)

        left = BearingZone("left", (solid(0, 0, 0, 500), solid(40, 0, 10, 510)))
        right = BearingZone("right", (solid(400, 0, 100, 500), solid(440, 0, 110, 510)))
        span = ClearanceZone("span", (solid(240, 0, 300, 520),), min_clearance_mm=200)
        result = audit_contact(height, bearing=(right, left), clearance=(span,))
        self.assertEqual(seen, [((0, 0), (40, 0), (240, 0), (400, 0), (440, 0))])
        self.assertTrue(result.passed)
        self.assertEqual([(r.name, r.coverage) for r in result.bearing],
                         [("right", 1.0), ("left", 1.0)])
        self.assertEqual(result.clearance[0].worst.gap_mm, 240)

        raised = BearingZone("right", (solid(400, 0, 140, 500),))
        result = audit_contact(height, bearing=(left, raised))
        self.assertFalse(result.passed)
        self.assertTrue(result.bearing[0].passed)
        self.assertFalse(result.bearing[1].passed)
        self.assertEqual(result.bearing[1].worst.xy_mm, (400, 0))
        self.assertEqual(result.bearing[1].worst.gap_mm, 40)

    def test_contact_coverage_does_not_excuse_excessive_burial(self):
        foot = BearingZone("four posts", (solid(1, 0, -12, 40), solid(3, 0, 0, 40),
                           solid(2, 0, 15, 40), solid(4, 0, 0, 40)),
                           max_gap_mm=7, max_burial_mm=10, min_coverage=0.5)
        zone = audit_contact(lambda xy: [0] * len(xy), bearing=(foot,)).bearing[0]
        self.assertEqual(zone.coverage, 0.5)
        self.assertFalse(zone.passed)
        self.assertEqual(zone.worst.xy_mm, (2, 0))
        self.assertEqual([f.code for f in zone.failures], ["excessive_burial"])
        self.assertEqual(zone.samples[0].burial_mm, 12)

    def test_accepted_partial_coverage_retains_gap(self):
        foot = BearingZone("stepped foot", (solid(0, 0, 0, 40), solid(1, 0, 8, 40)),
                           min_coverage=0.5)
        zone = audit_contact(lambda xy: [0] * len(xy), bearing=(foot,)).bearing[0]
        self.assertTrue(zone.passed)
        self.assertEqual(zone.coverage, 0.5)
        self.assertEqual(zone.worst.failure, "gap")

    def test_fully_submerged_interval_is_never_accepted(self):
        toe = BearingZone("toe", (solid(0, 0, -20, -10),), max_burial_mm=100)
        zone = audit_contact(lambda _: [0], bearing=(toe,)).bearing[0]
        self.assertFalse(zone.passed)
        self.assertEqual(zone.worst.cover_mm, 10)
        self.assertIn("full_burial", [f.code for f in zone.failures])

    def test_protected_interval_and_bearing_can_share_a_ground_probe(self):
        sample = ContactSample((0, 0), ((-4, 10), (12, 30)))
        foot = BearingZone("foot", (sample,), max_burial_mm=4)
        span = ClearanceZone("void", (sample,), min_clearance_mm=1)
        seen = []

        def read(xy):
            seen.append(xy)
            return [0]

        result = audit_contact(read, bearing=(foot,), clearance=(span,))
        self.assertEqual(seen, [((0, 0),)])
        self.assertTrue(result.bearing[0].passed)
        self.assertFalse(result.clearance[0].passed)
        self.assertEqual(result.clearance[0].worst.gap_mm, -4)

    def test_missing_data_and_empty_intervals_fail_even_at_low_coverage(self):
        foot = BearingZone("foot", (solid(0, 0, 0, 40), solid(2, 0, 0, 40),
                                    ContactSample((1, 0), ())), min_coverage=0.1)
        zone = audit_contact(lambda _: [None, 0, 0], bearing=(foot,)).bearing[0]
        self.assertEqual(zone.coverage, 1 / 3)
        self.assertEqual(zone.worst.xy_mm, (0, 0))
        self.assertEqual({f.code for f in zone.failures}, {"missing_ground", "missing_interval"})

    def test_tied_worst_probes_choose_lowest_xy(self):
        span = ClearanceZone("span", (solid(3, 3, 10, 20), solid(1, 2, 10, 20)),
                             min_clearance_mm=20)
        zone = audit_contact(lambda _: [0, 0], clearance=(span,)).clearance[0]
        self.assertEqual(zone.worst.xy_mm, (1, 2))
        self.assertEqual(zone.failures[0].xy_mm, (1, 2))

    def test_bad_ground_batch_and_nonphysical_intervals_are_errors(self):
        foot = BearingZone("foot", (solid(0, 0, 0, 40),))
        with self.assertRaisesRegex(ValueError, "1.*height"):
            audit_contact(lambda _: [], bearing=(foot,))
        with self.assertRaisesRegex(ValueError, "0, 0"):
            audit_contact(lambda _: [float("nan")], bearing=(foot,))
        crossing = ContactSample((0, 0), ((0, 10), (8, 20)))
        with self.assertRaisesRegex(ValueError, "ordered"):
            audit_contact(lambda _: [0], bearing=(BearingZone("foot", (crossing,)),))
        with self.assertRaisesRegex(ValueError, "sample"):
            audit_contact(lambda _: [], bearing=(BearingZone("foot", ()),))


if __name__ == "__main__":
    unittest.main()
