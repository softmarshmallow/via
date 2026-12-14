"""Small contract checks for the public Bellport assembly."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "steps"))
import itertools

from fronts import house
from harbour import bridge
from kit import Scene
from plots import lots


class Site(unittest.TestCase):
    def test_no_figures(self):
        from trade import details

        scene = Scene()
        details(scene)
        self.assertFalse(
            any(k.startswith("porter") or k == "host" for k in scene.groups)
        )

    def test_ridge_contact(self):
        from math import radians, sin

        from fronts import roof

        scene = Scene()
        f = scene.at("court/tiles", 0, 0, 2, 90)
        roof(f, 7.28, 5.8, 6.74, 1.32)
        for side in (-1, 1):
            row = scene.groups[f"court/tiles/finish/roll{side}_0"]["back"]
            self.assertAlmostEqual(
                row[4] + row[5] * sin(radians(row[10])) / 2,
                2 + 6.74 + 1.32 + 0.093,
                delta=0.00002,
            )

    def test_cap_course(self):
        from stone import intervals

        parts = intervals(8760, 1200, 12)
        self.assertEqual((parts[0][0], parts[-1][1]), (0, 8760))
        self.assertTrue(all(600 <= end - start <= 1200 for start, end in parts))
        self.assertTrue(
            all(b - a == 12 for (_, a), (b, _) in itertools.pairwise(parts))
        )
        with self.assertRaises(ValueError):
            intervals(400, 1200, 12)

    def test_cut_identity(self):
        def make(insert):
            f = Scene().at("stone", 0, 0, 0)
            if insert:
                f.prism("extra", "buff", [(0, 0), (4, 0), (3, 2)], 0.2)
            f.prism("key", "cut", [(0, 0), (1, 0), (0.5, 1)], 0.2)
            return f.parts["key"]

        self.assertEqual(make(False), make(True))

    def test_wedge_stock(self):
        from math import cos, pi, radians, sin

        from kit import arch

        scene = Scene()
        f = scene.at("ring", 0, 0, 0)
        arch(f, 3.65, 4.2, 0.5, 0.41, count=17)
        self.assertEqual(len(scene.profiles), 1)
        outline = next(iter(scene.profiles))
        for i, row in enumerate(f.parts.values()):
            theta = radians(row[10])
            for (x, z), direction, r in zip(
                outline, (i, i, i + 1, i + 1), (3.65, 4.06, 4.06, 3.65), strict=True
            ):
                self.assertAlmostEqual(
                    row[2] + x * cos(theta) - z * sin(theta),
                    r * cos(pi * direction / 17),
                    delta=0.00002,
                )
                self.assertAlmostEqual(
                    row[4] + z * cos(theta) + x * sin(theta),
                    4.2 + r * sin(pi * direction / 17),
                    delta=0.00002,
                )

    def test_lots(self):
        names = [row[0] for row in lots()]
        self.assertEqual(len(set(names)), len(names))
        self.assertTrue(64 <= len(names) <= 80)

    def test_duplicate(self):
        s = Scene()
        frame = s.at("front", 0, 0, 2)
        frame.box("door", "oak", (0, 0, 1), (1, 0.1, 2))
        with self.assertRaisesRegex(ValueError, "door"):
            frame.box("door", "oak", (0, 0, 1), (1, 0.1, 2))

    def test_off_axis_bridge(self):
        with self.assertRaisesRegex(ValueError, "align"):
            bridge(Scene(), {"west_bank": [3, -16, 2, 0], "east_bank": [22, -14, 2, 0]})

    def test_party_wall(self):
        s = Scene()
        for key, x, y, face, w, d, use, start, end in list(lots())[:6]:
            house(
                s.at(key, x, y, 2, face),
                w,
                d,
                use,
                start,
                end,
                1,
                {"open_shop": True, "balcony": False},
            )
        row = [s.groups["loggia_" + str(i)] for i in range(6)]
        self.assertEqual(sum("side-1" in g for g in row), 6)
        self.assertEqual(sum("side1" in g for g in row), 1)
        self.assertNotIn("rear", s.groups["loggia_2/shop"])
        self.assertIn("rear", s.groups["loggia_1/shop"])
        self.assertIn("wall", s.groups["loggia_2/upper0"])

    def test_bad_bearing(self):
        frame = Scene().at("front", 0, 0, 2)
        with self.assertRaisesRegex(ValueError, "rail"):
            frame.beam("rail", "oak", (0, 0, 1), (0, 0, 1), 0.1)


if __name__ == "__main__":
    unittest.main()
