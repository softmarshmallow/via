"""Checks for independent skeleton and crown treatments."""

import math
import unittest
from unittest.mock import patch

import art
from mesh import Mesh
from vegetation.growth import tree


class SiteSpecimenTest(unittest.TestCase):
    def test_removing_the_bank_removes_the_guide(self):
        ordinary = tree(seed=17, height=5.8)
        flat = art.terrain_grade(art.BENT, art.flat_basal_height)
        self.assertEqual(flat, (0.0, (0.0, 0.0)))
        self.assertEqual(art.site_specimen_axes(*flat), ordinary)
        self.assertEqual(
            art.site_specimen_axes(*art.terrain_grade(art.CONTROL)), ordinary
        )

    def test_the_sweep_tracks_sampled_grade_and_aspect(self):
        grade, aspect = art.terrain_grade(art.BENT)
        self.assertAlmostEqual(grade, 22, delta=0.5)
        self.assertGreater(aspect[0], 0.99)
        east = art.site_specimen_axes(grade, aspect)[0].points
        north_grade = art.terrain_grade(
            (0, 0), lambda _x, y: -y * math.tan(math.radians(22))
        )
        gentle_grade = art.terrain_grade((0, 0), lambda x, _y: -0.25 * x)
        north = art.site_specimen_axes(*north_grade)[0].points
        gentle = art.site_specimen_axes(*gentle_grade)[0].points
        self.assertGreater(east[1][0], east[1][2])
        self.assertAlmostEqual(north[1][0], 0)
        self.assertGreater(north[1][1], north[1][2])
        self.assertLess(gentle[1][0], east[1][0])
        self.assertEqual(east[-1][:2], east[-2][:2])


class CrownTreatmentTest(unittest.TestCase):
    def test_one_tree_mixes_crown_treatments_without_changing_axes(self):
        axes = tree(seed=17)
        replacement = axes[1]
        untreated = Mesh()
        art.specimen(untreated, "tree", axes, (0, 0, 0), "natural", 17, 0.75)

        mixed = Mesh()
        with (
            patch.object(art, "natural_cluster", wraps=art.natural_cluster) as natural,
            patch.object(art, "mosaic_cluster", wraps=art.mosaic_cluster) as mosaic,
        ):
            art.specimen(
                mixed,
                "tree",
                axes,
                (0, 0, 0),
                "natural",
                17,
                0.75,
                axis_styles={replacement.id: "mosaic"},
            )
        self.assertEqual(mosaic.call_count, 1)
        self.assertEqual(mosaic.call_args.args[1], replacement.points[-1])
        self.assertEqual(natural.call_count, len(axes) - 2)
        for feature in ("tree.trunk", "tree.axes"):
            self.assertEqual(
                mixed.streams[feature, False], untreated.streams[feature, False]
            )
        self.assertNotEqual(
            mixed.streams["tree.crown", True], untreated.streams["tree.crown", True]
        )
