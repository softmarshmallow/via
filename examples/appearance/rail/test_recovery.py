"""Run with the installed wheel, Pillow and the checkout's reference vectors."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch

from PIL import Image

import replace_rail as rail


VECTORS = Path(__file__).resolve().parents[3] / "spec/vectors/appearance"
DATA = tomllib.loads((VECTORS / "recovery.toml").read_text(encoding="utf-8"))
ROWS = DATA["vector"]


def contents(folder):
    return {p.relative_to(folder): sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob("*") if p.is_file()}


class Replacement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(cls.enterClassContext(TemporaryDirectory()))
        cls.old = rail.original()
        cls.new = rail.replacement()
        cls.original = rail.export(cls.root / "original", cls.old)
        cls.before = contents(cls.root / "original")
        cls.grant = rail.recovery.Omission(**dict(DATA["fixture"]["far_only"], source=cls.new.source))

    def attempt(self, name, drawing, **kwargs):
        folder = self.root / name
        report = rail.export(folder, drawing, **kwargs)
        self.assertEqual(report, json.loads((folder / "report.json").read_bytes()))
        files = {"close": "close", "far": "far", "pair": "pack.toml", "scene": "world.toml",
                 "badge": "badge.png"}
        for key, path in files.items():
            self.assertEqual((folder / "current" / path).exists(), key in report["current"])
        self.assertEqual((folder / "current/build/manifest.json").exists(), "scene" in report["current"])
        self.assertEqual((folder / "preview.png").exists(), report["preview"]["labelled"])
        return report

    def test_first_export(self):
        expected = ROWS["first_export"]["expected"]
        r = self.attempt("first", self.new)
        for key in ("current", "held", "job", "preview"):
            self.assertEqual(r[key], expected[key])
        self.assertIsNone(r["earlier"])
        self.assertEqual(r["affected"], expected["report_affected"])
        for key, value in expected["report"].items():
            self.assertEqual(r[key], self.new.source if key == "source" else value)

    def test_missing_retry(self):
        row = ROWS["missing_retry"]
        results = [self.attempt(f"try-{i}", self.new, earlier=self.original)
                   for i in range(row["input"]["attempts"])]
        for key in ("current", "held", "earlier", "job"):
            self.assertEqual([r[key] for r in results],
                             [self.old.source if x == "A" else x for x in row["expected"][key+"_each"]])
        self.assertEqual(contents(self.root / "original") == self.before, row["expected"]["earlier_intact"])

    def test_rail_reused_name(self):
        row = tomllib.loads((VECTORS / "rail.toml").read_text(encoding="utf-8"))["vector"]["rail_reused_name"]
        given, expected = row["input"], row["expected"]
        r = self.attempt("unrelated", self.new, earlier=self.original)
        self.assertNotEqual(r["source"], r["earlier"])
        self.assertEqual(r["earlier"], self.old.source)
        self.assertEqual(r["outcome"], expected["outcome"])
        self.assertEqual(r["detail"], expected["reason"])
        self.assertEqual(r["preview"]["omitted"], given["preview_omits"])
        self.assertEqual(r["preview"]["labelled"], expected["preview"] == "incomplete")
        self.assertEqual([name for k, name in (("close", "close_model"), ("pair", "pack"))
                          if k in r["held"]], expected["held"])
        self.attempt("same-name", rail.replacement(remove=True))
        a, b = [(self.root / x / "current/close/rail.gltf").read_bytes() for x in ("original", "same-name")]
        self.assertEqual([json.loads(x)["nodes"][0]["name"] for x in (a, b)], given["names"])
        self.assertEqual(a == b, given["same_dimensions_and_uv"])
        with Image.open(self.root / "original/current/close/face.png") as old, \
                Image.open(self.root / "unrelated/preview.png") as preview:
            self.assertEqual(old.getpixel((42, 46)), (229, 201, 150))
            self.assertEqual(preview.getpixel((42, 72+46)), (151, 63, 45))

    def test_far_permission(self):
        expected = ROWS["far_permission"]["expected"]
        r = self.attempt("allowed", self.new, permission=self.grant, earlier=self.original)
        for key in ("current", "held", "job"):
            self.assertEqual(r[key], expected[key])
        self.assertEqual(r["earlier"], self.old.source)
        self.assertEqual(r["omissions"], [expected["reported_omission"].replace("B/", self.new.source+"/")])

    def test_permission_scope(self):
        row = ROWS["permission_scope"]
        write = rail.write_model

        def break_binding(folder, drawing, output):
            write(folder, drawing, output)
            (folder / "face.png").unlink()

        for i, (q, allowed, reason) in enumerate(zip(row["input"], row["expected"]["release"],
                                                   row["expected"]["reason"], strict=True)):
            with self.subTest(q=q):
                b = rail.replacement(stock=q["source"], relationship=q["relationship"],
                                     offsets=(32, 128) if q["reason"] == "ambiguous" else ())
                with patch.object(rail, "write_model", break_binding if q.get("image_missing") else write):
                    result = self.attempt(f"scope-{i}", b, permission=self.grant)
                self.assertEqual(q["output"] in result["current"], allowed)
                self.assertEqual(result["status"][q["output"]], reason)
                # Both levels were requested. A held close copy can coexist with an authorised far one.
                self.assertEqual(any(s.endswith("/"+q["output"]) for s in result["omissions"]), allowed)
                if q.get("image_missing"):
                    self.assertIn("face.png", result["errors"]["far"])
                    self.assertEqual(result["current"], ["badge"])
                self.assertIn("badge", result["current"])

    def test_explicit_repairs(self):
        row = ROWS["explicit_repairs"]
        given, expected = row["input"], row["expected"]
        for i, edit in enumerate(given["edits"]):
            if "remap_x_mm" in edit:
                drawing = rail.replacement(rect=(edit["remap_x_mm"], edit["remap_y_mm"]))
            elif "registered_mask" in edit:
                mask = Image.new("L", rail.GRID.samples)
                for (x, y), selected in zip(given["points_mm"], edit["registered_mask"], strict=True):
                    if selected:
                        mask.paste(255, (int(x)*4, (41-int(y))*4, int(x+1)*4, (42-int(y))*4))
                path = self.root / "artist.png"
                mask.save(path)
                drawing = rail.replacement(mask=path)
            else:
                drawing = rail.replacement(remove=edit["remove_mark"])
            name = f"repair-{i}"
            r = self.attempt(name, drawing, permission=self.grant, earlier=self.original)
            self.assertEqual("pair" in r["current"], expected["pair_current"][i])
            self.assertEqual(bool(r["omissions"]), expected["omission_permission_used"][i])
            self.assertEqual(r["preview"]["labelled"], expected["incomplete_preview"][i])
            for output, scale in (("close", 4), ("far", 2)):
                with Image.open(self.root / name / "current" / output / "face.png") as face:
                    samples = [face.getpixel((int(x*scale), int((42-y)*scale))) == (229, 201, 150)
                               for x, y in given["points_mm"]]
                    self.assertEqual(samples, expected["scratch_each"][i])
                    self.assertEqual(face.getpixel((int(10.625*scale), int((42-30.375)*scale))), (151, 63, 45))

    def test_repair_without_old_art(self):
        read = rail.read_png

        def only_new(path, *args):
            if path.name == "shallow.png":
                raise FileNotFoundError(path)
            return read(path, *args)

        supplied = self.root / "registered.png"
        Image.new("L", rail.GRID.samples, 255).save(supplied)
        with patch.object(rail, "read_png", only_new):
            self.assertTrue(rail.replacement(remove=True).removed)
            self.assertEqual(rail.replacement(mask=supplied).matches, 1)

    def test_outside_face_is_not_a_repair(self):
        for bounds in ((21, 20), (-1, 1), (43, 44)):
            with self.subTest(bounds=bounds), self.assertRaises(ValueError):
                rail.replacement(rect=((25, 26), bounds))

    def test_unattended_request(self):
        def run(name, *options):
            path = self.root / name
            result = subprocess.run([sys.executable, "-B", rail.__file__, path, *options],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("incomplete", result.stdout)
            return json.loads((path / "report.json").read_bytes())

        missing = run("auto")
        grant = ["--omit-far-for", missing["source"]]
        self.assertEqual(run("auto-far", *grant)["current"], ["far", "badge"])
        ambiguous = run("auto-two", *grant, "--offset", "32", "--offset", "128")
        self.assertEqual(ambiguous["reason"], "ambiguous")
        self.assertEqual(ambiguous["current"], ["badge"])
        self.assertEqual(run("auto-no-grant")["current"], ["badge"])


if __name__ == "__main__":
    unittest.main()
