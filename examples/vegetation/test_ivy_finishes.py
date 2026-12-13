"""Exercise the optional ivy finishes on the same folded support."""

import unittest

from climbing_wall.bake import LEAF_FINISHES, RECIPE, ROOT, dress, leaf_color, support
from vegetation.growth.climbing import cling


class IvyFinishes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        faces, solids, blockers = support("corner")
        cls.plant = cling(
            "ivy", faces, ROOT, profile="ivy", **RECIPE, blockers=blockers
        )
        cls.exclusions = solids + blockers

    def render_data(self, **options):
        wood, foliage, counts = dress(self.plant, exclusions=self.exclusions, **options)
        geometry, blades = [], []
        for feature, _, xyz, normals, colors, uvs, _ in foliage._output_streams():
            geometry.append((feature, xyz, normals))
            if uvs is not None:
                blades.append((colors, uvs))
            else:
                geometry.append(colors)  # Petioles keep their original colour.
        return (wood.streams, counts, geometry), blades, foliage.materials

    def test_fixed_growth_and_materials(self):
        reference, matte, _ = self.render_data(leaf_finish="matte")
        images = {
            "balanced-tissue": "leaf-surface",
            "scanned": "ivy029-color",
            "tintable": "ivy029-neutral",
        }
        for finish in LEAF_FINISHES:
            with self.subTest(finish=finish):
                shapes, blades, materials = self.render_data(leaf_finish=finish)
                self.assertEqual(shapes, reference)
                self.assertEqual(
                    list(materials), [images[finish]] if finish in images else []
                )
                for material in materials.values():
                    self.assertTrue(material["doubleSided"])
                    self.assertEqual(material.get("alphaMode", "OPAQUE"), "OPAQUE")
                    self.assertEqual(
                        material["pbrMetallicRoughness"]["roughnessFactor"], 0.93
                    )
                if finish == "matte":
                    self.assertEqual(blades, matte)
                elif finish == "scanned":
                    for colors, _ in blades:
                        self.assertEqual(colors[::3], colors[1::3])
                        self.assertEqual(colors[::3], colors[2::3])
                elif finish == "tintable":
                    self.assert_atlas(matte, blades)
                    alternate, red, autumn_materials = self.render_data(autumn=True)
                    self.assertEqual(autumn_materials, materials)
                    self.assertEqual(alternate, reference)
                    self.assertEqual([uv for _, uv in blades], [uv for _, uv in red])
                    self.assertNotEqual(blades[0][0], red[0][0])

    def assert_atlas(self, matte, blades):
        quadrants = set()
        for (_, local), (_, atlas) in zip(matte, blades, strict=True):
            # Each blade has two sides of 15 triangles, 3 UV pairs per triangle.
            for first in range(0, len(local), 180):
                tile = tuple(int(2 * atlas[first + i]) for i in range(2))
                quadrants.add(tile)
                for i in range(first, first + 180):
                    self.assertAlmostEqual(
                        2 * atlas[i] - tile[i % 2], local[i], places=6
                    )
        self.assertEqual(quadrants, {(0, 0), (1, 0), (0, 1), (1, 1)})

    def test_controls(self):
        for kwargs in ({"stage": "baseline"}, {"leaf_surface": True}, {"autumn": True}):
            with self.assertRaises(ValueError):
                dress(self.plant, leaf_finish="scanned", **kwargs)
        rgb = (0.035, 0.108, 0.023)
        for finish, mean in (("balanced-tissue", 0.513), ("tintable", 0.50443)):
            for channel, target in zip(leaf_color(rgb, finish), rgb):
                self.assertAlmostEqual(channel * mean, target, delta=0.003)
