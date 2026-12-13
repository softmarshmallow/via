"""Compare the dense preview against the independent scalar field."""

import unittest

import numpy as np

from examples.dunes.ripple_batch import PreviewRipples
from lib.land.wind_ripples import WindRipples


class RippleBatchTests(unittest.TestCase):
    def test_batch_matches_posts(self):
        x = np.arange(-4, 4, 1 / 16)
        y = x[:, None]
        weights = (x + 4) / 8
        for bearing in (45, 90):
            field = WindRipples(wind_to_deg=bearing)
            preview = PreviewRipples(wind_to_deg=bearing)
            dense = preview.samples(x, y, mask=weights)
            expected = [
                [field.relief(a, b, float(w)) for a, w in zip(x, weights)] for b in x
            ]
            np.testing.assert_array_equal(dense, expected)
            np.testing.assert_array_equal(
                dense[:, :60], preview.samples(x[:60], y, weights[:60])
            )

    def test_sparse_and_empty(self):
        x = np.array([-10000, 0, 10000])
        expected = [WindRipples().relief(a, 0) for a in x]
        np.testing.assert_array_equal(PreviewRipples().samples(x, 0), expected)
        self.assertEqual(PreviewRipples().samples([], 0).size, 0)

    def test_invalid_input(self):
        for x, weight in ((np.inf, 1), (0, -0.1), (0, np.nan), (1, 1.1)):
            with self.assertRaises(ValueError):
                PreviewRipples().samples(x, 0, weight)
