"""Analytical counts for benchmark cells, including diagonal-only candidates."""

import unittest

import workload
from test_study import s


class Workload(unittest.TestCase):
    def test_moving_upper_half_changes_results(self):
        rows = workload.tiles(1, 1)
        a = workload.consume(s.overlaps(workload.convert(s, rows), near_um=125))[0]
        source, number, tri = rows[-1]
        rows[-1] = (source, number, tuple((x, y, z + 1) for x, y, z in tri))
        b = workload.consume(s.overlaps(workload.convert(s, rows), near_um=125))[0]
        self.assertEqual(a["reasons"], {"near_parallel": 2})
        self.assertEqual(b["reasons"], {"near_parallel": 1})
        self.assertNotEqual(a["sha256"], b["sha256"])

    def test_small(self):
        for n, k in ((2, 1), (1, 2), (3, 4)):
            faces = workload.convert(s, workload.tiles(n, k))
            stats = s.Stats()
            hits = list(s.overlaps(faces, near_um=125, stats=stats))
            self.assertEqual(stats.faces, 4 * n * k)
            self.assertEqual(stats.candidates, n * 4 * k * (4 * k - 1) // 2)
            self.assertEqual(stats.findings, n * 2 * k * (2 * k - 1))
            self.assertEqual(sum(h.reason == "near_parallel" for h in hits), 2 * n * k * k)
            self.assertTrue(all(h.area_mm2 == 4000 for h in hits))
            self.assertEqual(
                workload.consume(iter(hits))[0],
                workload.consume(s.overlaps(reversed(faces), near_um=125))[0],
            )
