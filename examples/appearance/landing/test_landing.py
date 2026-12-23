"""Check §6 on the checked instances, their actual GLBs and two independently sampled points."""

from dataclasses import replace
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch

from PIL import Image

import landing as site


DATA = tomllib.loads((Path(__file__).resolve().parents[3] /
                      "spec/vectors/appearance/placement.toml").read_text(encoding="utf-8"))
ROWS = DATA["vector"]
PANELS = DATA["fixture"]["panels"]
NAMES = PANELS["names"]
A, B, C = NAMES.values()
SHORT = {name: letter for letter, name in NAMES.items()}


def read_face(path):
    raw = path.read_bytes()
    length, = struct.unpack_from("<I", raw, 12)
    doc = json.loads(raw[20:20+length])
    primitive = doc["meshes"][doc["nodes"][0]["mesh"]]["primitives"][0]
    slot = doc["materials"][primitive["material"]]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
    image = doc["images"][doc["textures"][slot]["source"]]
    view = doc["bufferViews"][image["bufferView"]]
    start = 28+length+view.get("byteOffset", 0)
    with Image.open(BytesIO(raw[start:start+view["byteLength"]])) as png:
        return png.convert("RGB")


def probes(face):
    # The two stone samples darken on exposure. The old spill has a rust-coloured centre.
    def colour(u, v):
        return face.getpixel((int((u+1000)*face.width/2000), int((1000-v)*face.height/2000)))

    openness = ["1" if colour(*point)[0] < 130 else "0" for point in PANELS["points_mm"]]
    red, green, _ = colour(0, -455)
    return "".join([*openness, "1" if red-green > 45 else "0"])


def read_scene(root):
    build = root / "build"
    meta = json.loads((build / "manifest.json").read_bytes())
    names = (build / "instances/names.txt").read_text(encoding="utf-8").splitlines()
    ids = {}
    for chunk in meta["chunks"]:
        for key, (start, count) in chunk["instances"].items():
            for name in names[start:start+count]:
                if name in SHORT:
                    ids[name] = key
    images = {name: read_face(root / "models" / meta["assets"][key]["files"][0]["path"])
              for name, key in ids.items()}
    return meta, [name for name in names if name in SHORT], ids, images


def abbreviated(outputs):
    return [".".join([SHORT.get(head, head), *rest]) for head, *rest in (s.split(".") for s in outputs)]


class Landing(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, VIA_CONFIG_DIR=str(self.root / "profile"),
                                    VIA_DEV_STORE=str(self.root / "store")))
        self.dest = self.root / "site"
        self.draw = site.Drawing(selected=tuple(NAMES[k] for k in PANELS["selection"]))
        self.assertEqual(site.PANELS, (A, B, C))

    def build(self, drawing, permission=None):
        return site.rebuild(self.dest, drawing, permission=permission, trust=True)

    def complete(self, drawing):
        result = self.build(drawing)
        self.assertFalse(result.report["held"], result.report)
        self.assertEqual(result.path, site.delivery.selected(self.dest).path)
        meta, order, ids, images = read_scene(result.path)
        self.assertEqual(set(ids), set(SHORT))
        self.assertEqual(result.report["assignments"], ids)
        return result, meta, order, ids, images

    def partial(self, result, expected):
        self.assertEqual(abbreviated(result.report["held"]), expected["held"])
        self.assertFalse((result.path / "build").exists())
        self.assertFalse((result.path / "world.toml").exists())
        site.command("pack", "check", result.path / "standalone.toml")
        self.assertIsNone(site.delivery.selected(self.dest))
        finishes = []
        for name in (A, B, C):
            key = result.report["assignments"].get(name)
            finishes.append(probes(read_face(result.path / "models" / (key+".glb"))) if key else "held")
        if "finishes" in expected:
            self.assertEqual(finishes, expected["finishes"])

    def test_sharing_default(self):
        row = ROWS["sharing_default"]
        i, e = row["input"], row["expected"]
        result, _, _, ids, images = self.complete(site.Drawing(dx=tuple(i["cover_dx_mm"])))
        self.assertEqual(result.report["prepared"], e["prepared"])
        self.assertEqual([probes(images[k]) for k in (A, B, C)], e["finishes"])
        self.assertEqual(len(set(ids.values())), e["distinct_assets"])

    def test_await_rebuild(self):
        row = ROWS["await_rebuild"]
        first = self.complete(self.draw)[0]
        edit = replace(self.draw, dx=tuple(row["input"]["cover_dx_mm"]))
        with patch.object(site, "prepare", side_effect=AssertionError("unexpected preparation")):
            result = site.request(self.dest, edit, requested=row["input"]["rebuild"])
        self.assertEqual(result.path, first.path)
        self.assertEqual(result.report["prepared"], row["expected"]["prepared"])
        images = read_scene(result.path)[-1]
        self.assertEqual([probes(images[k]) for k in (A, B, C)], row["expected"]["last_delivery"])

    def sequence(self, row, drawings):
        expected = row["expected"]
        saved, previous, sources = [], {}, []
        for i, drawing in enumerate(drawings):
            result, meta, _, ids, images = self.complete(drawing)
            self.assertEqual(result.report["prepared"], [A, B])
            observed = [probes(images[name]) for name in (A, B, C)]
            self.assertEqual(observed, expected["finishes"][i])
            if "stains" in expected:
                self.assertEqual([f.endswith("1") for f in observed], expected["stains"])
            self.assertEqual(len(set(ids.values())), expected["distinct_assets"][i])
            current = {k: sha256(v.tobytes()).hexdigest() for k, v in images.items()}
            changed = [SHORT[k] for k in (A, B, C) if k in previous and previous[k] != current[k]]
            self.assertEqual(changed, expected["changed_finishes"][i])
            previous = current
            sources.append(result.report["source_build"])
            saved.append((result.path, meta["id"], ids, current))
        self.assertEqual(saved[0][1:], saved[-1][1:])
        # Inspect the old, shared directory again after all the splits.
        self.assertEqual(read_scene(saved[0][0])[-1], read_scene(saved[-1][0])[-1])
        return sources

    def test_split_and_undo(self):
        row = ROWS["split_and_undo"]
        self.sequence(row, [replace(self.draw, dx=tuple(pair)) for pair in row["input"]["cover_dx_mm"]])

    def test_history_only(self):
        row = ROWS["history_only"]
        sources = self.sequence(row, [replace(self.draw, stains=(True, b, True)) for b in row["input"]["stain_B"]])
        self.assertEqual(len(set(sources)), len(set(row["input"]["world_revision"])))

    def test_assignment_identity(self):
        row = ROWS["assignment_identity"]
        i, e = row["input"], row["expected"]
        result, meta, order, ids, images = self.complete(replace(self.draw, dx=tuple(i["cover_dx_mm"])))
        self.assertEqual(len(meta["chunks"]), 1)
        self.assertEqual(result.report["source_order"], i["source_row_order"])
        self.assertEqual(order, i["candidate_row_order"])
        self.assertEqual(ids[A], i["variant_A"])
        self.assertEqual([probes(images[k]) for k in order], e["finishes_in_candidate_order"])
        self.assertEqual([k for k in order if ids[k] != i["shared_asset"]], e["changed_names"])

    def test_producer_choice(self):
        row = ROWS["producer_choice"]
        i, e = row["input"], row["expected"]
        result = self.build(replace(self.draw, dx=(0, i["cover_dx_B_mm"]),
                                    accepts_asset=i["producer_accepts_asset"]))
        self.assertIn(B, result.report["source_order"])
        self.assertEqual(result.report["issues"][B], e["reason"])
        self.partial(result, e)
        ordinary = self.complete(site.Drawing(accepts_asset=False))[0]
        self.assertEqual((ordinary.path / "steps/row.py").read_bytes(),
                         site.STEP.with_name("fixed.py").read_bytes())

    def test_placement_permission(self):
        row = ROWS["placement_permission"]
        i, e = row["input"], row["expected"]
        drawing = replace(self.draw, stains=(None, None, True))
        first = self.build(drawing)
        self.assertNotEqual(first.report["sources"][A], first.report["sources"][B])
        grant = site.recovery.Omission(**dict(i["permission"], source=first.report["sources"][A],
                                             output=A+".model"))
        result = self.build(drawing, permission=grant)
        self.assertEqual(abbreviated(result.report["available"]), e["available"])
        self.assertEqual(abbreviated(result.report["omissions"]), e["reported_omissions"])
        self.partial(result, e)

    def test_unresolved_direction_holds_only_affected_placement(self):
        result = self.build(replace(self.draw, rays=((0, 0, 0), (0, 0, 1))))
        self.assertEqual(result.report["issues"], {A: "nonpositive_normal_component"})
        self.assertEqual(result.report["prepared"], [B])
        self.assertEqual(abbreviated(result.report["available"]), ["B.model", "C.model"])
        self.partial(result, {"held": ["A.model", "combined_scene"]})

    def test_missing_pairing(self):
        row = ROWS["missing_pairing"]
        i, e = row["input"], row["expected"]
        result = self.build(replace(self.draw, pairing=(i["pairing_A"], PANELS["paired_covers"]["B"]),
                                    dx=(0, i["cover_dx_B_mm"])))
        self.assertEqual(result.report["issues"][A], e["reason"])
        self.partial(result, e)

    def test_incompatible_identity(self):
        row = ROWS["incompatible_identity"]
        counts, merged = [], []
        for difference in row["input"]["different_on_B"]:
            with self.subTest(change=difference):
                b = dict(collision=dict(collision="box"), game_identity=dict(game="checkpoint"),
                         detail_copy=dict(detail=True), geometry=dict(thickness_mm=180))[difference]
                _, meta, _, ids, images = self.complete(replace(self.draw, middle=site.Panel(**b)))
                self.assertEqual(images[A], images[B])
                self.assertEqual(ids[A], ids[C])
                assets = meta["assets"]
                field = dict(collision="collision", game_identity="tags", detail_copy="triangles",
                             geometry="bounds")[difference]
                self.assertNotEqual(assets[ids[A]][field], assets[ids[B]][field])
                counts.append(len(set(ids.values())))
                merged.append(ids[A] == ids[B])
        self.assertEqual(counts, row["expected"]["distinct_assets"])
        self.assertEqual(merged, row["expected"]["merge_AB"])

    def test_assignment_drift(self):
        row = ROWS["assignment_drift"]
        i, e = row["input"], row["expected"]
        draw = replace(self.draw, rays=(tuple(i["directions"][0]), (0, 0, 1)))
        real = site.write_scene
        calls = []

        def sink(path, *args, **kwargs):
            calls.append(path)
            real(path, *args, **kwargs)
            if len(calls) == 2:
                pack = path / "pack.toml"
                key = tomllib.loads((path / "world.toml").read_text(encoding="utf-8"))["instance"][A]["asset"]
                text = pack.read_text(encoding="utf-8").replace(f"[asset.{key}]\n", f"[asset.{key}]\nsink = 0.02\n")
                pack.write_text(text)

        with patch.object(site, "write_scene", sink):
            result = self.build(draw)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.report["issues"][A], "assignment_drift")
        for side, key in (("source", "before"), ("candidate", "after")):
            facts = result.report[side][A]
            self.assertEqual(facts["gap_mm"], e["gap_"+key+"_mm"])
            self.assertEqual(facts["open"], e["open_"+key])
        self.partial(result, e)

    def test_stale_history_on_same_world(self):
        # A material job for the old history can produce a valid world and a valid GLB.
        old = self.complete(self.draw)[0]
        prepare = site.prepare

        def stale(drawing, *args):
            prepare(self.draw, *args)

        with patch.object(site, "prepare", stale):
            result = self.build(replace(self.draw, stains=(True, False, True)))
        self.assertEqual(old.report["source_build"], result.report["source_build"])
        self.assertEqual(result.report["issues"], {B: "changed_inputs"})
        self.assertEqual(result.report["held"], [B+".model", "combined_scene"])
        self.assertEqual(site.delivery.selected(self.dest).path, old.path)
        self.assertEqual(set(result.report["assignments"]), {A, C})

    def test_missing_candidate_image_leaves_other_outputs(self):
        real = site.write_scene

        def missing(folder, *args):
            real(folder, *args)
            if folder.name == "candidate":
                (folder / "models/exposed.glb").unlink()

        with patch.object(site, "write_scene", missing):
            result = self.build(replace(self.draw, dx=(500, -500)))
        self.assertEqual(result.report["issues"], {A: "missing_binding"})
        self.assertEqual(set(result.report["assignments"]), {B, C})
        self.partial(result, {"held": ["A.model", "combined_scene"]})

    def test_candidate_recheck(self):
        row = ROWS["candidate_recheck"]
        draw = replace(self.draw, dx=tuple(row["input"]["cover_dx_mm"]))
        old = self.complete(self.draw)[0]
        real = site.write_scene
        for change, release, blame in zip(row["input"]["fault"], row["expected"]["release_scene"],
                                          row["expected"]["report_placement"], strict=True):
            with self.subTest(change=change):
                calls = []

                def damage(path, *args, **kwargs):
                    calls.append(path)
                    real(path, *args, **kwargs)
                    if len(calls) == 1:
                        return
                    file = path / "world.toml"
                    text = file.read_text(encoding="utf-8")
                    if change == "kept_old_binding_A":
                        file.write_text(text.replace('asset = "exposed"', 'asset = "panel"'))
                    elif change == "changed_image_A":
                        # Keep the same model and file name, bind the wrong finish.
                        (path / "models/exposed.glb").write_bytes((path / "models/panel.glb").read_bytes())
                    else:
                        name = "west_cap" if change == "moved_cover_A" else C
                        first, rest = text.split(f"[instance.{name}]\n")
                        x = rest.split("at = [")[1].split(",")[0]
                        file.write_text(first+f"[instance.{name}]\n"+rest.replace(
                            f"at = [{x},", f"at = [{float(x)+.01},", 1))

                with patch.object(site, "write_scene", damage):
                    result = self.build(draw)
                self.assertEqual((result.path / "build").exists(), release)
                self.assertEqual(list(result.report["issues"]), [NAMES[blame]])
                self.assertTrue(result.report["candidate_build"])
                self.assertEqual(site.delivery.selected(self.dest).path, old.path)
