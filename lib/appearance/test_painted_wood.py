"""Appearance §§2.3 and 8. Eight independent observations on the unedited blank."""

from dataclasses import replace
from pathlib import Path
import tomllib
import unittest

if not __package__:
    __package__ = "lib.appearance"

from . import painted_wood as p
from .measure import Rectangle, Surface


ROWS = tomllib.loads((Path(__file__).resolve().parents[2] /
                      "spec/vectors/appearance/rail.toml").read_text(encoding="utf-8"))["vector"]
FACE = Surface(source="rail", revision="original", domain="long face", frame="blank XY")
GRID = p.Grid((0, 0), (252, 42), (1008, 168))


def tile(colour, rows=1):
    return p.Image((1, rows), bytes.fromhex(colour[1:])*rows)


def mask(grid, values):
    return p.Mask(FACE, grid, bytes(255 * v for v in values))


def finish(grid, wood, shallow, deep, top="#24615C", undercoat="#E5C996"):
    return p.PaintedWood(surface=FACE, grid=grid, wood=wood, top=top, undercoat=undercoat,
                         shallow=shallow, deep=deep)


class PaintedWood(unittest.TestCase):
    def test_recolour_undercoat_and_wood_swap(self):
        for name, key, ingredient in [("rail_recolour", "new_top", "top"),
                                      ("rail_undercoat", "new_undercoat", "undercoat"),
                                      ("rail_wood_swap", "new_face_wood", "wood")]:
            with self.subTest(name=name):
                row = ROWS[name]
                s, e = row["input"], row["expected"]
                n = len(s["shallow"])
                grid = p.Grid((0, 0), (n / 4, 0.25), (n, 1))
                original = finish(grid, tile(s["wood"]), mask(grid, s["shallow"]),
                                  mask(grid, s["deep"]), s["top"], s["undercoat"])
                end = p.RightEnd(252, (42, 18), tile("#905330"))
                value = tile(s[key]) if ingredient == "wood" else s[key]
                edited = replace(original, **{ingredient: value})
                points = [grid.centre_mm(i, 0) for i in range(n)]
                before = [original.sample(q) for q in points]
                after = [edited.sample(q) for q in points]
                self.assertEqual([c.layer for c in before], [c.layer for c in after])
                self.assertEqual([i for i in range(n) if before[i] != after[i]], e["changed_indices"])
                rgb = ["#" + c.rgb.hex().upper() for c in after]
                self.assertEqual(rgb, e["rgb"])
                self.assertEqual(edited.image().rgb, b"".join(c.rgb for c in after))
                if "visible" in e:
                    self.assertEqual([c.layer for c in after], e["visible"])
                    naive = [s["new_top"] if c.rgb == tile(s["top"]).rgb else "#" + c.rgb.hex().upper()
                             for c in before]
                    self.assertEqual(naive, row["wrong"]["rgb"])
                    self.assertNotEqual(naive, rgb)
                if "end" in e:
                    self.assertEqual(s["end"], e["end"])
                    self.assertEqual(end.image.rgb, original.wood.rgb)
                    self.assertNotEqual(end.image.rgb, edited.wood.rgb)

    def test_rail_replace_mask(self):
        row = ROWS["rail_replace_mask"]
        s, e = row["input"], row["expected"]
        self.assertEqual(s["registration"], "full_long_face_top_first")
        grid = p.Grid((0, 0), s["face_mm"], s["mask_px"])
        w, h = grid.samples
        blank = p.Mask(FACE, grid, bytes(w*h))

        def scratch(key):
            x, row = s[key]
            paint = bytearray(w*h)
            paint[row*w + x] = 255
            return replace(blank, data=bytes(paint))

        original = finish(grid, tile("#785432", h), scratch("old_scratch_column_row"), blank)
        moved = replace(original, shallow=scratch("new_scratch_column_row"))
        for state, want in [(original, e["before"]), (moved, e["after"])]:
            self.assertEqual([state.sample(q).layer for q in s["xy_mm"]], want)
        self.assertEqual(original.image().rgb.count(tile(original.undercoat).rgb), 1)
        self.assertEqual(moved.image().rgb.count(tile(moved.undercoat).rgb), 1)

    def test_rail_protected_label(self):
        row = ROWS["rail_protected_label"]
        s, e = row["input"], row["expected"]
        x, y = s["label_x_mm"], s["label_y_mm"]
        label = Rectangle((sum(x)/2, sum(y)/2), ((x[1]-x[0])/2, (y[1]-y[0])/2))
        w, h = GRID.samples
        bare = b"".join(bytes([255 if s["bare_y_mm"][0] <= (j+.5)/4 < s["bare_y_mm"][1] else 0])
                        * w for j in reversed(range(h)))
        wood = finish(GRID, tile(s["wood"], h), p.Mask(FACE, GRID, bytes(w*h)),
                      p.Mask(FACE, GRID, bare), top=s["top"])
        before = [wood.sample(q) for q in s["xy_mm"]]
        protected, after = zip(*(wood.recolour_at(q, top=s["new_top"], label=label,
                                                  margin_mm=s["exact_margin_mm"]) for q in s["xy_mm"]))
        self.assertEqual(list(protected), e["protected"])
        self.assertEqual(["#" + c.rgb.hex().upper() for c in after], e["rgb"])
        self.assertEqual([i for i, c in enumerate(after) if c != before[i]], e["changed_indices"])
        self.assertEqual([c.layer for c in before], [c.layer for c in after])
        self.assertEqual(s["exclude"], "top_recolour_rgb")
        # Only opaque colour is returned. There is no output that can mutate these channels.
        self.assertEqual(e["unchanged"], ["coverage", "gloss", "relief", "geometry"])
        self.assertTrue(wood.recolour_at((81.8, 34.4), top=s["new_top"], label=label, margin_mm=3)[0])
        self.assertFalse(wood.recolour_at((81.8, 34.400001), top=s["new_top"], label=label, margin_mm=3)[0])

    def test_rail_cut_end(self):
        row = ROWS["rail_cut_end"]
        s, e = row["input"], row["expected"]
        size = tuple(s["end_px"])
        data = b"ABC" + bytes(3*(size[0]*size[1]-2)) + b"DEF"
        end = p.RightEnd(s["cut_x_mm"], (42, 18), p.Image(size, data))
        self.assertEqual(list(end.axes), s["axes"])
        self.assertEqual(end.file_order, s["file_order"])
        self.assertEqual(list(end.origin_mm), e["origin_mm"])
        self.assertEqual([list(end.centre_mm(*q)) for q in s["file_column_row"]], e["centres_mm"])
        self.assertEqual(end.image.rgb, data)

    def test_rail_missing_end_and_unregistered_mask(self):
        for name in ("rail_missing_end", "rail_unregistered_mask"):
            s, e = ROWS[name]["input"], ROWS[name]["expected"]
            with self.subTest(name=name), self.assertRaises(p.FinishError) as error:
                if name == "rail_missing_end":
                    self.assertEqual(s["available"], ["long_face_photo"])
                    p.RightEnd(s["cut_x_mm"], (42, 18), None)
                else:
                    grid = p.Grid((0, 0), s["face_mm"], s["mask_px"])
                    known = p.Mask(FACE, grid, bytes(1008*168))
                    self.assertEqual(s["registration"], "unknown")
                    finish(grid, tile("#905330"), replace(known, surface=None), known).image()
            self.assertEqual(error.exception.reason, e["reason"])
            self.assertEqual(error.exception.outcome, e["outcome"])
            self.assertEqual(list(error.exception.held), e["held"])
            self.assertEqual(s["required"], e["held"])

    def test_distinct_face_or_grid_cannot_supply_a_mask(self):
        grid = p.Grid((0, 0), (1, 1), (2, 2))
        known = mask(grid, [0]*4)
        for other in [replace(known, surface=replace(FACE, revision="another")),
                      replace(known, grid=p.Grid((1, 0), (1, 1), (2, 2)))]:
            with self.assertRaises(p.FinishError):
                finish(grid, tile("#905330"), known, other).image()
        for data in [b"", bytes(5), bytes([0, 0, 127, 255]), bytearray(4)]:
            with self.assertRaises(ValueError):
                replace(known, data=data)
        for colour in ["xyz", "112233", "#112233FF", "#12345 ", None]:
            with self.assertRaises(ValueError):
                finish(grid, tile("#905330"), known, known, top=colour)

    def test_tile_phase_and_top_first_order(self):
        wood = p.Image((2, 2), b"ABCDEFabcdef")
        grid = p.Grid((0, 0), (1, 0.5), (4, 2))
        f = finish(grid, wood, mask(grid, [1]*8), mask(grid, [1]*8))
        self.assertEqual(f.image().rgb, b"ABCDEFABCDEFabcdefabcdef")
        self.assertEqual(f.sample((0.625, .125)).rgb, b"abc")
        self.assertEqual(f.sample((.875, .375)).rgb, b"DEF")
        for bad in [((True, 1), b"abc"), ((1, 0), b""), ((1, 1), b"abcd")]:
            with self.assertRaises(ValueError):
                p.Image(*bad)
