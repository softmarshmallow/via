"""Appearance §§2–5 and 8. Public authoring calls against the approved reference vectors."""

from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

import via

ROOT = Path(__file__).resolve().parents[3]
VECTORS = ROOT / "spec/vectors/appearance"


def vectors(filename, family):
    data = (VECTORS / filename).read_bytes()
    rows = tomllib.loads(data.decode("utf-8"))["vector"]
    return sha256(data).hexdigest(), {k: v for k, v in rows.items() if v["family"] == family}


def probes(row):
    """Expand alternative failures and ordered points without dropping observations."""
    given, want = row["input"], row["expected"]
    if isinstance(given, list):
        yield from zip(given, want, strict=True)
    elif "points_mm" in given:
        for point, *values in zip(given["points_mm"], *want.values(), strict=True):
            yield dict(given, point_mm=point), dict(zip(want, values, strict=True))
    else:
        yield given, want


def wheel_layout(case):
    """Only the editable checkout needs this. In installed runs a missing
    library or runtime marker must fail the test."""
    if Path(via.__file__).resolve().parent == ROOT / "sdk/python/via":
        package = Path(case.enterClassContext(tempfile.TemporaryDirectory())) / "via"
        runtime = package / "_runtime"
        shutil.copytree(ROOT / "lib/appearance", runtime / "lib/appearance")
        (runtime / "via-distribution.json").write_text(
            '{"format":"via-distribution-1","runtime":"wheel"}', encoding="utf-8")
        case.enterClassContext(patch.object(via, "__file__", str(package / "__init__.py")))
        case.enterClassContext(patch.object(via, "__path__", [str(package)]))
        case.enterClassContext(patch.dict(sys.modules))


class AppearanceVectors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        wheel_layout(cls)
        cls.api = via.library("appearance.measure")

    def test_recovery(self):
        api = via.library("appearance.recovery")
        data = tomllib.loads((VECTORS / "recovery.toml").read_text())
        fixture = data["fixture"]
        grant = api.Omission(**fixture["far_only"])
        row = data["vector"]["permission_scope"]
        for attempt, allowed, reason in zip(row["input"], row["expected"]["release"],
                                            row["expected"]["reason"], strict=True):
            with self.subTest(attempt=attempt):
                checked = []

                def verify(output):
                    checked.append(output)
                    return not attempt.get("image_missing", False) or output != "far"

                result = api.review(**dict(fixture["request"], relationship=attempt["relationship"]),
                                    source=attempt["source"], permission=grant, verify=verify,
                                    matches=2 if attempt["reason"] == "ambiguous" else 0,
                                    affected=("close", "far"))
                output = attempt["output"]
                self.assertEqual(output in result.current, allowed)
                self.assertEqual(result.status[output], reason)
                self.assertIn("badge", checked)
                self.assertNotIn("pair", checked)
                self.assertNotIn("scene", checked)

    def test_painted_wood(self):
        p = via.library("appearance.painted_wood")
        revision, rows = vectors("rail.toml", "rail")
        row = rows["rail_recolour"]
        s, e = row["input"], row["expected"]
        face = self.api.Surface(source="rail", revision=revision, domain="front", frame="XY")
        grid = p.Grid((0, 0), (1, .25), (4, 1))
        wood = p.Image((1, 1), bytes.fromhex(s["wood"][1:]))
        finish = p.PaintedWood(surface=face, grid=grid, wood=wood, top=s["new_top"],
                               undercoat=s["undercoat"],
                               shallow=p.Mask(face, grid, bytes(255 * x for x in s["shallow"])),
                               deep=p.Mask(face, grid, bytes(255 * x for x in s["deep"])))
        self.assertEqual(finish.image().rgb, b"".join(bytes.fromhex(c[1:]) for c in e["rgb"]))
        self.assertEqual([finish.sample(grid.centre_mm(i, 0)).layer for i in range(4)], e["visible"])

    def test_rail_undo(self):
        p = via.library("appearance.painted_wood")
        revision, rows = vectors("rail.toml", "rail")
        row = rows["rail_undo"]
        s, e = row["input"], row["expected"]
        initial = s["start"]
        grid = p.Grid((0, 0), (initial["length_mm"], 42), (1008, 168))
        face = self.api.Surface(source="rail", revision=revision, domain="front", frame="XY")
        end = p.RightEnd(initial["length_mm"], (42, 18), p.Image((1, 1), b"end"))
        wood = p.Image((1, 168), b"oak"*168)
        scratch = p.Mask(face, grid, bytes(1008*168))
        bare = p.Mask(face, grid, bytes(1008*140) + b"\xff"*(1008*28))
        finish = p.PaintedWood(surface=face, grid=grid, wood=wood, top=initial["top"],
                               undercoat="#E5C996", shallow=scratch, deep=bare)
        part = p.Piece(finish, right_strip_mm=initial["strip_mm"])
        start = part.image()
        bindings = (part.finish.shallow, part.finish.deep, part.finish.wood, end)
        history = []
        for edit in s["edits"]:
            history.append((part, end))
            if edit == "retint_red":
                part = replace(part, finish=part.finish.retint("#973F2D"))
            elif edit == "enable_right_strip_3_mm":
                part = replace(part, right_strip_mm=3)
            elif edit == "trim_to_210_mm":
                part = part.trim(210)
                end = replace(end, x_mm=part.stop_mm)
            elif edit == "swap_to_dark_wood":
                part = replace(part, finish=replace(part.finish, wood=p.Image((1, 168), b"abc"*168)))
            else:
                self.fail(edit)
            self.assertNotEqual(part.image(), history[-1][0].image())
        for _ in range(s["undo_count"]):
            part, end = history.pop()
        self.assertFalse(history)
        self.assertEqual(list(part.image().size), e["face_px"])
        self.assertEqual(part.image() == start, e["decoded_face_equals_start"])
        restored = (part.finish.shallow, part.finish.deep, part.finish.wood, end)
        self.assertEqual(restored == bindings, e["bindings_equal_start"])
        self.assertEqual(dict(initial, length_mm=part.stop_mm, top=part.finish.top,
                              strip_mm=part.right_strip_mm), e["restored"])

    def test_offline_handoff(self):
        m = self.api
        t = via.library("appearance.transfer")
        face = m.Surface(source="rail", revision=sha256(b"cut 24.5").hexdigest(),
                         domain="end", frame="cut XY")
        stock = m.RigidFrame(((0, 0, 1), (1, 0, 0), (0, 1, 0)), (24.5, 0, 0))
        section = t.Section("blank", stock, [(0, 100), (-80, 80), (-60, 60)])
        out = Path(self.enterContext(tempfile.TemporaryDirectory())) / "data"
        t.write(out, face, t.Grid((-80, -60), (160, 120), (2, 2)),
                coordinates={"end-a": section}, probes_mm=[(0, 0)])
        info = json.loads((out / "handoff.json").read_text())
        self.assertEqual(info["surface"]["revision"], face.revision)
        self.assertEqual(info["points"][0]["end-a"]["blank_mm"], [24.5, 0, 0])
        self.assertEqual(set(info["images"]), {"end-a"})
        self.assertEqual(info["images"]["end-a"]["frame"], "blank")
        self.assertTrue((out / "end-a.png").is_file())
        self.assertTrue((out / "README.txt").is_file())

    def test_results_describe_the_measurement(self):
        m = self.api
        face = m.Surface(source="panel", revision=sha256(b"panel 100x60 mm").hexdigest(),
                         domain="front", frame="panel XY")
        rect = m.Rectangle((0, 0), (50, 30))
        answers = (
            (face.original_coordinates((0, 0, 0), piece_to_blank=m.RigidFrame(), blank_frame="board"),
             "original_coordinates", "board", "mm", 0.001),
            (face.directional_visibility((0, 0), [(0, 0, 1)], [1], covers=[]),
             "open_fraction", "panel XY", "fraction", 0.000001),
            (face.boundary_distance((0, 0), rect), "boundary_distance", "panel XY", "mm", 0.001),
        )
        for answer, quantity, frame, unit, limit in answers:
            with self.subTest(quantity=quantity):
                self.assertIs(answer.surface, face)
                self.assertEqual(answer.quantity, quantity)
                self.assertEqual(answer.answer_frame, frame)
                self.assertEqual(answer.unit, unit)
                self.assertEqual(answer.max_error, limit)
                self.assertTrue(answer.assumptions)

    def test_missing_context_cannot_produce_a_measurement(self):
        fields = dict(source="panel", revision="rev1", domain="front", frame="panel XY")
        for key in fields:
            for bad in (None, " ", 42):
                with self.subTest(field=key, value=bad):
                    self.check_error({"outcome": "invalid", "reason": f"invalid_{key}"},
                                     lambda: self.api.Surface(**{**fields, key: bad}))
        face = self.api.Surface(**fields)
        self.check_error({"outcome": "invalid", "reason": "invalid_blank_frame"},
                         lambda: face.original_coordinates(
                             (0, 0, 0), piece_to_blank=self.api.RigidFrame(), blank_frame=""))

    def check_error(self, expected, query):
        with self.assertRaises(self.api.GeometryError) as error:
            query()
        self.assertEqual(error.exception.outcome, expected["outcome"])
        self.assertEqual(error.exception.reason, expected["reason"])

    def test_original_coordinates(self):
        revision, rows = vectors("rail.toml", "frame")
        self.assertEqual(set(rows), {
            "frame_piece_to_blank", "frame_inverse", "frame_world_turn",
            "frame_saw_planes", "frame_saw_centres", "frame_saw_unknown_owner",
            "frame_reflected", "frame_scaled",
        })
        frame = self.api.RigidFrame

        def surface(domain="long face", space="piece"):
            return self.api.Surface(source="rail", revision=revision, domain=domain, frame=space)

        for name, row in rows.items():
            s, e = row["input"], row["expected"]
            with self.subTest(vector=name):
                if "saw_x_mm" in s:
                    self.check_saw(surface, s, e)
                elif name == "frame_world_turn":
                    mm = self.api.metres_to_mm
                    world = frame(s["piece_to_world_r"], mm(s["piece_origin_in_world_m"]))
                    result = surface(space="world").original_coordinates(
                        mm(s["world_m"]), piece_to_blank=frame(), blank_frame="blank", piece_to_world=world)
                    self.assertEqual(list(result.blank_mm), e["blank_mm"])
                    x, y, _ = result.blank_mm
                    (x0, x1), (y0, y1) = s["scratch_xy_mm"]
                    self.assertEqual(x0 <= x < x1 and y0 <= y < y1, e["scratch"])
                    end = world.apply((s["repeat_mm"], 0, 0))
                    self.assertEqual([b - a for a, b in zip(world.origin_mm, end)], e["grain_repeat_world_mm"])
                    self.assertEqual(world.apply((s["length_mm"], 0, 0))[1], e["right_edge_world_y_mm"])
                else:
                    def query():
                        if "blank_to_piece_r" in s:
                            transform = frame(s["blank_to_piece_r"], s["blank_origin_in_piece_mm"]).inverse()
                        else:
                            transform = frame(s["piece_to_blank_r"], s["piece_origin_in_blank_mm"])
                        return surface().original_coordinates(
                            s["piece_mm"], piece_to_blank=transform, blank_frame="blank")

                    if "reason" in e:
                        self.check_error(e, query)
                        self.assertFalse(e["coordinate_returned"])
                    else:
                        self.assertEqual(list(query().blank_mm), e["blank_mm"])

    def check_saw(self, surface, s, e):
        frame = self.api.RigidFrame
        cut = s["saw_x_mm"][1]
        origins = {"left": (0, 0), "right": (cut, cut + s["right_shift_mm"])}

        def sample(owner, point):
            blank, assembly = origins.get(owner, (None, None))
            return surface(owner, "assembly").original_coordinates(
                point, blank_frame="blank",
                piece_to_blank=None if blank is None else frame(origin_mm=(blank, 0, 0)),
                piece_to_world=None if assembly is None else frame(origin_mm=(assembly, 0, 0))).blank_mm

        if "reason" in e:
            self.check_error(e, lambda: sample(s["owner"], s["assembly_mm"]))
            self.assertFalse(e["coordinate_returned"])
        elif "owners" in s:
            points = [sample(owner, s["assembly_mm"]) for owner in s["owners"]]
            self.assertEqual([list(p) for p in points], e["blank_mm"])
            self.assertEqual(points[1][0] - points[0][0], e["saw_loss_mm"])
            phases = [(p[0] + s["phase_at_left_mm"]) % s["grain_repeat_mm"] for p in points]
            self.assertEqual(phases, e["phase_mm"])
        else:
            density = s["samples_per_mm"]
            xs = [(i + 0.5) / density for i in s["joined_columns"]]
            self.assertEqual(xs, e["assembly_x_mm"])
            blank = [sample(owner, (x, 2, 0))[0] for owner, x in zip(("left", "right"), xs, strict=True)]
            self.assertEqual(blank, e["blank_x_mm"])
            self.assertEqual(blank[1] - blank[0], e["centre_separation_mm"])
            self.assertEqual([x * density - 0.5 for x in blank], e["source_columns"])

    def test_directional_visibility(self):
        revision, rows = vectors("geometry.toml", "visibility")
        self.assertEqual(len(rows), 8)
        surface = self.api.Surface(source="panel", revision=revision, domain="face", frame="receiver")

        def cover(height_mm, opening=False, **rectangle):
            return self.api.Cover(self.api.Rectangle(**rectangle), height_mm, opening)

        def query(s):
            args = (s["point_mm"], s["directions"], s["weights"])
            if "covers" not in s:
                return surface.directional_visibility(*args)
            return surface.directional_visibility(*args, covers=[cover(**item) for item in s["covers"]])

        for name, row in rows.items():
            for i, (s, e) in enumerate(probes(row)):
                with self.subTest(vector=name, probe=i):
                    if "reason" in e:
                        self.check_error(e, lambda: query(s))
                    else:
                        result = query(s)
                        self.assertEqual(list(result.blocked), e["blocked"])
                        self.assertAlmostEqual(result.open_fraction, e["open_fraction"], delta=0.000001)

    def test_boundary_distance(self):
        revision, rows = vectors("geometry.toml", "distance")
        self.assertEqual(len(rows), 4)
        surface = self.api.Surface(source="panel", revision=revision, domain="face", frame="receiver")

        def query(s):
            boundary = self.api.Rectangle(**s["rectangle"]) if "rectangle" in s else s["segment_mm"]
            return surface.boundary_distance(s["point_mm"], boundary)

        for name, row in rows.items():
            for i, (s, e) in enumerate(probes(row)):
                with self.subTest(vector=name, probe=i):
                    if "reason" in e:
                        self.check_error(e, lambda: query(s))
                    else:
                        result = query(s)
                        self.assertEqual(result.side, e["side"])
                        self.assertAlmostEqual(result.distance_mm, e["distance_mm"], delta=0.001)
