"""Conformance cases for replaceable rigid inserts."""

import unittest

if not __package__:
    __package__ = "lib.masonry"

from .curve import InsertSeat, SupportPolicy, SupportRegion, check_insert
from .test_support import solid


class InsertTests(unittest.TestCase):
    def check_slot(self, **changes):
        slot = {
            "triangles": solid(10, 20, 30, 110, 120, 60),
            "mounts": {
                "bed": {"at": [40, 55], "rise": 30, "connector": "flat"},
                "crown": {"at": [80, 75], "rise": 60, "connector": "keyed"},
            },
            "seats": (
                InsertSeat("bed", "flat", SupportRegion("bearing", (10, 20, 110, 120))),
                InsertSeat(
                    "crown", "keyed", SupportRegion("cap", (10, 20, 110, 120), "+z")
                ),
            ),
            "hosts": {
                "bed": solid(10, 20, 10, 110, 120, 30),
                "crown": solid(10, 20, 60, 110, 120, 90),
            },
            "envelope_mm": (10, 20, 29, 110, 120, 61),
            "policy": SupportPolicy(sample_mm=20),
        }
        slot.update(changes)
        return check_insert("insert", **slot)

    def test_swap_with_same_slot_in_offset_world_coordinates(self):
        same_shape = self.check_slot()
        thinner = self.check_slot(
            triangles=solid(10, 20, 31, 110, 120, 59),
            policy=SupportPolicy(sample_mm=20, gap_tolerance_mm=1),
        )
        self.assertEqual(list(same_shape), ["bed", "crown"])
        self.assertEqual([result.max_gap_mm for result in same_shape.values()], [0, 0])
        self.assertEqual([result.max_gap_mm for result in thinner.values()], [1, 1])
        self.assertTrue(all(result.passed for result in thinner.values()))

    def test_exact_mount_and_host_sets_and_connector_match(self):
        bed = {"at": [40, 55], "rise": 30, "connector": "flat"}
        crown = {"at": [80, 75], "rise": 60, "connector": "keyed"}
        for mounts, error in (
            ({"bed": bed}, "insert.*crown.*missing"),
            ({"bed": bed, "crown": crown, "extra": bed}, "insert.*extra.*unexpected"),
            (
                {"bed": bed, "crown": dict(crown, connector="flat")},
                "insert.*crown.*keyed",
            ),
            ({"bed": dict(bed, rise=29), "crown": crown}, "insert.*bed.*surface"),
            ({"bed": dict(bed, at=[109, 121]), "crown": crown}, "insert.*bed.*region"),
            ({"bed": dict(bed, at=[40.5, 55]), "crown": crown}, "insert.*bed.*integer"),
        ):
            with self.subTest(mounts=mounts), self.assertRaisesRegex(ValueError, error):
                self.check_slot(mounts=mounts)
        with self.assertRaisesRegex(ValueError, "insert.*crown.*missing"):
            self.check_slot(hosts={"bed": solid(10, 20, 10, 110, 120, 30)})

    def test_same_connector_type_can_serve_two_distinct_points(self):
        seats = (
            InsertSeat("left", "foot", SupportRegion("left pad", (10, 20, 60, 120))),
            InsertSeat("right", "foot", SupportRegion("right pad", (60, 20, 110, 120))),
        )
        hosts = {
            "left": solid(10, 20, 10, 61, 120, 30),
            "right": solid(59, 20, 10, 110, 120, 30),
        }
        mounts = {
            "left": {"at": [40, 55], "rise": 30, "connector": "foot"},
            "right": {"at": [80, 75], "rise": 30, "connector": "foot"},
        }
        result = self.check_slot(seats=seats, hosts=hosts, mounts=mounts)
        self.assertEqual(list(result), ["left", "right"])

        mounts["left"]["at"] = [60, 55]
        mounts["right"]["at"] = [60, 55]
        with self.assertRaisesRegex(ValueError, "insert.*right.*duplicates.*left"):
            self.check_slot(seats=seats, hosts=hosts, mounts=mounts)

    def test_resolved_mount_omits_zero_rise_and_ignores_reference_mount(self):
        result = self.check_slot(
            triangles=solid(10, 20, 0, 110, 120, 60),
            mounts={
                "bed": {"at": [40, 55], "connector": "flat"},
                "crown": {"at": [80, 75], "rise": 60, "connector": "keyed"},
                "reference": {"at": [0, 0]},
            },
            hosts={
                "bed": solid(10, 20, -20, 110, 120, 0),
                "crown": solid(10, 20, 60, 110, 120, 90),
            },
            envelope_mm=(10, 20, 0, 110, 120, 60),
        )
        self.assertEqual(list(result), ["bed", "crown"])

    def test_mount_inside_hole_between_sample_centres(self):
        bed = (
            solid(10, 20, 10, 39, 120, 30)
            + solid(41, 20, 10, 110, 120, 30)
            + solid(39, 20, 10, 41, 54, 30)
            + solid(39, 56, 10, 41, 120, 30)
        )
        with self.assertRaisesRegex(ValueError, "insert.*bed.*host.*surface"):
            self.check_slot(
                hosts={"bed": bed, "crown": solid(10, 20, 60, 110, 120, 90)}
            )

    def test_partial_footprint_fails_even_with_valid_point_contact(self):
        hosts = {
            "bed": solid(10, 20, 10, 70, 120, 30),
            "crown": solid(10, 20, 60, 110, 120, 90),
        }
        with self.assertRaisesRegex(ValueError, "insert.*bed.*Coverage"):
            self.check_slot(hosts=hosts)
        with self.assertRaisesRegex(ValueError, "insert.*bed.*overhang"):
            self.check_slot(
                hosts=hosts,
                policy=SupportPolicy(
                    min_coverage=0.6, max_overhang_mm=39, sample_mm=20
                ),
            )

    def test_envelope_checks_actual_positioned_geometry(self):
        with self.assertRaisesRegex(ValueError, "insert.*envelope.*x"):
            self.check_slot(triangles=solid(9, 20, 30, 110, 120, 60))

    def test_seat_requirements(self):
        bed = InsertSeat("bed", "flat", SupportRegion("bearing", (10, 20, 110, 120)))
        for seats, error in (
            ((bed, bed), "insert.*bed.*unique"),
            (
                (
                    InsertSeat(
                        "left", "keyed", SupportRegion("cap", (10, 20, 110, 120), "+x")
                    ),
                ),
                "insert.*left.*vertical",
            ),
            (
                (
                    InsertSeat(
                        "crown", "keyed", SupportRegion("cap", (10, 20, 110, 120), "+z")
                    ),
                ),
                "insert.*bearing",
            ),
        ):
            with self.subTest(seats=seats), self.assertRaisesRegex(ValueError, error):
                self.check_slot(seats=seats)


if __name__ == "__main__":
    unittest.main()
