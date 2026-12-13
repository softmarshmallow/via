"""Regression vectors for the portable assembly and its Via export worker."""

import json
import math
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

SCRIPT = Path(__file__).with_name("linear_spans.py")
MODULE = runpy.run_path(str(SCRIPT))
fit_assembly = MODULE["fit_assembly"]


def recipe():
    return {
        "mounts": {"a": [1, 3, 7], "b": [3, 3, 7], "c": [5, 3, 7], "d": [7, 3, 7]},
        "stocks": {
            "rail": {"asset": "original", "start": [0.25, 0, 0.2], "end": [2.25, 0, 0.2], "fit": "axial"}
        },
        "spans": {
            "ab": {"from": "a", "to": "b", "stock": "rail"},
            "cord_ab": {"from": "a", "to": "b", "sag": 0.4},
            "bc": {"from": "b", "to": "c", "stock": "rail"},
            "unused": {"from": "b", "to": "c", "stock": "rail"},
            "cd": {"from": "c", "to": "d", "stock": "rail"},
        },
        "gaps": ["unused"],
    }


def apply(transform, xyz):
    return [sum(transform[i + j] * xyz[j] for j in range(3)) + transform[i + 3] for i in (0, 4, 8)]


class FitTests(unittest.TestCase):
    def assert_point(self, actual, expected):
        for a, b in zip(actual, expected, strict=True):
            self.assertAlmostEqual(a, b, places=10)

    def test_move_support_refits_incident_members_keeps_original_and_authored_gap(self):
        data = recipe()
        before = fit_assembly(data)
        data["mounts"]["b"] = [4, 4, 8]
        after = fit_assembly(data)
        self.assertEqual(after["gaps"], ["unused"])
        self.assertNotIn("unused", after["members"])
        self.assertEqual(
            {k for k in after["members"] if before["members"][k] != after["members"][k]},
            {"ab", "bc", "cord_ab"},
        )
        for name in ("ab", "bc"):
            member = after["members"][name]
            self.assertEqual(member["asset"], "original")
            self.assert_point(
                apply(member["transform"], data["stocks"]["rail"]["start"]),
                data["mounts"][member["from"]],
            )
            self.assert_point(
                apply(member["transform"], data["stocks"]["rail"]["end"]), data["mounts"][member["to"]]
            )
        self.assertEqual(after["members"]["cord_ab"]["points"], [[1, 3, 7], [2.5, 3.5, 7.1], [4, 4, 8]])

    def test_arbitrary_local_axis_noncentral_origin_roll_and_section(self):
        data = recipe()
        stock = data["stocks"]["rail"]
        stock.update(start=[1, 2, 3], end=[3, 4, 5], up=[0, 1, 0])
        data["mounts"]["b"] = [-3, -2, 11]
        result = fit_assembly(data)["members"]["ab"]["transform"]
        self.assert_point(apply(result, stock["start"]), data["mounts"]["a"])
        self.assert_point(apply(result, stock["end"]), data["mounts"]["b"])
        # Two independent transverse vectors and their sum preserve their lengths and angle.
        for transverse in ((1, -1, 0), (0, 1, -1), (1, 0, -1)):
            self.assertAlmostEqual(
                math.dist(apply(result, transverse), apply(result, [0, 0, 0])),
                math.hypot(*transverse),
                places=10,
            )
        # Proper transform: no handedness reversal.
        r, s, t = [result[i : i + 3] for i in (0, 4, 8)]
        self.assertGreater(sum(x * y for x, y in zip(r, MODULE["_cross"](s, t))), 0)

    def test_fixed_stock_and_bounded_axial_stock_refuse_bad_fit(self):
        data = recipe()
        data["stocks"]["rail"]["fit"] = "fixed"
        self.assertEqual(fit_assembly(data)["members"]["ab"]["asset"], "original")
        data["mounts"]["b"][2] += 1
        with self.assertRaisesRegex(ValueError, "span ab: fixed stock"):
            fit_assembly(data)
        data["stocks"]["rail"].update(fit="axial", max_length=2)
        with self.assertRaisesRegex(ValueError, "span ab: required length"):
            fit_assembly(data)

    def test_fixed_stock_reports_shortfall_surplus_and_near_tolerance(self):
        data = recipe()
        data["spans"] = {"ab": {"from": "a", "to": "b", "stock": "rail"}}
        data["gaps"] = []
        data["mounts"]["a"] = [0, 0, 0]
        data["stocks"]["rail"].update(start=[0, 0, 0], end=[2.5, 0, 0], fit="fixed")
        for endpoint, expected in [
            ([2.5, 0, 0.5], "mounts require 2.550 m (short by 49.51 mm)"),
            ([2.45, 0, 0], "mounts require 2.450 m (long by 50.00 mm)"),
            ([2.500005, 0, 0], "mounts require 2.500 m (short by 5.00 µm)"),
            ([2.499999998, 0, 0], "mounts require 2.500 m (long by 2.00 nm)"),
            ([2.500000001001, 0, 0], "mounts require 2.500 m (short by just over 1 nm)"),
        ]:
            with self.subTest(endpoint=endpoint):
                data["mounts"]["b"] = endpoint
                with self.assertRaises(ValueError) as caught:
                    fit_assembly(data)
                self.assertEqual(
                    str(caught.exception), f"span ab: fixed stock 'original' is 2.500 m; {expected}"
                )
        data["mounts"]["b"] = [2.500000001, 0, 0]
        self.assertIn("ab", fit_assembly(data)["members"])

    def test_vertical_stock_needs_explicit_transverse_world_axis(self):
        data = recipe()
        data["mounts"]["b"] = [1, 3, 10]
        data["spans"].pop("cord_ab")
        with self.assertRaisesRegex(ValueError, "up is parallel"):
            fit_assembly(data)
        data["stocks"]["rail"]["world_up"] = [0, 1, 0]
        self.assert_point(
            apply(fit_assembly(data)["members"]["ab"]["transform"], [2.25, 0, 0.2]), [1, 3, 10]
        )

    def test_reverse_direction_and_zero_sag(self):
        data = recipe()
        data["spans"]["reverse"] = {"from": "b", "to": "a", "stock": "rail"}
        data["spans"]["cord_ab"]["sag"] = 0
        members = fit_assembly(data)["members"]
        self.assert_point(apply(members["reverse"]["transform"], [2.25, 0, 0.2]), [1, 3, 7])
        self.assertEqual(members["cord_ab"]["points"][1], [2, 3, 7])

    def test_input_validation(self):
        for table, key, bad in [
            ("mounts", "a", [1, True, 0]),
            ("mounts", "a", [1, 2, float("nan")]),
            ("mounts", "a", [1, 2, None]),
            ("mounts", "a", [3, 3, 7]),
            ("spans", "ab", {"from": "missing", "to": "b", "stock": "rail"}),
            ("spans", "ab", {"from": "a", "to": "b", "sag": -1}),
            ("spans", "ab", {"from": "a", "to": "b", "stock": "rail", "sag": 0}),
            ("spans", "ab", {"from": "a", "to": "b", "sqa": 0}),
            ("stocks", "rail", {"asset": "stock", "start": [0, 0, 0], "end": [0, 0, 0], "fit": "axial"}),
        ]:
            with self.subTest(bad=bad):
                data = recipe()
                data[table][key] = bad
                with self.assertRaises(ValueError):
                    fit_assembly(data)
        for gaps in (["new"], ["ab", "ab"], "ab"):
            data = recipe()
            data["gaps"] = gaps
            with self.assertRaises(ValueError):
                fit_assembly(data)
        data = recipe()
        data["spans"] = {"ab": {"from": "a", "to": "b", "sag": 0.1}}
        data["gaps"] = []
        data["mounts"]["b"] = [1, 3, 11]
        with self.assertRaisesRegex(ValueError, "horizontal run"):
            fit_assembly(data)

    def test_cli_resolves_named_feature_attrs_and_preserves_prior_output_on_failure(self):
        data = recipe()
        features = {
            "features": [
                {
                    "kind": "linear_span",
                    "attrs": {
                        "start": {"name": spec["from"], "at": data["mounts"][spec["from"]]},
                        "end": {"name": spec["to"], "at": data["mounts"][spec["to"]]},
                    },
                }
                for spec in data["spans"].values()
            ]
        }
        expected = fit_assembly(data)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            data.pop("mounts")
            (root / "data.json").write_text(json.dumps(data))
            path = root / "features.json"
            path.write_text(json.dumps(features))
            cmd = [
                sys.executable,
                "-B",
                str(SCRIPT),
                str(root / "data.json"),
                "--features",
                str(path),
                "-o",
                str(root / "result.json"),
            ]
            subprocess.run(cmd, check=True)
            previous = (root / "result.json").read_bytes()
            self.assertEqual(json.loads(previous), expected)
            subprocess.run(cmd, check=True)
            self.assertEqual((root / "result.json").read_bytes(), previous)
            features["features"][0]["attrs"]["start"]["at"] = [1, 3, 8]
            path.write_text(json.dumps(features))
            failed = subprocess.run(cmd, capture_output=True, text=True, check=False)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("conflicting resolved positions", failed.stderr)
            self.assertEqual((root / "result.json").read_bytes(), previous)


class ExportTests(unittest.TestCase):
    def test_worker_reads_resolved_endpoints_and_pack_records_only(self):
        class Step:
            id = "spans"

            def __init__(self):
                self.params = {
                    "stocks": {"wood": {"asset": "rail", "start": "near", "end": "far", "fit": "axial"}}
                }

            def features(self, select, columns, resolve_names):
                if select != "kind:linear_span" or resolve_names != ["start", "end"]:
                    raise AssertionError("wrong query")
                return {
                    "name": ["edge", "gap", "wire"],
                    "stock": ["wood", "wood", ""],
                    "sag": [0, 0, 0.2],
                    "gap": [False, True, False],
                    "start": ["a"] * 3,
                    "end": ["b"] * 3,
                    "start.x": [1000] * 3,
                    "start.y": [3000] * 3,
                    "start.z": [7] * 3,
                    "start.z?": [1] * 3,
                    "end.x": [3000] * 3,
                    "end.y": [3000] * 3,
                    "end.z": [8] * 3,
                    "end.z?": [1] * 3,
                }

            def pack(self, ids, columns):
                assert ids == ["rail"] and columns == ["mounts", "delivery"]
                return {
                    "id": ids,
                    "mounts": [
                        json.dumps(
                            {"near": {"at": [250, 0], "rise": 60}, "far": {"at": [2750, 0], "rise": 60}}
                        )
                    ],
                    "delivery": ['{"source":"model","files":[]}'],
                }

        with tempfile.TemporaryDirectory() as folder:
            step = Step()
            step.out = SimpleNamespace(folder=folder)
            MODULE["export"](step)
            doc = json.loads((Path(folder) / "spans.json").read_text())
        self.assertEqual(doc["assets"], {"rail": {"source": "model", "files": []}})
        self.assertEqual(doc["gaps"], ["gap"])
        self.assertEqual(doc["members"]["wire"]["points"][1], [2, 3, 7.3])
        self.assertEqual(doc["members"]["edge"]["asset"], "rail")
        self.assertLess(
            math.dist(apply(doc["members"]["edge"]["transform"], [0.25, 0, 0.06]), [1, 3, 7]), 1e-9
        )


if __name__ == "__main__":
    unittest.main()
