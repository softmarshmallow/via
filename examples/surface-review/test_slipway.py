"""A ruler, an edit and deliberate misreadings of the same fixtures."""

from math import dist
import os
import sys
import unittest

import slipway as demo
import slipway_sheet
from slipway import g

if not sys.flags.isolated and os.getenv("VIA_TEST_SOURCE"):
    from lib.ways.sections import stations
else:
    from ways.sections import stations


class Material(unittest.TestCase):
    def test_delete_area_check_and_keep_three_lines(self):
        rows = dict(demo.sections())
        self.assertEqual(rows["Short side"]["missing_mm2"], 400 * 3000)
        self.assertIsNone(rows["Short side"]["first_gap_mm"]["0"])
        self.assertEqual(rows["Short side"]["first_gap_mm"]["500"]["deficit_mm"], 3000)
        for key, width in (("Full apron", 0), ("Slot", 15), ("Wider brief", 200), ("Refit", 0)):
            self.assertFalse(any(rows[key]["first_gap_mm"].values()))
            self.assertEqual(rows[key]["missing_mm2"], width * 3000)
        self.assertEqual(rows["Removed stock"]["missing_mm2"], 1400 * 3000)
        self.assertIsNone(rows["Lost capture"]["missing_mm2"])
        self.assertNotIn("first_gap_mm", rows["Lost capture"])

    def test_delete_repeated_area_guard(self):
        row = dict(demo.sections())["Wrong diagonal"]
        self.assertEqual(set(sum(row["request"], ())), set(sum(row["stock"], ())))
        self.assertEqual(row["pair_sum_mm2"], row["required_mm2"])
        self.assertEqual(row["repeated_mm2"], 1400 * 3000 // 4)
        self.assertIsNone(row["missing_mm2"])
        self.assertIsNone(row["first_gap_mm"]["0"])
        # At +500 the two diagonals cross this line 1/7 of the run from each end.
        gap = row["first_gap_mm"]["500"]
        self.assertEqual((gap["distance_mm"], gap["deficit_mm"]), (429, 2143))

    def test_edit_refit_and_restore_with_or_without_measure(self):
        base = demo.launch(700)
        delayed = demo.launch(800, stale=700)
        fitted = demo.launch(800)
        self.assertEqual(delayed, (fitted[0], base[1]))
        for key, job in (("Full apron", base), ("Wider brief", delayed), ("Refit", fitted)):
            row = dict(demo.sections())[key]
            self.assertEqual(job, (row["request"], row["stock"]))
        self.assertEqual(demo.launch(700), base)
        self.assertEqual(demo.backing(*base, 1), demo.backing(*demo.launch(700), 1))

    def test_change_use_only(self):
        rows = dict(demo.sections())
        for one, two, area in (("Open middle", "Cradle", 200 * 3000),
                               ("Panorama", "Two pictures", 180 * 1500)):
            self.assertEqual(rows[one]["stock"], rows[two]["stock"])
            self.assertEqual(rows[one]["missing_mm2"], area)
            self.assertEqual(rows[two]["missing_mm2"], 0)
        self.assertEqual(rows["Cradle"]["first_gap_mm"]["0"]["deficit_mm"], 3000)
        self.assertNotIn("first_gap_mm", rows["Panorama"])

    def test_same_projection_different_depth_and_duplicate_cover(self):
        panel = demo.screen(-400, 400)
        behind = tuple(tuple((x, y + 1, z) for x, y, z in tri) for tri in panel)
        self.assertEqual(demo.backing(panel, behind, 2)["missing_mm2"], 800 * 1500)
        self.assertIsNone(demo.backing(panel, panel + panel, 2)["missing_mm2"])

    def test_sheet_distinguishes_unseen_and_removed(self):
        rows = dict(demo.sections())
        text = "".join(slipway_sheet.sheet(dict(sections=rows, trestles=demo.trestles(),
                                                comparisons=list(demo.comparisons()))))
        self.assertEqual(text.count("<figure>"), 2 * len(rows))
        self.assertIn("Unknown · No capture", text)
        self.assertIn("4,200,000 mm² missing", text)

    def test_independent_tops_and_closed_solid(self):
        steps = demo.trestles()
        self.assertEqual(steps["individual"], [True] * 3)
        self.assertEqual(steps["incline"]["deficit_mm"], 500)
        self.assertEqual(steps["divided"], steps["incline"])
        case = demo.enclosure()
        self.assertEqual(case["rays"], (None, "case"))
        self.assertEqual(case["boundary"], dict(first=None, conflicts=[]))
        self.assertEqual(case["occupied"], ((-100, 600),))


class Selection(unittest.TestCase):
    def test_compare_with_all_eligible_parts_in_each_frame(self):
        rows = list(demo.comparisons())
        self.assertEqual(len(rows), 24)
        for name, total in (("eligible", 60), ("wide", 36), ("narrow", 20)):
            self.assertEqual(sum(len(row[name + "_ids"]) for row in rows), total)
        for row in rows:
            ref = row["eligible"]
            self.assertEqual(row["wide"], ref)
            rounded = row["frame"] == "turned" and row["seam"] == 332
            self.assertEqual([h["part"] for h in ref["conflicts"]],
                             [None] * rounded + ["fin"] + ["lip"] * row["lip"])
            self.assertEqual(row["narrow"] == ref, row["frame"] == "turned")
        lost = [r for r in rows if r["narrow"] != r["eligible"]]
        self.assertEqual(sum(r["narrow"]["first"] == r["eligible"]["first"] for r in lost), 4)

    def test_exact_and_quantized_placement(self):
        local, exact, rounded = [demo.fixture(cut, transform) for cut, transform in
                                 ((320, lambda p: p), (320, demo.turn), (332, demo.turn))]
        for (route, bed, parts), position in zip((local, exact), ((550, 0, 138), (380, 410, 202))):
            hit = demo.inspect(route, bed, parts[:1])["first"]
            self.assertEqual((hit["at_mm"], hit["deficit_mm"], hit["source"]), (position, 25, "collider"))
        route, bed, parts = rounded
        solids = [part for part in parts if part.category == "solid"]
        hard = demo.inspect(route, bed, solids)
        soft = demo.inspect(route, bed, solids, tolerance=1)
        self.assertEqual(hard["first"]["deficit_mm"], 1000)
        self.assertEqual(soft["first"]["part"], "lip")
        self.assertEqual(hard["conflicts"], soft["conflicts"])
        self.assertEqual(hard["conflicts"][0]["reason"], "support")

    def test_filtering_categories_and_height_before_comparing(self):
        route, bed, parts = demo.fixture(320, lambda p: p)
        # A nearer decoration participates in clearance if supplied. The low plate never does.
        without_lip = [p for p in parts if p.id != "lip"]
        all_parts = demo.inspect(route, bed, without_lip)
        eligible = demo.inspect(route, bed, [p for p in without_lip if p.category == "solid"])
        self.assertEqual(all_parts["first"]["part"], "flag")
        self.assertEqual(eligible["first"]["part"], "fin")
        self.assertEqual(all_parts["conflicts"], eligible["conflicts"])
        self.assertEqual([h["part"] for h in eligible["conflicts"]], ["fin"])

    def test_recomputed_stations_have_a_different_pitch(self):
        # Reuse the five terrain strips. Compare count and rounded pitch separately.
        p = ((0, 0), (1002, 0))
        q = tuple(demo.turn((*xy, 0))[:2] for xy in p)
        attrs = dict(width=0.3, shoulder=0, camber=0, z0=0, z1=0)

        def centre(path):
            return [xy for _, name, xy, _ in stations(path, attrs, 167, [dist(*path)]) if name == "centre"]

        fixed = [demo.turn((*xy, 0))[:2] for xy in centre(p)]
        self.assertEqual((len(fixed), len(centre(q))), (7, 8))
        self.assertGreater(dist(fixed[0], fixed[1]), 167)
        fresh = centre(((0, 0), (200, 267)))
        self.assertEqual(fresh, [(0, 0), (100, 134), (200, 267)])
        self.assertGreater(dist(fresh[0], fresh[1]), 167)

    def test_endpoint_and_approach(self):
        route, bed, parts = demo.fixture(320, lambda p: p)
        lip = [part for part in parts if part.id == "lip"]
        for start, blocked in ((0, True), (20, True), (120, False)):
            query = ((start, 0, start // 4), route[1])
            self.assertEqual(bool(demo.inspect(query, bed, lip)["first"]), blocked)
            self.assertIsNone(demo.inspect(query, bed, [])["first"])
        for x, first, overlap in ((-1, False, False), (0, True, False), (1, True, True)):
            panel = g.Part("stop", demo.quad((x, -40, 20), (x, 40, 20), (x, 40, 80), (x, -40, 80)))
            observed = demo.inspect(route, bed, demo.crop(route, [panel], 150))
            self.assertEqual((bool(observed["first"]), bool(observed["conflicts"])), (first, overlap))
