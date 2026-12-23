"""Appearance §§1–3 and 8.3. Exercise edits on the actual registered recipe."""

from dataclasses import replace
from math import cos, radians, sin
from pathlib import Path
import tomllib
import unittest

if not __package__:
    __package__ = "lib.appearance"

from . import measure as m, painted_wood as p


ROWS = tomllib.loads((Path(__file__).resolve().parents[2] /
                      "spec/vectors/appearance/rail.toml").read_text(encoding="utf-8"))["vector"]
FACE = m.Surface(source="door rail", revision="original", domain="front", frame="blank XY")
GRID = p.Grid((0, 0), (252, 42), (1008, 168))
CREAM = bytes.fromhex("E5C996")
TEAL = bytes.fromhex("24615C")
RED = "#973F2D"


def selection(bands, y):
    data = bytearray(1008 * 168)
    for lo, hi in bands:
        for row in range(168 - 4*y[1], 168 - 4*y[0]):
            start = row * 1008 + 4*lo
            data[start:start + 4*(hi-lo)] = bytes([255]) * (4*(hi-lo))
    return p.Mask(FACE, GRID, bytes(data))


def rail(bands=(), y=(20, 21), bare=(0, 7), top="#24615C"):
    # Each column in a repeat has its own colour so a restarted grain fails.
    tile = b"".join(bytes((i, 51, 9)) for i in range(168))
    finish = p.PaintedWood(surface=FACE, grid=GRID, top=top, undercoat="#E5C996",
                           wood=p.Image((168, 168), tile*168), shallow=selection(bands, y),
                           deep=selection([(0, 252)], bare))
    return p.Piece(finish)


def row_bytes(image, row):
    stride = 3 * image.size[0]
    return image.rgb[row*stride:(row+1)*stride]


def marks(piece, bands, y):
    """Count delivered cream cells, grouped by the original mark that supplied them."""
    image = piece.image()
    width = image.size[0]
    origin = piece.columns[0]
    intervals, counts = [], []
    for lo, hi in bands:
        cells = [i for i in range(width) if lo*4 <= origin+i < hi*4
                 for j in range(y[0]*4, y[1]*4)
                 if row_bytes(image, 167-j)[3*i:3*i+3] == CREAM]
        intervals.append([(min(cells)+origin)/4, (max(cells)+origin+1)/4] if cells else [])
        counts.append(len(cells))
    return intervals, counts


class RailEdits(unittest.TestCase):
    def setUp(self):
        row = ROWS.get(self._testMethodName.removeprefix("test_"))
        if row:
            self.s, self.e = row["input"], row["expected"]

    def test_rotated_layer_boundaries(self):
        original = replace(rail(), right_strip_mm=3)
        for angle in (30, 120):
            c, s = cos(radians(angle)), sin(radians(angle))
            pose = m.RigidFrame(((c, -s, 0), (s, c, 0), (0, 0, 1)), (51, -2, 6))
            placed = replace(original, placement=pose)
            for local in ((249, 20, 0), (10, 7, 0), (252, 42, 0)):
                with self.subTest(angle=angle, local=local):
                    world = pose.apply(local)
                    self.assertEqual(placed.sample(world), original.sample(local))
                    self.assertEqual(placed.blank_mm(world), local)

    def test_rail_trim(self):
        s, e = self.s, self.e
        bands, y = s["scratch_x_mm"], s["scratch_y_mm"]
        original = rail(bands, y, top=s["top"])
        part = original.trim(s["keep_x_mm"][1])
        full, crop = original.image(), part.image()
        self.assertEqual(list(crop.size), e["face_px"])
        self.assertEqual(list(part.columns), e["source_columns"])
        self.assertEqual(part.finish.wood.size[0], e["repeat_px"])
        self.assertEqual(crop.size[0] / e["repeat_px"], e["repeats"])
        self.assertEqual([GRID.centre_mm(i, 0)[0] for i in (839, 840)], e["last_kept_first_lost_x_mm"])
        self.assertEqual(marks(part, bands, y), (e["scratch_x_mm"], e["scratch_texels"]))
        plain = b"".join(row_bytes(full, row)[:3*crop.size[0]] for row in range(168))
        self.assertEqual(crop.rgb, plain)
        self.assertEqual(crop.rgb.count(CREAM) - sum(e["scratch_texels"]), e["new_wear_texels"])
        self.assertEqual(p.RightEnd(part.stop_mm, (42, 18), original.finish.wood).x_mm, 210)
        self.assertEqual(s["end"], e["end"])

    def test_rail_fitting(self):
        s, e = self.s, self.e
        for seat, expected, inferred in zip(s["saved_seat_x_mm"], e["former_seat_x_mm"],
                                            e["inferred_wear"], strict=True):
            original = rail()
            keep = selection([seat], (12, 32)) if seat else None
            red = replace(original, finish=original.finish.retint(RED, protect=keep))
            part = red.trim(s["keep_x_mm"][1])
            pixels = row_bytes(part.image(), 80)
            patch = [i for i in range(len(pixels)//3) if pixels[3*i:3*i+3] == TEAL]
            self.assertEqual([min(patch)/4, (max(patch)+1)/4] if patch else [], expected)
            self.assertEqual(pixels.count(CREAM) > 0, inferred)
            self.assertEqual(part.sample((s["fitting_x_mm"], 22, 0)).rgb, bytes.fromhex(RED[1:]))
            self.assertEqual(part.sample((209, 4, 0)).layer, "wood")

    def test_rail_edge(self):
        s, e = self.s, self.e
        bands, y = [s["scratch_x_mm"]], s["scratch_y_mm"]
        initial = rail(bands, y, s["bare_y_mm"])
        before = replace(initial, right_strip_mm=s["strip_mm"])
        after = before.trim(*s["successors_x_mm"])
        for key, part in [("before", before), ("after", after), ("undo", before)]:
            pixels = row_bytes(part.image(), 0)
            self.assertEqual([pixels.index(CREAM)//3, len(pixels)//3], e[key+"_columns"])
        self.assertEqual([after.sample((*xy, 0)).layer for xy in s["after_xy_mm"]], e["after_visible"])
        self.assertEqual(marks(after, bands, y)[1], [e["after_scratch_texels"]])
        self.assertEqual(marks(before, bands, y)[1], [e["undo_scratch_texels"]])
        self.assertEqual(replace(after, right_strip_mm=0).image(), initial.trim(210).image())

    def test_rail_edge_ambiguous(self):
        s, e = self.s, self.e
        original = replace(rail(), right_strip_mm=s["strip_mm"])
        with self.assertRaises(p.FinishError) as ctx:
            original.trim(210, successors=s["successors"])
        self.assertEqual(ctx.exception.outcome, e["outcome"])
        self.assertEqual(ctx.exception.reason, e["reason"])
        self.assertEqual(list(ctx.exception.held), e["held"])
        self.assertEqual(original.trim(210, successors=["upper_right"]).right_strip_mm, 3)
        for unknown in (None, [], [None], [""]):
            with self.assertRaisesRegex(p.FinishError, "missing_successor"):
                original.trim(210, successors=unknown)
        self.assertEqual(rail().trim(210, successors=None).right_strip_mm, 0)

    def test_second_drawing_two_labels_on_a_turned_board(self):
        # A small sign uses 2 samples/mm, a different tile period and a
        # 180 degree placement. A crop alone keeps the marks but loses the rule.
        face = m.Surface(source="sign", revision="sign-A", domain="front", frame="sign XY")
        grid = p.Grid((0, 0), (8, 1), (16, 2))
        wood = p.Image((3, 2), b"aaabbbccc"*2)
        damage = p.Mask(face, grid, bytes(16)+b"\xff"*16)
        saved = p.Mask(face, grid, bytes([0, 255]*16))
        old = p.PaintedWood(surface=face, grid=grid, wood=wood, top="#24615C", undercoat="#E5C996",
                            deep=damage, shallow=p.Mask(face, grid, bytes(32)))
        sign = p.Piece(old.retint(RED, protect=saved), right_strip_mm=1,
                       placement=m.RigidFrame(((-1,0,0),(0,-1,0),(0,0,1)), (8,1,0)))
        resized = sign.trim(6)
        self.assertEqual(resized.sample((2.25,.25,0)).rgb, CREAM)
        self.assertEqual(resized.sample((2.25,.75,0)).rgb, b"ccc")
        self.assertEqual(resized.sample((4.25,.25,0)).rgb, TEAL)
        self.assertEqual(resized.image().rgb[30:36], CREAM*2)
        self.assertNotEqual(row_bytes(sign.image(), 0)[:36], row_bytes(resized.image(), 0))
        left, right = sign.saw(2, 4)
        self.assertEqual(right.blank_mm((3, .25, 0)), (5,.75,0))
        self.assertEqual(left.right_strip_mm, 0)
        self.assertEqual(right.right_strip_mm, 1)

    def test_frame_world_turn(self):
        s, e = self.s, self.e
        band, y = s["scratch_xy_mm"]
        before = rail([band], y).trim(s["length_mm"])
        pose = m.RigidFrame(s["piece_to_world_r"], m.metres_to_mm(s["piece_origin_in_world_m"]))
        part = replace(before, placement=pose)
        world = m.metres_to_mm(s["world_m"])
        self.assertEqual(list(part.blank_mm(world)), e["blank_mm"])
        self.assertEqual(part.sample(world).layer == "undercoat", e["scratch"])
        self.assertEqual(part.image(), before.image())
        self.assertEqual(part.placement.apply((part.stop_mm, 0, 0))[1], e["right_edge_world_y_mm"])

    def test_rail_saw_marks(self):
        s, e = self.s, self.e
        bands, y = s["cream_x_mm"], s["cream_y_mm"]
        original = rail(bands, y)
        left, right = original.saw(*s["saw_x_mm"])
        self.assertEqual([list(piece.columns) for piece in (left, right)], e["retained_source_columns"])
        self.assertEqual([left.columns[1], right.columns[0]], e["removed_columns"])
        turned = replace(right, placement=m.RigidFrame(((0,-1,0),(1,0,0),(0,0,1)), (152,0,0)))
        self.assertEqual(turned.image(), right.image())
        joined = replace(turned, placement=m.RigidFrame(origin_mm=(right.start_mm+s["right_shift_mm"],0,0)))
        self.assertEqual(joined.placement.apply((joined.stop_mm-joined.start_mm,0,0))[0], e["joined_length_mm"])
        planes = ROWS["frame_saw_planes"]
        self.assertEqual([list(piece.blank_mm(planes["input"]["assembly_mm"])) for piece in (left, joined)],
                         planes["expected"]["blank_mm"])
        centres = ROWS["frame_saw_centres"]["expected"]
        self.assertEqual([piece.blank_mm((x, 2, 0))[0] for piece, x in zip(
            (left, joined), centres["assembly_x_mm"])], centres["blank_x_mm"])
        full, a, b = original.image(), left.image(), joined.image()
        self.assertEqual(a.size[0] + b.size[0], e["joined_columns"])
        for row in range(168):
            line = row_bytes(full, row)
            self.assertEqual(row_bytes(a, row) + row_bytes(b, row), line[:3*400] + line[3*412:])
        counts, ranges = [0]*3, [[], [], []]
        for part in (left, joined):
            positions, n = marks(part, bands, y)
            for i, xs in enumerate(positions):
                counts[i] += n[i]
                if xs:
                    ranges[i] = [x-part.start_mm+part.placement.origin_mm[0] for x in xs]
        self.assertEqual(counts, e["joined_cream_texels"])
        self.assertEqual(ranges, e["joined_cream_x_mm"])
        self.assertEqual([[x*4 for x in xs] for xs in ranges], e["joined_cream_columns"])
        self.assertEqual(marks(original, bands, y)[1], e["undo_cream_texels"])
        self.assertEqual(original.image().size[0], e["undo_columns"])

    def test_crop_limits_and_edge_on_only_one_piece(self):
        start = rail()
        for bad in (0, -1, 260, 9.01):
            with self.assertRaises(ValueError):
                start.trim(bad)
        for cuts in ((10,10), (0,10), (10,9), (4,252), (3.1,5)):
            with self.assertRaises(ValueError):
                start.saw(*cuts)
        left, right = replace(start, right_strip_mm=3).saw(100,103)
        self.assertEqual(left.sample((100, 20, 0)).layer, "top")
        self.assertEqual(right.sample((249, 20, 0)).layer, "undercoat")
        self.assertEqual(left.sample((100, 2, 0)).rgb, left.image().rgb[-3:])
        for point in [(100.01,2,0), (100,42.1,0), (30,2,1)]:
            with self.assertRaises(ValueError):
                left.sample(point)
        self.assertEqual(replace(start, right_strip_mm=.125).image().rgb.count(CREAM), 140)
        self.assertEqual(replace(start, right_strip_mm=.1249).image().rgb.count(CREAM), 0)
