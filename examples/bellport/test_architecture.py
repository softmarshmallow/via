"""Small construction vectors. Run with the same interpreter as prepare.py."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "steps"))
import architecture as design
from kit import Scene


class Construction(unittest.TestCase):
    def test_run(self):
        self.assertEqual(design.cloth(20000)["crossing"], (-1800, 1800))
        self.assertEqual(design.cloth(26000)["crossing"], (-1800, 1800))
        self.assertEqual(sum(b - a for a, b in design.cloth(26000).values()), 26000)
        for w in (7000, 0, -10):
            with self.assertRaisesRegex(ValueError, "span"):
                design.cloth(w)

    def test_split(self):
        self.assertEqual(design.lease(False), {"ink": (0, 7000)})
        self.assertEqual(design.lease(True), {"tea": (0, 3300), "ink": (3300, 7000)})
        with self.assertRaisesRegex(ValueError, "ink"):
            design.front(Scene().at("ink", 0, 0, 0), 2.4, "ink")

    def test_crowns(self):
        for floors in (1, 2, 3):
            scene = Scene()
            design.dwelling(scene.at("house", 0, 0, 0), floors, False, False)
            self.assertEqual(
                len([k for k in scene.groups if k.endswith("/sash")]), floors
            )
            self.assertIn("house/roof/valley", scene.groups)

    def test_one_pier(self):
        for width in (20000, 26000):
            scene = Scene()
            design.bourse(scene.at("row", 0, 0, 0), design.cloth(width), False)
            self.assertEqual(
                sum("/pier/" in k and "shaft" in g for k, g in scene.groups.items()), 6
            )
            self.assertNotIn("row/stall/crossing", scene.groups)


class Ownership(unittest.TestCase):
    def test_no_shared_jetty_skin(self):
        sys.path.insert(0, str(Path(__file__).parent))
        from review import quad, surfaces

        for levels in (1, 2, 3):
            scene = Scene()
            design.dwelling(scene.at("house", 29, 50, 2), levels, False, False)
            for sign in (-1, 1):
                faces = []
                for group, parts in scene.groups.items():
                    if group not in ("house/parlour", "house/looms", "house/loft"):
                        continue
                    for name in ("jetty", f"side{sign}", f"return{sign}"):
                        if name in parts:
                            for i, t in enumerate(
                                quad(parts[name], 0, int(sign > 0), 1000000)
                            ):
                                faces.append(
                                    surfaces.Face(
                                        group + "/" + name, "cheek/" + str(i), t
                                    )
                                )
                self.assertIsNone(next(surfaces.overlaps(faces), None))

    def test_sills_and_corners(self):
        from palace import tower
        from precinct import church

        s = Scene()
        church(s.at("church", 0, 0, 0), False)
        tower(s.at("tower", 0, 0, 0), "bell")
        for name in ("drip", "frieze", "eave"):
            a, b = [s.groups[f"tower/finish/axis{i}/face"][name] for i in range(2)]
            self.assertAlmostEqual(b[5], 2 * abs(a[3]) - a[6])
            self.assertAlmostEqual(a[5], 2 * abs(b[2]) + b[6])
        self.assertLess(s.groups["church/loft0"]["sill"][5], 0.8)


if __name__ == "__main__":
    unittest.main()
