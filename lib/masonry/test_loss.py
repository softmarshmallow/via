"""Conformance vectors for deriving damage from an accepted stock inventory."""

import unittest
from dataclasses import replace

# Discovery rooted at lib/masonry imports this file as a top-level module.
if not __package__:
    __package__ = "lib.masonry"

from .curve import SupportPolicy
from .loss import (
    Breach,
    CourseOpening,
    CourseStone,
    RubblePlacement,
    check_damage,
    plan_damage,
    solid_part,
)


def stone(name, course, x0, x1, z0=0, z1=100, *, fixed=False):
    return CourseStone(name, course, (x0, 0, z0, x1, 100, z1), fixed)


BASE = stone("base", "foundation", 0, 600, -50, 0, fixed=True)
GROUND = CourseStone("yard", "ground", (0, 200, -50, 600, 400, 0), fixed=True)
EDGE = stone("edge", "crest", 100, 400)
BREACH = Breach("washout", "crest", (200, 310))


class DamageTests(unittest.TestCase):
    def test_fixed_roots_and_authored_openings_conflict_with_stock_edits(self):
        with self.assertRaisesRegex(ValueError, r"erosion.*base.*fixed"):
            plan_damage((BASE,), (Breach("erosion", "foundation", (50, 100)),))
        with self.assertRaisesRegex(ValueError, r"doorway.*edge.*opening"):
            plan_damage(
                (BASE, EDGE),
                (BREACH,),
                openings=(CourseOpening("doorway", "crest", (100, 200)),),
            )

    def test_bad_intact_fit_and_too_small_remnant_cannot_create_rubble(self):
        with self.assertRaisesRegex(ValueError, r"intact.*edge.*support"):
            plan_damage((EDGE,), (BREACH,))
        with self.assertRaisesRegex(
            ValueError, r"intact.*edge.*neighbor.*interference"
        ):
            plan_damage((BASE, EDGE, stone("neighbor", "crest", 390, 510)), (BREACH,))
        with self.assertRaisesRegex(ValueError, r"washout.*edge.*10 mm.*remnant"):
            plan_damage(
                (BASE, EDGE), (replace(BREACH, span_mm=(110, 400)),), min_remnant_mm=20
            )

    def test_facing_depth_cannot_accidentally_remove_the_entire_stock(self):
        with self.assertRaisesRegex(ValueError, r"washout.*edge.*retain.*depth"):
            plan_damage((BASE, EDGE), (replace(BREACH, facing_depth_mm=100),))

    def test_after_cut_floating_stone_is_an_error(self):
        cap = stone("cap", "cap", 100, 400, 100, 200)
        with self.assertRaisesRegex(ValueError, r"damaged.*cap.*support"):
            plan_damage((BASE, EDGE, cap), (BREACH,))
        with self.assertRaisesRegex(ValueError, r"require_anchor"):
            plan_damage(
                (BASE, EDGE), (BREACH,), policy=SupportPolicy(require_anchor=False)
            )

    def test_optional_rubble_requires_mass_provenance_volume_and_ground(self):
        rubble = RubblePlacement(
            "fallen", "edge__washout", (220, 240, 0, 290, 310, 60), "yard"
        )
        parts = (BASE, GROUND, EDGE)
        losses = plan_damage(parts, (BREACH,)).losses
        self.assertEqual(plan_damage(parts, (BREACH,), rubble=(rubble,)).losses, losses)
        with self.assertRaisesRegex(ValueError, r"fallen.*mass loss"):
            plan_damage(parts, (replace(BREACH, facing_depth_mm=20),), rubble=(rubble,))
        with self.assertRaisesRegex(ValueError, r"fallen.*mass loss"):
            plan_damage(parts, (BREACH,), rubble=(replace(rubble, loss_id="opening"),))
        with self.assertRaisesRegex(ValueError, r"edge__washout.*volume"):
            huge = replace(rubble, bounds_mm=(220, 240, 0, 390, 360, 100))
            plan_damage(parts, (BREACH,), rubble=(huge,))
        with self.assertRaisesRegex(ValueError, r"fallen.*yard.*fixed"):
            plan_damage((BASE, EDGE), (BREACH,), rubble=(rubble,))
        with self.assertRaisesRegex(ValueError, r"damaged.*fallen.*support"):
            floated = replace(rubble, bounds_mm=(220, 240, 20, 290, 310, 80))
            plan_damage(parts, (BREACH,), rubble=(floated,))
        with self.assertRaisesRegex(
            ValueError, r"damaged.*fallen.*second.*interference"
        ):
            plan_damage(parts, (BREACH,), rubble=(rubble, replace(rubble, id="second")))

    def test_opening_is_preserved_and_a_through_cut_records_both_survivors(self):
        opening = CourseOpening("doorway", "crest", (450, 550))
        plan = plan_damage((BASE, EDGE), (BREACH,), openings=(opening,))
        self.assertEqual(plan.openings, (opening,))
        self.assertEqual(
            [part.id for part in plan.survivors], ["base", "edge__left", "edge__right"]
        )
        (loss,) = plan.losses
        self.assertEqual(
            (loss.id, loss.source_id, loss.breach_id, loss.kind),
            ("edge__washout", "edge", "washout", "mass"),
        )
        self.assertEqual(loss.bounds_mm, (200, 0, 0, 310, 100, 100))
        self.assertEqual(plan.survivors[-1].boxes_mm, ((310, 0, 0, 400, 100, 100),))
        self.assertEqual(
            plan_damage(
                (BASE, EDGE),
                (replace(BREACH, span_mm=(400, 550)),),
                openings=(opening,),
            ).losses,
            (),
        )

    def test_facing_cut_keeps_one_member_and_the_bearing_behind_it(self):
        plan = plan_damage((EDGE, BASE), (replace(BREACH, facing_depth_mm=20),))
        base, edge = plan.survivors
        self.assertEqual((base.id, edge.id), ("base", "edge"))
        self.assertEqual(len(edge.boxes_mm), 3)
        self.assertIn((200, 20, 0, 310, 100, 100), edge.boxes_mm)
        self.assertEqual(plan.losses[0].kind, "facing")

    def test_effective_edges_and_unaffected_ids_survive_independent_edits(self):
        far = stone("far", "crest", 440, 580)
        inputs = (BASE, EDGE, far)
        named = replace(BREACH, jitter_mm=20)
        original = plan_damage(inputs, (named,), seed=7)
        self.assertEqual(plan_damage(reversed(inputs), (named,), seed=7), original)
        reseeded = plan_damage(inputs, (named,), seed=8)
        wider = plan_damage(inputs, (replace(named, span_mm=(175, 335)),), seed=7)
        repitched = plan_damage(
            (BASE, replace(EDGE, bounds_mm=(90, 0, 0, 410, 100, 100)), far),
            (named,),
            seed=7,
        )
        self.assertNotEqual(reseeded.breaches, original.breaches)
        self.assertNotEqual(wider.breaches, original.breaches)
        self.assertEqual(repitched.breaches, original.breaches)
        for edited in (reseeded, wider, repitched):
            self.assertEqual(edited.survivors[-1], original.survivors[-1])
        self.assertTrue(
            all(
                abs(a - b) <= 20
                for a, b in zip(
                    original.breaches[0].span_mm, BREACH.span_mm, strict=True
                )
            )
        )

    def test_final_dressed_geometry_has_to_cover_every_expected_part(self):
        plan = plan_damage((BASE, EDGE), (BREACH,))
        parts = tuple(solid_part(part.id, part.boxes_mm) for part in plan.survivors)
        self.assertEqual(set(check_damage(plan, parts)), {"edge__left", "edge__right"})
        with self.assertRaisesRegex(ValueError, r"final.*edge__right.*missing"):
            check_damage(plan, parts[:-1])
        floating = solid_part("edge__right", ((310, 0, 30, 400, 100, 100),))
        with self.assertRaisesRegex(ValueError, r"final.*edge__right.*support"):
            check_damage(plan, (*parts[:-1], floating))

    def test_ambiguous_or_non_integral_authoring_does_not_retry_as_loss(self):
        for breach in (
            replace(BREACH, jitter_mm=60),
            replace(BREACH, span_mm=(10.0, 100)),
        ):
            with self.assertRaisesRegex(ValueError, "washout"):
                plan_damage((BASE, EDGE), (breach,))
        with self.assertRaisesRegex(ValueError, r"same course.*crest"):
            plan_damage((BASE, EDGE), (BREACH, replace(BREACH, id="next")))
        with self.assertRaisesRegex(ValueError, r"edge__left.*duplicate"):
            plan_damage((BASE, EDGE, stone("edge__left", "crest", 440, 580)), (BREACH,))
