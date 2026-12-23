"""Direct precision, sampled precision and a recipient's actual registration."""

import csv
from fractions import Fraction
import json
from math import cos, radians, sin
from pathlib import Path
import struct
import tempfile
import tomllib
import unittest
from unittest.mock import patch
import zlib

if not __package__:
    __package__ = "lib.appearance"

from . import measure as m, transfer as t


VECTORS = tomllib.loads((Path(__file__).resolve().parents[2] /
                        "spec/vectors/appearance/geometry.toml").read_text(encoding="utf-8"))["vector"]


class Transfer(unittest.TestCase):
    def setUp(self):
        self.out = Path(self.enterContext(tempfile.TemporaryDirectory())) / "studio"
        self.face = m.Surface(source="panel", revision="panel-v1", domain="front", frame="XY")
        self.rect = m.Rectangle((0, 0), (50, 30))
        roof = m.Cover(m.Rectangle((0, 0), (1, 1)), 1)
        self.paths = t.Paths([(0, 0, 1), (2, 0, 1)], [1, 1], [roof])

    def test_direct_limits(self):
        row = VECTORS["direct_limits"]
        for s, want in zip(row["input"], row["expected"]["accept"], strict=True):
            with self.subTest(route=s["route"], probe=s):
                if "reference_mm" in s:
                    direct = self.face.boundary_distance((50 + s["reference_mm"], 0), self.rect)
                    self.assertEqual(direct.side, s["reference_side"])
                    accepted = t.direct_matches(direct, s["reported_mm"], side=s["reported_side"])
                else:
                    v = s["reference_open"]
                    direct = self.face.directional_visibility((0, 0), self.paths.directions,
                                                               [1-v, v], self.paths.covers)
                    accepted = t.direct_matches(direct, s["reported_open"])
                self.assertEqual(accepted, want)

    def test_sampled_limits(self):
        row = VECTORS["sampled_limits"]
        s, e = row["input"], row["expected"]
        info = t.write(self.out, self.face, t.Grid((-1, -1), (2, 2), (1, 1)), visibility=self.paths)
        self.assertEqual(set(info["images"]), {"visibility"})
        with (self.out / "samples.csv").open(newline="") as stream:
            table = int(next(csv.DictReader(stream))["visibility"])
        png = (self.out / "visibility.png").read_bytes()
        code = struct.unpack_from(">H", zlib.decompress(png[41:]), 1)[0]
        encoding = t.Encoding(*s["range"], s["bits"])
        for key, value in [("table_accept", table), ("image_accept", code)]:
            self.assertEqual(value, e["code"])
            decoded = encoding.decode(value)
            self.assertAlmostEqual(decoded, e["decoded_open"], places=14)
            self.assertEqual(t.sampled_matches(s["reference_open"], decoded, s["declared_error"]), e[key])
        direct = self.face.directional_visibility((0, 0), self.paths.directions,
                                                  self.paths.weights, self.paths.covers)
        self.assertEqual(t.direct_matches(direct, decoded), e["direct_accept"])

    def test_handoff_assumptions(self):
        row = VECTORS["handoff_assumptions"]
        s, e = row["input"], row["expected"]
        g = s["grid"]
        grid = t.Grid(g["origin_mm"], g["extent_mm"], g["samples"])
        # This fixture's lower left is (0, 0), so locate the plate at (80, 60).
        panel = m.Rectangle((80, 60), (50, 30))
        info = t.write(self.out, self.face, grid, boundary=panel,
                       distance_range_mm=s["channel"]["range_mm"], margin_mm=3)
        path = self.out / "handoff.json"
        before = self.face.boundary_distance((80, 60), panel)
        for variant, accepted in zip(s["variants"], e["usable_for_margin"], strict=True):
            data = json.loads(json.dumps(info))
            if variant == "unknown_units":
                del data["grid"]["unit"]
            elif variant == "missing_error":
                del data["images"]["distance"]["centre_error"]
            elif variant == "colour_converted":
                data["images"]["distance"]["colour_space"] = "sRGB"
            elif variant == "filtered_without_bound":
                data["grid"]["filter"] = "linear"
            elif variant == "unknown_registration":
                del data["grid"]["lower_left_mm"]
            else:
                self.assertEqual(variant, "as_declared")
            path.write_text(json.dumps(data))
            with self.subTest(variant=variant):
                if accepted:
                    self.assertEqual(t.margin_threshold(self.out, 3), info["minimum_margin"]["threshold_mm"])
                else:
                    with self.assertRaises(m.GeometryError):
                        t.margin_threshold(self.out, 3)
        self.assertEqual(self.face.boundary_distance((80, 60), panel) == before, e["direct_query_unaffected"])

    def test_replaced_image_and_changed_origin(self):
        info = t.write(self.out, self.face, t.Grid((0, 0), (2, 2), (2, 2)),
                       boundary=self.rect, distance_range_mm=(-40, 60))
        path = self.out / "handoff.json"
        original = path.read_bytes()
        info["grid"]["lower_left_mm"] = [1, 0]
        path.write_text(json.dumps(info))
        with self.assertRaises(m.GeometryError):
            t.margin_threshold(self.out, 3)
        path.write_bytes(original)
        for change in (dict(filtering="linear"), dict(colour_space="sRGB")):
            with self.assertRaises(m.GeometryError):
                t.margin_threshold(self.out, 3, **change)
        bad = json.loads(original)
        bad["decode"] = "code / 65535"
        path.write_text(json.dumps(bad))
        with self.assertRaises(m.GeometryError):
            t.margin_threshold(self.out, 3)
        path.write_bytes(original)
        (self.out / "distance.png").write_bytes(b"other panel")
        with self.assertRaises(m.GeometryError):
            t.margin_threshold(self.out, 3)

    def test_quantities_in_their_own_domains(self):
        edge = self.face.boundary_distance((50, 0), self.rect)
        opened = self.face.directional_visibility((0, 0), [(0, 0, 1)], [1], [])
        self.assertFalse(t.direct_matches(edge, -0.0001, side="on"))
        self.assertFalse(t.direct_matches(opened, 1.0000001))

    def test_unrepresentable_registration_or_centre_error(self):
        grid = t.Grid((-1, -1), (2, 2), (2, 2))
        for error in (None, 0, 0.0005):
            with self.subTest(error=error), self.assertRaises(m.GeometryError):
                t.write(self.out, self.face, grid, boundary=self.rect, distance_range_mm=(-40, 60),
                        distance_error_mm=error)
        self.assertFalse(self.out.exists())

    def test_hold_leaves_no_partial_delivery(self):
        grid = t.Grid((-80, -60), (160, 120), (4, 4))
        section = t.Section("blank", m.RigidFrame(), [(-80, 80), (-60, 60), (-1, 1)])
        for kwargs in (dict(visibility=t.Paths([(0, 0, 1)], [1], None)),
                       dict(coordinates={"xy_mm": section}, probes_mm=[(0, 0)]),
                       dict(boundary=self.rect, distance_range_mm=(0, 1)),
                       dict(boundary=self.rect, distance_range_mm=(-40, 60), margin_mm=3, exact=True)):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(m.GeometryError):
                    t.write(self.out, self.face, grid, **kwargs)
                self.assertFalse(self.out.exists())

    def test_batch_keeps_probes_separate(self):
        # A deterministic work check. A larger map must not dispatch the full
        # direct-query interface for every cell. Absolute timings vary by host.
        grid = t.Grid((-80, -60), (160, 120), (32, 24))
        section = t.Section("blank", m.RigidFrame(), [(-80, 80), (-60, 60), (-1, 1)])
        calls = {}
        for key in ("original_coordinates", "boundary_distance", "directional_visibility"):
            original = getattr(m.Surface, key)
            calls[key] = self.enterContext(patch.object(m.Surface, key, autospec=True, side_effect=original))
        info = t.write(self.out, self.face, grid, coordinates={"panel": section},
                       boundary=self.rect, distance_range_mm=(-40, 60),
                       visibility=self.paths, probes_mm=[(50, 0)])
        self.assertEqual(info["points"][0]["distance"]["side"], "on")
        for key, method in calls.items():
            with self.subTest(query=key):
                self.assertLessEqual(method.call_count, 2)

    def test_all_channels_match_direct_centres(self):
        # Sub-millimetre grid, non-integral steps, a rotated frame, a swapped
        # axis and an exactly constant channel on a half-code tie.
        axes = ((0.6, 0.8), (-0.8, 0.6))
        tilted = m.RigidFrame(((0.6, 0.8, 0), (0, 0, 1), (0.8, -0.6, 0)), (1, 0, -2))
        grid = t.Grid((-2.4, -1.8), (4.8, 3.6), (17, 13))
        bounds = [(-6, 6)] * 3
        sections = {"tilted": t.Section("oblique", tilted, bounds),
                    "fixed": t.Section("plain", m.RigidFrame(), bounds)}
        plate = m.Rectangle((0.1, -0.2), (1, 0.6), axes)
        roof = m.Cover(plate, 0.5)
        second = m.Cover(m.Rectangle((0.3, 0), (1.4, 0.4), ((0, -1), (1, 0))), 2)
        paths = t.Paths([(0, 0, 1), (1, -2, 3), (-2, 0, 1), (0, 1, 2)],
                        [Fraction(1, 3), 0.4, 0, 2], [roof, second, roof])
        info = t.write(self.out, self.face, grid, coordinates=sections, visibility=paths,
                       boundary=plate, distance_range_mm=(-4, 4))
        codecs = {name: [t.Encoding(*bounds) for bounds in image["ranges"]]
                  for name, image in info["images"].items()}
        width, height = grid.samples
        # Read RGB16 independently, including the top-first file order.
        raw = {name: zlib.decompress((self.out / f"{name}.png").read_bytes()[41:])
               for name in info["images"]}
        with (self.out / "samples.csv").open(newline="") as stream:
            table = list(csv.reader(stream))[1:]
        self.assertEqual(len(table), width * height)
        for k, row in enumerate(table):
            line, i = divmod(k, width)
            j = height - 1 - line
            xy = grid.centre_mm(i, j)
            expected = [i, j]
            values = {name: section.piece_to_blank.apply((*xy, 0)) for name, section in sections.items()}
            d = self.face.boundary_distance(xy, plate)
            values["distance"] = (-d.distance_mm if d.side == "inside" else d.distance_mm,)
            values["visibility"] = (self.face.directional_visibility(
                xy, paths.directions, paths.weights, paths.covers).open_fraction,)
            for name in ("fixed", "tilted", "distance", "visibility"):
                codes = [c.encode(v) for c, v in zip(codecs[name], values[name], strict=True)]
                expected.extend(codes)
                rgb = struct.unpack_from(">3H", raw[name], 6*k + line + 1)
                self.assertEqual(list(rgb), codes if len(codes) == 3 else codes*3)
            self.assertEqual(list(map(int, row)), expected)

    def test_rotated_closed_edge(self):
        c, s = cos(radians(30)), sin(radians(30))
        pose = m.RigidFrame(((c, -s, 0), (s, c, 0), (0, 0, 1)))
        # Put the mid-point of the right edge at the sole sample centre.
        rect = m.Rectangle(pose.apply((-50, 0, 0))[:2], (50, 30), ((c, s), (-s, c)))
        ray, covers = [(0, 0, 1)], [m.Cover(rect, 100)]
        self.assertEqual(self.face.boundary_distance((0, 0), rect).side, "on")
        self.assertEqual(self.face.directional_visibility((0, 0), ray, [1], covers).open_fraction, 0)
        self.assertEqual(self.face.boundary_distance((1e-18, 0), rect).side, "outside")
        grid = t.Grid((-1, -1), (2, 2), (1, 1))
        t.write(self.out, self.face, grid, visibility=t.Paths(ray, [1], covers))
        with (self.out / "samples.csv").open(newline="") as stream:
            self.assertEqual(next(csv.DictReader(stream))["visibility"], "0")

    def test_closed_spans_and_ties(self):
        # Centres -0.1, 0, 0.1 include both ends of the projected cover.
        grid = t.Grid((-0.25, -0.05), (0.5, 0.1), (5, 1))
        roof = m.Cover(m.Rectangle((0.2, 0), (0.1, 0.5)), 0.2)
        paths = t.Paths([(1, 0, 1), (4, 0, 1)], [1, 1], [roof, roof])
        t.write(self.out, self.face, grid, visibility=paths)
        with (self.out / "samples.csv").open(newline="") as stream:
            self.assertEqual([int(row["visibility"]) for row in csv.DictReader(stream)],
                             [65535, 32768, 32768, 32768, 65535])

    def test_rotated_or_late_out_of_range_still_holds(self):
        # In common units of 0.5 mm the first centre is representable, the
        # next clearance is 10**16 + 1 mm and exceeds the reporting tolerance.
        huge = t.Grid((10**16, -0.5), (3, 1), (3, 1))
        with self.assertRaisesRegex(m.GeometryError, "distance_out_of_range"):
            t.write(self.out, self.face, huge, boundary=m.Rectangle((0, 0), (0.5, 1)),
                    distance_range_mm=(0, 2*10**16), distance_error_mm=10**12)
        self.assertFalse(self.out.exists())
        grid = t.Grid((-1, -1), (2, 2), (9, 7))
        rotated = m.RigidFrame(((0.6, 0.8, 0), (-0.8, 0.6, 0), (0, 0, 1)))
        section = t.Section("blank", rotated, [(-1, 2), (-2, 2), (-1, 1)])
        with self.assertRaisesRegex(m.GeometryError, "outside_encoding_range"):
            t.write(self.out, self.face, grid, coordinates={"section": section})
        self.assertFalse(self.out.exists())
        with self.assertRaisesRegex(m.GeometryError, "outside_encoding_range"):
            t.write(self.out, self.face, grid, boundary=m.Rectangle((0, 1), (1, 1)),
                    distance_range_mm=(-1, 0.75))
        self.assertFalse(self.out.exists())
