"""Direct directional visibility, Appearance §§3.2 and 4.1."""

import math
from pathlib import Path
import tomllib
import unittest

if not __package__:
    __package__ = "lib.appearance"

from .visibility import Cover, Visibility, directional_visibility
from .geometry import GeometryError, Rectangle


def query(point, inputs):
    covers = None
    if "covers" in inputs:
        covers = []
        for item in inputs["covers"]:
            shape = {key: item[key] for key in ("centre_mm", "half_mm", "axes") if key in item}
            covers.append(Cover(Rectangle(**shape), item["height_mm"], item.get("opening", False)))
    return directional_visibility(point, inputs["directions"], inputs["weights"], covers)


class DirectionalVisibility(unittest.TestCase):
    def test_reference_vectors(self):
        path = Path(__file__).resolve().parents[2] / "spec/vectors/appearance/geometry.toml"
        rows = tomllib.loads(path.read_text(encoding="utf-8"))["vector"]
        vectors = {name: row for name, row in rows.items() if row["family"] == "visibility"}
        self.assertEqual(set(vectors), {
            "cover_middle", "cover_raised", "cover_edge", "cover_overlap",
            "cover_empty", "cover_missing", "cover_opening", "cover_invalid",
        })
        for name, row in vectors.items():
            inputs, expected = row["input"], row["expected"]
            if isinstance(inputs, list):
                for i, (bad, error) in enumerate(zip(inputs, expected, strict=True)):
                    with self.subTest(vector=name, index=i):
                        self.assert_unresolved(bad, error)
            elif "reason" in expected:
                with self.subTest(vector=name):
                    self.assert_unresolved(inputs, expected)
            else:
                if "points_mm" in inputs:
                    probes = zip(
                        inputs["points_mm"], expected["blocked"], expected["open_fraction"], strict=True,
                    )
                else:
                    probes = [(inputs["point_mm"], expected["blocked"], expected["open_fraction"])]
                for point, blocked, fraction in probes:
                    with self.subTest(vector=name, point=point):
                        result = query(point, inputs)
                        self.assertEqual(result.blocked, tuple(blocked))
                        self.assertAlmostEqual(result.open_fraction, fraction, delta=0.000001)

    def assert_unresolved(self, inputs, expected):
        with self.assertRaises(GeometryError) as error:
            query(inputs["point_mm"], inputs)
        self.assertEqual(error.exception.outcome, expected["outcome"])
        self.assertEqual(error.exception.reason, expected["reason"])

    def test_closed_edge_before_rounding(self):
        # A float addition would put 0.1 + 0.2 just beyond the closed edge.
        cover = Cover(Rectangle((0, 0), (0.3, 1)), 0.2)
        for x, hit in [(0.1, True), (math.nextafter(0.1, 1), False)]:
            with self.subTest(x=x):
                result = directional_visibility((x, 0), [(1, 0, 1), (3, 0, 3)], [1, 2], [cover])
                self.assertEqual(result, Visibility((hit, hit), 0.0 if hit else 1.0))

    def test_rotated_cover_and_reordered_paths(self):
        cover = Cover(Rectangle((2, 1), (5, 2), ((0.6, 0.8), (-0.8, 0.6))), 5)
        # (3, 4) is the local X limit. Step another millimetre along that axis.
        paths = [(3, 4, 5), (3.6, 4.8, 5)]
        first = directional_visibility((2, 1), paths, [1, 2], [cover])
        other = directional_visibility((2, 1), paths[::-1], [2, 1], [cover, cover])
        self.assertEqual(first, Visibility((True, False), 2 / 3))
        self.assertEqual(other, Visibility((False, True), 2 / 3))

    def test_missing_and_malformed_inputs(self):
        with self.assertRaises(GeometryError) as error:
            directional_visibility((0, 0), [(0, 0, 1)], [1])
        self.assertEqual(error.exception.reason, "missing_covers")
        for args in (
            ((0, 0), [(0, 0, 1)], [], []),
            ((0, 0), [(0, 0, 1)], [1, 2], []),
            ((0, 0), [], [], []),
            ((0, 0), [(0, 1)], [1], []),
            ((math.nan, 0), [(0, 0, 1)], [1], []),
            ((0, 0), [(0, math.inf, 1)], [1], []),
            ((0, 0), [(0, 0, 1)], [math.inf], []),
            ((0, 0), [(0, 0, 1)], [1], [None]),
            ((0, 0), [(0, 0, 1)], [1], {}),
        ):
            with self.subTest(args=args), self.assertRaises(GeometryError):
                directional_visibility(*args)

    def test_invalid_cover(self):
        rect = Rectangle((0, 0), (1, 1))
        for args in ((None, 1), (rect, math.nan), (rect, -1), (rect, 1, None)):
            with self.subTest(args=args), self.assertRaises(GeometryError):
                Cover(*args)
