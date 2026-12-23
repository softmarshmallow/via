"""Appearance §4. Read the studio's PNGs and tables independently of the writer."""

import csv
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import struct
import tempfile
import tomllib
import unittest
import zlib

if not __package__:
    __package__ = "lib.appearance"

from . import measure as m, transfer as t


SOURCE = (Path(__file__).resolve().parents[2] / "spec/vectors/appearance/geometry.toml").read_bytes()
ROWS = tomllib.loads(SOURCE.decode())["vector"]


def read_png(path, width, height):
    """Read the test profile's unfiltered RGB16 scalar images in file order."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise AssertionError("Expected PNG")
    offset = 8
    chunks = {}
    while offset < len(data):
        size, tag = struct.unpack_from(">I4s", data, offset)
        end = offset + 8 + size
        if zlib.crc32(data[offset + 4:end]) != struct.unpack_from(">I", data, end)[0]:
            raise AssertionError("PNG checksum mismatch")
        chunks[tag] = data[offset + 8:end]
        offset = end + 4
    if struct.unpack(">2I5B", chunks[b"IHDR"]) != (width, height, 16, 2, 0, 0, 0):
        raise AssertionError("Expected a registered RGB16 image")
    raw = zlib.decompress(chunks[b"IDAT"])
    stride = width * 6 + 1
    if len(raw) != stride * height or any(raw[::stride]):
        raise AssertionError("Expected unfiltered rows")
    for start in range(0, len(raw), stride):
        for r, g, b in struct.iter_unpack(">3H", raw[start + 1:start + stride]):
            if not r == g == b:
                raise AssertionError("Scalar must repeat on all channels")
            yield r


class Handoff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        cls.surface = m.Surface(source="panel", revision=sha256(SOURCE).hexdigest(),
                                domain="front", frame="panel XY")
        corner = ROWS["margin_corner"]["input"]
        edge = ROWS["visibility_edge"]["input"]
        cls.boundary = m.Rectangle(**corner["rectangle"])
        cls.covers = [m.Cover(m.Rectangle(c["centre_mm"], c["half_mm"]), c["height_mm"])
                      for c in edge["covers"]]
        cls.options = dict(boundary=cls.boundary, distance_range_mm=corner["channel"]["range_mm"],
                           visibility=t.Paths(edge["directions"], edge["weights"], cls.covers),
                           margin_mm=corner["margin_mm"], probes_mm=[
                               corner["point_mm"], edge["point_mm"], *ROWS["exact_margin"]["input"]["points_mm"]])
        cls.feeds = []
        for n, size in enumerate(corner["samples"]):
            folder = cls.root / str(n)
            grid = t.Grid(corner["lower_left_mm"], corner["extent_mm"], size)
            t.write(folder, cls.surface, grid, **cls.options)
            info = json.loads((folder / "handoff.json").read_text(encoding="utf-8"))
            images = {name: list(read_png(folder / f"{name}.png", *size))
                      for name in ("distance", "visibility")}
            cls.feeds.append((folder, grid, info, images))

    def test_table_matches_images(self):
        for folder, grid, _, images in self.feeds:
            width, height = grid.samples
            with (folder / "samples.csv").open(encoding="utf-8", newline="") as stream:
                for index, (row, d, v) in enumerate(zip(csv.DictReader(stream), images["distance"],
                                                        images["visibility"], strict=True)):
                    r, i = divmod(index, width)
                    self.assertEqual(tuple(int(row[k]) for k in ("i", "j", "distance", "visibility")),
                                     (i, height - 1 - r, d, v))

    def decode(self, feed, name, point, code):
        _, grid, info, images = feed
        i, j = grid.ij(point)
        width, height = grid.samples
        raw = images[name][(height - 1 - j) * width + i]
        self.assertEqual(raw, code)
        (lo, hi), = info["images"][name]["ranges"]
        return lo + raw * (hi - lo) / 65535

    def check_cell(self, grid, point, expected, index):
        i, j = grid.ij(point)
        self.assertEqual([i, j], expected["ij"][index])
        self.assertEqual(grid.file_row(j), expected["file_row"][index])
        centre = grid.centre_mm(i, j)
        self.assertEqual(list(centre), expected["centre_mm"][index])
        return centre

    def test_margin_corner(self):
        row = ROWS["margin_corner"]
        s, e = row["input"], row["expected"]
        for k, feed in enumerate(self.feeds):
            folder, grid, info, _ = feed
            p = s["point_mm"]
            answer = self.surface.boundary_distance(p, self.boundary)
            saved = next(q["distance"] for q in info["points"] if q["xy_mm"] == p)
            self.assertEqual(answer.side, e["point_side"])
            self.assertEqual(saved["side"], answer.side)
            self.assertAlmostEqual(answer.distance_mm, e["point_distance_mm"], places=12)
            self.assertAlmostEqual(saved["distance_mm"], answer.distance_mm, delta=0.001)
            centre = self.check_cell(grid, p, e, k)
            d = self.surface.boundary_distance(centre, self.boundary)
            self.assertEqual(d.side, "outside")
            self.assertAlmostEqual(d.distance_mm, e["signed_distance_mm"][k], places=12)
            value = self.decode(feed, "distance", p, e["codes"][k])
            self.assertAlmostEqual(value, e["decoded_mm"][k], places=12)
            bound = info["images"]["distance"]["centre_error"]
            self.assertEqual(bound, s["centre_error_mm"])
            self.assertLessEqual(abs(value - d.distance_mm), bound)
            threshold = t.margin_threshold(folder, s["margin_mm"])
            self.assertAlmostEqual(threshold, e["threshold_mm"][k], places=12)
            self.assertAlmostEqual(info["minimum_margin"]["threshold_mm"], threshold, places=12)
            self.assertEqual(value <= threshold, e["minimum_protect"][k])
            self.assertEqual(value <= s["margin_mm"], row["wrong"]["minimum_protect"][k])

    def test_visibility_edge(self):
        row = ROWS["visibility_edge"]
        s, e = row["input"], row["expected"]

        def query(p):
            return self.surface.directional_visibility(p, s["directions"], s["weights"], self.covers)

        for k, feed in enumerate(self.feeds):
            _, grid, info, _ = feed
            p = s["point_mm"]
            answer = query(p)
            saved = next(q["visibility"] for q in info["points"] if q["xy_mm"] == p)
            self.assertEqual(answer.open_fraction, e["point_open"])
            self.assertEqual(saved["blocked"], list(answer.blocked))
            self.assertEqual(saved["open_fraction"], answer.open_fraction)
            centre = self.check_cell(grid, p, e, k)
            self.assertEqual(query(centre).open_fraction, e["centre_open"][k])
            value = self.decode(feed, "visibility", p, e["codes"][k])
            self.assertAlmostEqual(value, e["decoded_open"][k], places=12)
            bound = info["images"]["visibility"]["centre_error"]
            self.assertEqual(bound, s["centre_error"])
            self.assertLessEqual(abs(value - e["centre_open"][k]), bound)
            self.assertEqual(t.direct_matches(answer, value), e["exact_boundary_accept"][k])

    def test_exact_margin(self):
        row = ROWS["exact_margin"]
        s, e = row["input"], row["expected"]
        feed = self.feeds[0]
        folder, grid, info, _ = feed
        threshold = t.margin_threshold(folder, s["margin_mm"])
        for k, p in enumerate(s["points_mm"]):
            cell = grid.ij(p)
            self.assertEqual(list(cell), e["ij"][k])
            centre = self.surface.boundary_distance(grid.centre_mm(*cell), self.boundary)
            self.assertEqual(centre.distance_mm, e["centre_signed_mm"][k])
            (lo, hi), = info["images"]["distance"]["ranges"]
            code = round((centre.distance_mm - lo) * 65535 / (hi - lo))
            self.assertEqual(self.decode(feed, "distance", p, code) <= threshold, e["minimum_protect"][k])
            direct = self.surface.boundary_distance(p, self.boundary)
            saved = next(q["distance"] for q in info["points"] if q["xy_mm"] == p)
            self.assertEqual(direct.distance_mm <= s["margin_mm"], e["direct_protect"][k])
            self.assertEqual(saved["distance_mm"] <= s["margin_mm"], e["direct_protect"][k])
        dest = self.root / "exact"
        for action in (lambda: t.margin_threshold(folder, s["margin_mm"], exact=True),
                       lambda: t.write(dest, self.surface, grid, exact=True, **self.options)):
            with self.assertRaises(m.GeometryError) as caught:
                action()
            self.assertEqual(caught.exception.outcome, e["exact_from_grid"])
            self.assertEqual(caught.exception.reason, "exact_boundary_requires_geometry")
        self.assertFalse(dest.exists())

    def test_studio_consumer(self):
        row = ROWS["studio_consumer"]
        s, e = row["input"], row["expected"]
        feed = self.feeds[0]
        _, grid, info, _ = feed
        self.assertEqual(list(grid.cell_mm), s["cell_mm"])
        error = info["images"]["distance"]["centre_error"]
        threshold = s["margin_mm"] + error + hypot(*s["cell_mm"]) / 2
        for k, p in enumerate(((24.5, 42.5), (24.5, 24.5))):
            d = self.decode(feed, "distance", p, s["distance"]["codes"][k])
            v = self.decode(feed, "visibility", p, s["open"]["codes"][k])
            self.assertAlmostEqual(d, e["decoded_mm"][k], places=12)
            self.assertAlmostEqual(v, e["decoded_open"][k], places=12)
            self.assertEqual(d <= threshold, e["protect"][k])
            gloss = v if d > threshold else 0
            r = s["roughness"]
            self.assertAlmostEqual((1 - gloss) * r["protected"] + gloss * r["exposed"],
                                   e["roughness"][k], places=12)
