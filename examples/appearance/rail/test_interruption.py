"""Kill the installed authoring writer at the barriers in Appearance §8.4."""

from io import BytesIO
import json
from multiprocessing import get_context
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch

from PIL import Image

import replace_rail as rail
import versions


d = versions.delivery
DATA = tomllib.loads((Path(__file__).resolve().parents[3] /
                      "spec/vectors/appearance/recovery.toml").read_text(encoding="utf-8"))
ROWS = DATA["vector"]
GROUP = DATA["fixture"]["group"]
MP = get_context("spawn")


def hatch(stock):
    """Another drawing. One buffer serves two models, each with its own external PNG."""
    old = stock == "A"
    colour = "[0.1,0.3,0.3]" if old else "[0.5,0.2,0.1]"
    files = {"pack.toml": ('[asset.hatch]\nfile="close.gltf"\ndetail=["far.gltf"]\n'
                           f'colour={colour}\n').encode()}
    for level, size in (("close", 32), ("far", 16)):
        image = Image.new("RGB", (size, size), "#24615C" if old else "#973F2D")
        x = size//4 if old else size*3//4
        image.paste("#E5C996", (x, 0, x+2, size))
        raw = BytesIO()
        image.save(raw, format="PNG")
        files[level+".png"] = raw.getvalue()
        files[level+".gltf"] = rail.encode({
            "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
            "nodes": [{"mesh": 0}], "meshes": [{"primitives": [
                {"attributes": {"POSITION": 0, "TEXCOORD_0": 1}, "material": 0}]}],
            "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0},
                                                     "roughnessFactor": .84 if old else .63}}],
            "textures": [{"source": 0}], "images": [{"uri": level+".png"}],
            "buffers": [{"uri": "surface.bin", "byteLength": 120}],
            "bufferViews": [{"buffer": 0, "byteLength": 72},
                            {"buffer": 0, "byteOffset": 72, "byteLength": 48}],
            "accessors": [{"bufferView": 0, "componentType": 5126, "count": 6, "type": "VEC3",
                           "min": [0, 0, 0], "max": [1, 1, 0]},
                          {"bufferView": 1, "componentType": 5126, "count": 6, "type": "VEC2"}],
        })
    vertices = ((0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1))
    files["surface.bin"] = (b"".join(struct.pack("<3f", x, y, 0) for x, y in vertices)
                            + b"".join(struct.pack("<2f", x, 1-y if old else y) for x, y in vertices))
    return files


def choose(folder, stock):
    def verify(path):
        rail.check_pack(path / "pack.toml")
        return True

    return d.select(folder, source=stock, files=hatch(stock), verify=verify)


def read_members(folder, *, pause=None):
    # Resolve the selection exactly once, then follow the files actually referenced.
    selected = d.selected(folder)
    if selected is None:
        return []
    return read_directory(selected.path, pause=pause)


def read_directory(path, *, pause=None):
    pack = (path / "pack.toml").read_bytes()
    pair = tomllib.loads(pack.decode())["asset"]["hatch"]
    close = pair["file"]
    far, = pair["detail"]
    members = {"pack.toml": pack, close: (path / close).read_bytes()}
    if pause:
        pause()
    for name in (close, far):
        if name not in members:
            members[name] = (path / name).read_bytes()
        model = json.loads(members[name])
        for key in ("images", "buffers"):
            uri = model[key][0]["uri"]
            members[uri] = (path / uri).read_bytes()
    originals = {key: hatch(key) for key in ("A", "B")}
    if members.keys() != originals["A"].keys():
        raise AssertionError("Incomplete group")
    result = []
    for name, contents in members.items():
        match, = [key for key, values in originals.items() if values[name] == contents]
        result.append(match)
    return result


def retry(root, candidate=None):
    # The same input path may name a different blank or revoke permission at restart.
    values = json.loads((root / "request.json").read_bytes())
    request = rail.replacement(stock=values["stock"], offsets=values["offsets"])
    permission = rail.recovery.Omission(**values["grant"]) if values["grant"] else None
    return versions.replace(root, request, permission=permission, far_only=values["far"], candidate=candidate)


def writer(pipe, root, event, use_rail):
    def stop(phase, path):
        if phase == "wrote_member" and path.name == "close.png":
            phase, path = "after_close_image", path.parent
        if phase == event:
            pipe.send(path)
            pipe.recv()

    with patch.object(d, "_checkpoint", stop):
        if use_rail:
            retry(root)
        else:
            choose(root, "B")


def reader(pipe, root):
    pipe.send(read_members(root))


class Interrupted(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.assertEqual(len(hatch("A")), GROUP["count"])
        for name, data in hatch("A").items():
            self.assertNotEqual(data, hatch("B")[name])

    def start(self, target, *args):
        pipe, child = MP.Pipe()
        process = MP.Process(target=target, args=(child, *args))
        process.start()
        child.close()

        def close():
            if process.is_alive():
                process.kill()
            process.join(15)
            pipe.close()

        self.addCleanup(close)
        self.assertTrue(pipe.poll(45), "Timed out waiting for the test barrier.")
        return process, pipe.recv()

    def fresh_read(self, root):
        process, result = self.start(reader, root)
        process.join(15)
        self.assertEqual(process.exitcode, 0)
        return result

    def interrupt(self, root, event, use_rail=False):
        process, path = self.start(writer, root, event, use_rail)
        self.assertTrue(process.is_alive())
        if event == "during_external_buffer":
            self.assertLess(0, (path / "surface.bin").stat().st_size)
            self.assertLess((path / "surface.bin").stat().st_size, 120)
        if event == "after_close_image":
            self.assertEqual((path / "close.png").read_bytes(), hatch("B")["close.png"])
        process.kill()
        process.join(15)
        self.assertIsNotNone(process.exitcode)
        self.assertNotEqual(process.exitcode, 0)
        return path

    def stopped(self, name):
        row = ROWS[name]
        given, expected = row["input"], row["expected"]
        stops = given.get("stops") or [given["stop"]]
        for i, stop in enumerate(stops):
            with self.subTest(stop=stop):
                root = self.root / stop
                if given["prior"] != "none":
                    choose(root, given["prior"])
                self.interrupt(root, stop)
                at_stop = read_members(root)
                restarted = self.fresh_read(root)
                self.assertEqual(d.selected(root) is None, given["prior"] == "none")
                if "b_current" in expected:
                    self.assertEqual(d.selected(root).source == "B", expected["b_current"][i])
                choose(root, given["request"])
                retried = self.fresh_read(root)
                for key, actual in (("visible_at_stop", at_stop), ("visible_after_restart", restarted),
                                    ("visible_after_retry", retried)):
                    want = expected[key]
                    if want and isinstance(want[0], list):
                        want = want[i]
                    self.assertEqual(sorted(set(actual)), want)
                    self.assertEqual(len(actual), GROUP["count"] if want else 0)
                if name == "interrupt_before":
                    self.assertEqual(len(at_stop), expected["member_counts"][i])
                if name == "interrupt_after":
                    self.assertEqual(list(map(len, (at_stop, restarted, retried))), expected["member_counts"])
                if name == "interrupt_first":
                    self.assertEqual(len(retried), expected["members_after_retry"])

    def test_removing_selection_exposes_a_mixed_hatch(self):
        path = self.root / "in-place"
        path.mkdir()
        for name, data in hatch("A").items():
            (path / name).write_bytes(data)
        (path / "close.png").write_bytes(hatch("B")["close.png"])
        rail.check_pack(path / "pack.toml")
        members = read_directory(path)
        self.assertEqual(members.count("A"), 5)
        self.assertEqual(members.count("B"), 1)

    def test_interrupt_first(self):
        self.stopped("interrupt_first")

    def test_interrupt_before(self):
        self.stopped("interrupt_before")

    def test_interrupt_after(self):
        self.stopped("interrupt_after")

    def test_reader_crossing(self):
        row = ROWS["reader_crossing"]
        choose(self.root, row["input"]["prior"])
        second = []

        def switch():
            choose(self.root, row["input"]["request"])
            second.extend(self.fresh_read(self.root))

        first = read_members(self.root, pause=switch)
        self.assertEqual(first, row["expected"]["reader1"])
        self.assertEqual(second, row["expected"]["reader2"])

    def test_retry_recheck(self):
        row = ROWS["retry_recheck"]
        expected = row["expected"]
        for i, given in enumerate(row["input"]):
            with self.subTest(change=given["change"]):
                root = self.root / given["change"]
                original = versions.replace(root, rail.original())
                far = given["request"] == "B_far_only"
                grant = dict(DATA["fixture"]["far_only"], source=rail.replacement().source) if far else None
                values = dict(stock="B", offsets=[] if far else [128], grant=grant, far=far)
                request_path = root / "request.json"
                request_path.write_bytes(rail.encode(values))
                stage = self.interrupt(root, "verified_before_selection", use_rail=True)
                if given["change"] == "alter_candidate_image_same_path":
                    target = stage / "close/face.png"
                    Image.new("RGB", (1008, 168), "#805121").save(target)
                    rail.check_pack(stage / "pack.toml")
                elif given["change"] == "replace_with_unmapped_C_same_path":
                    request_path.write_bytes(rail.encode(dict(values, stock="C", offsets=[])))
                else:
                    self.assertTrue((stage / "far/rail.gltf").exists())
                    request_path.write_bytes(rail.encode(dict(values, grant=None)))
                with self.assertRaises(d.Held) as held:
                    retry(root, candidate=stage)
                self.assertEqual(held.exception.reason, expected["reasons"][i])
                current = d.selected(root)
                self.assertEqual(current.path == stage, expected["reuse_staged"][i])
                self.assertEqual(current != original, expected["changed_output_current"][i])
                self.assertEqual(versions.selected_stock(root), expected["visible_before_repair"][i][0])
                self.assertIsNone(d.selected(root / "distant"))
                self.assertEqual(current, original)
