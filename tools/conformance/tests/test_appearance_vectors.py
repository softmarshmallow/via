"""Independent checks of the Appearance fixtures. No SDK or authoring implementation."""

import math
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest


ROOT = Path(__file__).resolve().parents[3] / "spec/vectors/appearance"


def read(name):
    return tomllib.loads((ROOT / name).read_text(encoding="utf-8"))


class AppearanceReferences(unittest.TestCase):
    def test_negative_controls(self):
        ids = set()
        families = set()
        challenged = set()
        for path in sorted(ROOT.glob("*.toml")):
            for name, row in read(path.name)["vector"].items():
                with self.subTest(name=name):
                    self.assertNotIn(name, ids)
                    ids.add(name)
                    self.assertTrue(row["input"])
                    self.assertTrue(row["expected"])
                    families.add(row["family"])
                    if "wrong" in row:
                        wrong = row["wrong"].copy()
                        self.assertTrue(wrong.pop("reason"))
                        self.assertTrue(wrong)
                        for field, value in wrong.items():
                            self.assertNotEqual(value, row["expected"][field], field)
                        challenged.add(row["family"])
        self.assertEqual(families, {"rail", "frame", "visibility", "distance", "transfer",
                                    "recovery", "interruption", "placement"})
        self.assertEqual(challenged, families)

    def test_saw_loss_by_crossing_out_columns(self):
        rows = read("rail.toml")["vector"]
        marks = rows["rail_saw_marks"]
        planes = rows["frame_saw_planes"]
        centres = rows["frame_saw_centres"]
        density = centres["input"]["samples_per_mm"]
        length = marks["input"]["length_mm"]
        a, b = marks["input"]["saw_x_mm"]
        source = list(range(length * density))
        del source[a * density:b * density]
        self.assertEqual(len(source), marks["expected"]["joined_columns"])
        self.assertEqual(len(source) / density, marks["expected"]["joined_length_mm"])
        low, high = marks["input"]["cream_y_mm"]
        for (lo, hi), span, count in zip(
            marks["input"]["cream_x_mm"], marks["expected"]["joined_cream_columns"],
            marks["expected"]["joined_cream_texels"], strict=True,
        ):
            kept = [j for j, i in enumerate(source) if lo * density <= i < hi * density]
            self.assertEqual(kept, list(range(*span)) if span else [])
            self.assertEqual(len(kept) * (high - low) * density, count)
        near = [source[j] for j in centres["input"]["joined_columns"]]
        self.assertEqual(near, centres["expected"]["source_columns"])
        xs = [(i + 0.5) / density for i in near]
        self.assertEqual(xs, centres["expected"]["blank_x_mm"])
        self.assertEqual(xs[1] - xs[0], centres["expected"]["centre_separation_mm"])
        # The inside faces of these cells meet in the assembly.
        faces = [(near[0] + 1) / density, near[1] / density]
        self.assertEqual(faces, [p[0] for p in planes["expected"]["blank_mm"]])
        self.assertEqual(faces[1] - faces[0], planes["expected"]["saw_loss_mm"])
        repeat = planes["input"]["grain_repeat_mm"]
        self.assertEqual([x % repeat for x in faces], planes["expected"]["phase_mm"])
        joint = planes["input"]["assembly_mm"][0]
        self.assertEqual([joint % repeat] * 2, planes["wrong"]["phase_mm"])
        for item in (marks, centres, planes):
            self.assertEqual(item["input"]["saw_x_mm"], faces)
            self.assertEqual(faces[1] + item["input"]["right_shift_mm"], joint)
        self.assertEqual(marks["expected"]["undo_columns"], length * density)
        self.assertEqual(marks["expected"]["undo_cream_texels"], [
            (hi - lo) * (high - low) * density**2 for lo, hi in marks["input"]["cream_x_mm"]
        ])

    def test_colour_selection_loses_the_mask(self):
        row = read("rail.toml")["vector"]["rail_recolour"]
        art = row["input"]
        original = [art[layer] for layer in row["expected"]["visible"]]
        recoloured = [art["new_top"] if c == art["top"] else c for c in original]
        self.assertEqual(recoloured, row["wrong"]["rgb"])
        self.assertEqual([i for i, c in enumerate(original) if c != row["expected"]["rgb"][i]],
                         row["expected"]["changed_indices"])

    def test_weighted_paths_and_boundary_distance(self):
        rows = read("geometry.toml")["vector"]
        middle = rows["cover_middle"]
        # At the cover's height the three X hits are -22, 2 and 26.
        self.assertEqual(middle["expected"]["blocked"], [False, True, False])
        weights = middle["input"]["weights"]
        self.assertEqual((weights[0] + weights[-1]) / sum(weights), middle["expected"]["open_fraction"])
        self.assertAlmostEqual(2 / 3, middle["wrong"]["open_fraction"])
        rect = rows["rect_sides"]
        self.assertEqual(rect["expected"]["distance_mm"], [30, 0, 3, 0, math.hypot(3, 4)])
        self.assertEqual(rect["expected"]["side"], ["inside", "on", "outside", "on", "outside"])
        self.assertEqual(rect["wrong"]["distance_mm"][0], 0)

    def test_two_grids(self):
        rows = read("geometry.toml")["vector"]
        corner = rows["margin_corner"]
        v = corner["expected"]
        self.assertAlmostEqual(math.hypot(2.11, 2.11), v["point_distance_mm"])
        for i, offset in enumerate((2.5, 2.25)):
            self.assertAlmostEqual(math.hypot(offset, offset), v["signed_distance_mm"][i])
            self.assertAlmostEqual(v["codes"][i] * 100 / 65535 - 40, v["decoded_mm"][i])
            self.assertAlmostEqual(3.001 + math.sqrt(2) / (2 * (i + 1)), v["threshold_mm"][i])
            self.assertLess(v["point_distance_mm"], 3)
            self.assertTrue(3 < v["decoded_mm"][i] < v["threshold_mm"][i])
            self.assertTrue(v["minimum_protect"][i])
        edge = rows["visibility_edge"]["expected"]
        # At the boundary only the left path is open. Both outer paths
        # are open at the nearest centres on the positive side of the tie.
        self.assertEqual(edge["point_open"], 1 / 4)
        self.assertEqual(edge["centre_open"], [2 / 4, 2 / 4])
        self.assertEqual(edge["codes"], [32768, 32768])

    def test_studio_reads_codes_without_the_producer(self):
        row = read("geometry.toml")["vector"]["studio_consumer"]
        given, wanted = row["input"], row["expected"]
        maximum = 2 ** given["bits"] - 1
        lo, hi = given["distance"]["range_mm"]
        threshold = (given["margin_mm"] + given["distance"]["centre_error_mm"]
                     + math.hypot(*given["cell_mm"]) / 2)
        rough = given["roughness"]
        for i, code in enumerate(given["distance"]["codes"]):
            distance = lo + code * (hi - lo) / maximum
            exposure = given["open"]["codes"][i] / maximum
            self.assertAlmostEqual(distance, wanted["decoded_mm"][i], places=12)
            self.assertAlmostEqual(exposure, wanted["decoded_open"][i], places=12)
            self.assertEqual(distance <= threshold, wanted["protect"][i])
            gloss = exposure if distance > threshold else 0
            self.assertAlmostEqual((1 - gloss) * rough["protected"] + gloss * rough["exposed"],
                                   wanted["roughness"][i], places=12)

    def test_pair_and_dependencies(self):
        data = read("recovery.toml")
        rows = data["vector"]
        pair = rows["checked_pair"]
        self.assertEqual([a == b == pair["input"]["request"] for a, b in pair["input"]["close_far"]],
                         pair["expected"]["release_pair"])
        for name in ("first_export", "far_permission"):
            expected = rows[name]["expected"]
            current, held = set(expected["current"]), set(expected["held"])
            self.assertFalse(current & held)
            self.assertEqual(current | held, set(data["fixture"]["request"]["outputs"]))
            for output, needs in data["fixture"]["request"]["depends"].items():
                self.assertEqual(output in held, bool(held.intersection(needs)))
        grant = data["fixture"]["far_only"]
        scope = rows["permission_scope"]
        for request, allowed in zip(scope["input"], scope["expected"]["release"], strict=True):
            matches = all(request[k] == grant[k] for k in ("source", "relationship", "reason", "output"))
            self.assertEqual(matches and not request.get("image_missing"), allowed)

    def test_interruption_exposes_an_in_place_write(self):
        # Deliberately break a six-file group in a disposable directory.
        # Exit immediately after one replacement. There is no exporter here.
        data = read("recovery.toml")
        group = data["fixture"]["group"]
        row = data["vector"]["interrupt_before"]
        with tempfile.TemporaryDirectory() as tmp:
            files = [Path(tmp) / member for member in group["members"]]
            self.assertEqual(len(set(files)), group["count"])
            for member in files:
                member.write_bytes(b"A")
            self.assertEqual(sorted({f.read_text() for f in files}), row["expected"]["visible_at_stop"][0])
            stopped = subprocess.run(
                [sys.executable, "-I", "-B", "-c",
                 "import os, pathlib\npathlib.Path('close_image').write_bytes(b'B')\nos._exit(9)"],
                cwd=tmp, timeout=10,
            )
            self.assertEqual(stopped.returncode, 9)
            self.assertEqual(sorted({f.read_text() for f in files}), row["wrong"]["visible_at_stop"][0])
            self.assertEqual([f.name for f in files if f.read_bytes() == b"B"], ["close_image"])

    def test_reader_spanning_selection(self):
        data = read("recovery.toml")
        row = data["vector"]["reader_crossing"]
        members = data["fixture"]["group"]["members"]
        # Two immutable sets of distinguishable bytes. Interleave reads at
        # an explicit boundary, with no sleeps or timing assumptions.
        with tempfile.TemporaryDirectory() as tmp:
            for revision in ("A", "B"):
                root = Path(tmp) / revision
                root.mkdir()
                for name in members:
                    (root / name).write_text(f"{name}-{revision}", encoding="ascii")

            def observe(revision, names):
                return [(Path(tmp) / revision / name).read_text(encoding="ascii") for name in names]

            def expected(reader):
                return [f"{name}-{revision}" for name, revision in
                        zip(members, row["expected"][reader], strict=True)]

            first = observe("A", members[:2])
            second = observe("B", members)
            self.assertEqual(first + observe("A", members[2:]), expected("reader1"))
            self.assertEqual(second, expected("reader2"))
            self.assertNotEqual(first + second[2:], expected("reader1"))
            self.assertNotEqual(second[:-1], expected("reader2"))
            self.assertNotEqual(second[:-1] + observe("A", ["external_buffer"]), expected("reader2"))

    def test_split_independent_history_and_undo(self):
        data = read("placement.toml")
        rows = data["vector"]
        panels = data["fixture"]["panels"]
        xs = [point[0] for point in panels["points_mm"]]
        half_width = panels["cover_half_mm"][0]
        splits = rows["split_and_undo"]
        for offsets, state in zip(splits["input"]["cover_dx_mm"], splits["expected"]["finishes"], strict=True):
            for offset, observed in zip(offsets, state[:2], strict=True):
                exposed = ["1" if abs(x - offset) > half_width else "0" for x in xs]
                self.assertEqual("".join(exposed) + "1", observed)
        identity = rows["assignment_identity"]
        order = identity["input"]["candidate_row_order"]
        placement_names = [panels["names"][letter] for letter in "ABC"]
        by_name = dict(zip(placement_names, splits["expected"]["finishes"][1], strict=True))
        self.assertEqual(sorted(placement_names), identity["input"]["source_row_order"])
        self.assertEqual([by_name[name] for name in order], identity["expected"]["finishes_in_candidate_order"])
        for name in ("split_and_undo", "history_only"):
            expected = rows[name]["expected"]
            states = expected["finishes"]
            self.assertEqual(states[0], states[-1])
            self.assertEqual([len(set(s)) for s in states], expected["distinct_assets"])
            self.assertEqual({s[2] for s in states}, {"001"})
            for before, after, names in zip(states[:-1], states[1:], expected["changed_finishes"][1:], strict=True):
                self.assertEqual([k for k, a, b in zip("ABC", before, after, strict=True) if a != b], names)
        drift = rows["assignment_drift"]
        self.assertEqual(drift["expected"]["gap_after_mm"] - drift["expected"]["gap_before_mm"],
                         drift["input"]["candidate_sink_m"] * 1000)
        dx, _, dz = drift["input"]["directions"][0]
        for state in ("before", "after"):
            gap = drift["expected"][f"gap_{state}_mm"]
            outside = [int(abs(x * dz + gap * dx) > half_width * dz) for x in xs]
            self.assertEqual(outside, drift["expected"][f"open_{state}"])
        self.assertNotEqual(drift["expected"]["open_before"], drift["expected"]["open_after"])
        affected = drift["input"]["placement"] + ".model"
        self.assertEqual(set(drift["expected"]["held"]), {affected, "combined_scene"})
