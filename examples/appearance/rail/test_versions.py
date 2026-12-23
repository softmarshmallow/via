"""Appearance §5. Check the actual two resolutions and their bound images."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch

from PIL import Image

import replace_rail as rail
import versions


ROWS = tomllib.loads((Path(__file__).resolve().parents[3] /
                      "spec/vectors/appearance/recovery.toml").read_text(encoding="utf-8"))["vector"]


def channels(root):
    pack = tomllib.loads((root / "pack.toml").read_text(encoding="utf-8"))["asset"]["door_rail"]
    out = []
    for path in (pack["file"], *pack["detail"]):
        model = root / path
        gltf = json.loads(model.read_bytes())
        out.append((path, gltf))
        for primitive in gltf["meshes"][0]["primitives"]:
            material = gltf["materials"][primitive["material"]]["pbrMetallicRoughness"]
            slot = gltf["textures"][material["baseColorTexture"]["index"]]["source"]
            uri = gltf["images"][slot]["uri"]
            with Image.open(model.parent / uri) as image:
                out.append((uri, image.mode, image.size, image.tobytes()))
    return out


class Pair(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.library = self.root / "selected"
        self.a = rail.original()
        self.b = rail.replacement(offsets=(128,))

    def test_checked_pair(self):
        vector = ROWS["checked_pair"]
        held = versions.delivery.Held
        folders = {}
        for key, request in (("A", self.a), ("B", self.b)):
            folders[key] = self.root / key
            versions.replace(folders[key], request)
        expected = versions.delivery.selected(folders["B"])
        trials = []
        for close, far in vector["input"]["close_far"]:
            with self.subTest(close=close, far=far):
                target = self.root / (close + far)
                candidate = shutil.copytree(expected.path, target / "attempt")
                for level, owner in (("close", close), ("far", far)):
                    source = versions.delivery.selected(folders[owner]).path
                    shutil.copytree(source / level, candidate / level, dirs_exist_ok=True)
                # Every combination passes the ordinary structural check.
                rail.check_pack(candidate / "pack.toml")
                earlier = versions.replace(target / "selected", self.a)
                try:
                    answer = versions.replace(target / "selected", self.b, candidate=candidate)
                except held as exc:
                    self.assertEqual(exc.reason, "changed_contents")
                    self.assertEqual(earlier, versions.delivery.selected(target / "selected"))
                    trials.append(False)
                else:
                    self.assertEqual(channels(answer.path), channels(expected.path))
                    trials.append(True)
        self.assertEqual(trials, vector["expected"]["release_pair"])

    def test_undo_revision(self):
        vector = ROWS["undo_revision"]
        seed = vector["input"]["seed"]
        answers, history = [], [self.a]
        for edit in vector["input"]["edits"]:
            if edit == "remap_B":
                history.append(self.b)
            elif edit == "undo_to_A":
                history.pop()
            elif edit == "rebuild_A":
                history = [rail.original()]
            versions.replace(self.library, history[-1], seed=seed)
            answers.append(versions.delivery.selected(self.library))
        sources = {versions.revision(request, seed): request.inputs["stock"] for request in (self.a, self.b)}
        self.assertEqual([sources[r.source] for r in answers], vector["expected"]["selected"])
        original = channels(answers[0].path)
        self.assertEqual([channels(r.path) == original for r in answers],
                         vector["expected"]["matches_original_channels_and_bindings"])
        changed = versions.replace(self.library, self.a, seed="rail_wear_8")
        self.assertNotEqual(changed.source, answers[0].source)
        self.assertNotEqual(channels(changed.path), original)
        self.assertEqual(channels(answers[0].path), original)

    def test_unknown_and_far_only_do_not_replace_pair(self):
        a = versions.replace(self.library, self.a)
        unknown = rail.replacement()
        grant = rail.recovery.Omission(unknown.source, "long_scratch", "missing", "far")
        for permission in (None, grant):
            with self.assertRaises(versions.delivery.Held) as error:
                versions.replace(self.library, unknown, permission=permission)
            self.assertEqual(error.exception.reason, "missing")
            self.assertEqual(versions.delivery.selected(self.library), a)
        distant = versions.replace(self.library, unknown, permission=grant, far_only=True)
        self.assertEqual(versions.delivery.selected(self.library / "distant"), distant)
        self.assertFalse((distant.path / "close").exists())
        self.assertFalse((distant.path / "build").exists())
        record = json.loads((distant.path / "artwork.json").read_bytes())
        self.assertEqual(record["omissions"][0]["output"], "far")
        with self.assertRaises(versions.delivery.Held):
            versions.replace(self.library, unknown, far_only=True)
        self.assertEqual(versions.delivery.selected(self.library / "distant"), distant)
        self.assertEqual(versions.delivery.selected(self.library), a)

    def test_stale_image_from_writer_cannot_certify_itself(self):
        earlier = versions.replace(self.library, self.a)
        real = rail.write_model

        def stale(folder, drawing, output):
            real(folder, drawing, output)
            if output == "far":
                shutil.copyfile(earlier.path / "far/face.png", folder / "face.png")

        with patch.object(rail, "write_model", stale), self.assertRaises(versions.delivery.Held):
            versions.replace(self.library, self.b)
        self.assertEqual(versions.delivery.selected(self.library), earlier)

    def test_missing_stroke_reports_the_earlier_pair(self):
        earlier = versions.replace(self.library, self.a)
        cli = subprocess.run([sys.executable, "-B", versions.__file__, self.library], text=True, capture_output=True)
        self.assertNotEqual(cli.returncode, 0)
        report = json.loads(cli.stderr)
        self.assertEqual(report["source"], rail.replacement().source)
        self.assertEqual(report["earlier"], earlier.source)
        self.assertEqual(report["reason"], "missing")
        self.assertEqual(report["relationship"], "long_scratch")
        self.assertIn("scene", report["held"])
        self.assertIn("--offset", report["remedy"])
