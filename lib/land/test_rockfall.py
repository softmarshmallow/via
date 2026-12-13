"""Grounding and edit locality for source-linked rockfalls."""

import unittest
from dataclasses import replace
from itertools import combinations

if not __package__:
    __package__ = "lib.land"

from .rockfall import RockfallHero, RockfallRecipe, RockfallSite, build_rockfall


def _flat(points):
    return [0 for _ in points]


class RockfallTests(unittest.TestCase):
    def test_relocating_source_rotates_scar_and_debris(self):
        west = RockfallSite((0, 0, 2200), (400, 0, 0), (2, 0))
        east = RockfallSite((10000, 0, 2200), (9600, 0, 0), (-1, 0))
        recipe = RockfallRecipe(
            "fracture", heroes=(RockfallHero("leaning", 1800, 330, 700, 12, -25, 4),)
        )

        a = build_rockfall(recipe, {"fracture": west}.get, _flat)
        b = build_rockfall(recipe, {"fracture": east}.get, _flat)

        assert a.deform(0, 0, 2200) == (-west.depth_mm, 0, 2200)
        assert b.deform(10000, 0, 2200) == (10000 + east.depth_mm, 0, 2200)
        assert a.deform(10000, 0, 2200) == (10000, 0, 2200)
        assert a.deform(0, west.width_mm, 2200) == (0, west.width_mm, 2200)
        for moved, original in zip(b.debris, a.debris, strict=True):
            assert moved == replace(
                original,
                x_mm=10000 - original.x_mm,
                y_mm=-original.y_mm,
                yaw_deg=(original.yaw_deg + 180) % 360,
            )
        hero = a.debris[0]
        assert (hero.x_mm, hero.y_mm, hero.z_mm) == (2200, 330, 0)
        assert (hero.pitch_deg, hero.roll_deg) == (-25, 4)

    def test_independent_generated_and_explicit_poses(self):
        sites = {
            "first": RockfallSite((0, 0, 2200), (400, 0, 0), (1, 0)),
            "second": RockfallSite((0, 12000, 2200), (400, 12000, 0), (1, 0)),
        }
        first = RockfallRecipe("first", heroes=(RockfallHero("hero", 1500),))
        second = RockfallRecipe("second")
        original = build_rockfall(first, sites.get, _flat)
        unrelated = build_rockfall(second, sites.get, _flat)

        larger = build_rockfall(replace(first, count=20), sites.get, _flat)
        reauthored = build_rockfall(
            replace(first, heroes=(replace(first.heroes[0], distance_mm=1000),)),
            sites.get,
            _flat,
        )
        reseeded = build_rockfall(replace(first, seed=99), sites.get, _flat)
        assert larger.debris[: len(original.debris)] == original.debris
        assert reauthored.debris[0] != original.debris[0]
        assert reauthored.debris[1:] == original.debris[1:]
        assert reseeded.debris[0] == original.debris[0]
        assert reseeded.debris[1:] != original.debris[1:]
        sites["first"] = replace(sites["first"], outward=(-1, 0))
        assert build_rockfall(second, sites.get, _flat) == unrelated

    def test_runout_crosses_descending_terraces_and_stops_at_berm(self):
        site = RockfallSite((0, 0, 2200), (0, 0, 0), (1, 0))

        def terrace(points):
            return [0 if x < 1900 else -600 if x < 4100 else 900 for x, _ in points]

        recipe = RockfallRecipe("fracture", count=50)
        field = build_rockfall(recipe, {"fracture": site}.get, terrace)

        assert 30 <= len(field.debris) < 50
        assert max(block.x_mm for block in field.debris) > 3000
        assert {block.z_mm for block in field.debris} == {0, -600}
        for block in field.debris:
            radius = block.size_mm // 2
            assert block.x_mm + radius < 4100
            assert terrace(((block.x_mm - radius, block.y_mm),))[0] == block.z_mm
            assert terrace(((block.x_mm + radius, block.y_mm),))[0] == block.z_mm

    def test_reports_unresolved_source_missing_ground_and_unsupported_hero(self):
        recipe = RockfallRecipe("fracture")
        site = RockfallSite((0, 0, 2200), (0, 0, 0), (1, 0))
        with self.assertRaisesRegex(
            ValueError, "source 'fracture' could not be resolved"
        ):
            build_rockfall(recipe, {}.get, _flat)
        with self.assertRaisesRegex(
            ValueError, "'fracture': missing ground.*'debris-0'"
        ):
            build_rockfall(
                recipe, {"fracture": site}.get, lambda points: [None] * len(points)
            )
        explicit = replace(recipe, count=0, heroes=(RockfallHero("leaning", 2000),))
        with self.assertRaisesRegex(ValueError, "'leaning' has no supported landing"):
            build_rockfall(
                explicit,
                {"fracture": site}.get,
                lambda points: [0 if x < 2000 else 1000 for x, _ in points],
            )

    def test_gradual_rise_limits_runout_and_reserves_pinned_blocks(self):
        site = RockfallSite((0, 0, 2200), (0, 0, 0), (1, 0))
        hero = RockfallHero("pinned", 1800, size_mm=550)
        recipe = RockfallRecipe("fracture", count=40, heroes=(hero,))

        def grade(points):
            return [max(0, x - 1500) // 4 for x, _ in points]

        field = build_rockfall(recipe, {"fracture": site}.get, grade)
        assert field.debris[0].hero
        assert max(block.x_mm for block in field.debris) <= 2150
        for a, b in combinations(field.debris, 2):
            squared_distance = (a.x_mm - b.x_mm) ** 2 + (a.y_mm - b.y_mm) ** 2
            assert 16 * squared_distance >= (a.size_mm + b.size_mm) ** 2

    def test_supported_planar_slope_retains_hero_attitude(self):
        site = RockfallSite((0, 0, 2200), (0, 0, 0), (1, 0))
        hero = RockfallHero("pinned", 1800, 120, 680, 23, -30, 8)
        recipe = RockfallRecipe("fracture", heroes=(hero,))

        def slope(points):
            return [(-11 * x + 2 * y) // 20 for x, y in points]

        field = build_rockfall(recipe, {"fracture": site}.get, slope)
        assert len(field.debris) == 13
        block = field.debris[0]
        assert (block.x_mm, block.y_mm) == (1800, 120)
        assert block.z_mm == slope(((block.x_mm, block.y_mm),))[0]
        assert (block.yaw_deg, block.pitch_deg, block.roll_deg) == (23, -30, 8)
        for block in field.debris:
            x_grade, y_grade = block.support_gradient
            self.assertAlmostEqual(x_grade, -0.55, places=2)
            self.assertAlmostEqual(y_grade, 0.10, places=2)
            assert block.z_mm == slope(((block.x_mm, block.y_mm),))[0]

    def test_chute_carries_blocks_to_a_lower_catch_shelf(self):
        site = RockfallSite((0, 0, 2200), (0, 0, 0), (1, 0))
        recipe = RockfallRecipe("fracture", count=40)

        def chute_then_shelf(points):
            return [-3 * min(x, 2500) for x, _ in points]

        field = build_rockfall(recipe, {"fracture": site}.get, chute_then_shelf)
        assert 0 < len(field.debris) < recipe.count
        assert all(block.x_mm > 2500 and block.z_mm == -7500 for block in field.debris)
        pinned = replace(recipe, count=0, heroes=(RockfallHero("chute-pin", 1500),))
        with self.assertRaisesRegex(ValueError, "'chute-pin' has no supported landing"):
            build_rockfall(pinned, {"fracture": site}.get, chute_then_shelf)
