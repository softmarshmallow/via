"""Preserve a local replacement while rebuilding a road twin as a scrambler."""

from importlib.util import find_spec

import changes
import compare
from test_gallery import DrawingCase


class Oriole(DrawingCase):
    def check_gold_strips(self, folder, receipt):
        import numpy as np

        level = receipt["level"]
        model = (folder / f"{level}.glb").read_bytes()
        doc, start = changes.verify(model, receipt)

        def triples(index):
            entry = doc["accessors"][index]
            view = doc["bufferViews"][entry["bufferView"]]
            dtype = {5126: "<f4", 5123: "<u2", 5125: "<u4"}[entry["componentType"]]
            offset = start + view["byteOffset"]
            raw = memoryview(model)[offset : offset + view["byteLength"]]
            return np.frombuffer(raw, dtype).reshape(-1, 3)

        # These smooth strips folded against their shading at the short tank's shoulder.
        for name in ("tank.-1.rule", "tank.1.rule"):
            with self.subTest(level=level, strip=name):
                if level == "far":
                    self.assertNotIn(name, receipt["triangles"])
                    continue
                span = receipt["triangles"][name]
                mesh = doc["meshes"][span["mesh"]]["primitives"][0]
                first = span["first"]
                faces = triples(mesh["indices"])[first : first + span["count"]]
                a, b, c = triples(mesh["attributes"]["POSITION"])[faces].astype(float).transpose(1, 0, 2)
                normals = triples(mesh["attributes"]["NORMAL"])[faces].mean(axis=1, dtype=float)
                alignment = (np.cross(b - a, c - a) * normals).sum(axis=1)
                self.assertGreater(alignment.min(), 0, f"Refit the strip at triangle {alignment.argmin()}")

    def test_rebuild(self):
        base = self.draw("racer", "road")
        long = self.draw("racer", "long", "--edit")
        pocket = self.draw("racer", "bag", "--custom")
        spread = self.draw("racer", "apart", "--explode")
        bare = self.draw("racer", "bare", "--swap")
        dirt = self.draw("racer", "trail", "--custom", "--swap", "--edit")
        self.draw("racer", "low", "--misfit", rejection="front guard gap -4.00 mm")
        self.draw("racer", "low-lamp", "--swap", "--low-lamp", rejection="front.guard crosses lamp.")
        self.unchanged(base, self.draw("racer", "restore"))
        for folder in (base, long, pocket, bare, dirt):
            marks = compare.check(folder / "pack.toml", ["front", "rear", "crank", "saddle", "guard", "lamp"])
            self.assertEqual(marks["front"], (-810, 0, 350) if folder in (bare, dirt) else (-690, 0, 310))
            self.assertEqual(marks["guard"][2], 748 if folder in (bare, dirt) else 644)
        for level in ("close", "play", "far"):
            a, b, c, d = [changes.load(folder, level) for folder in (base, long, pocket, dirt)]
            apart = changes.load(spread, level)
            self.assertFalse(apart["mounts"])
            moves = changes.compare(a, apart)["parts"]
            self.assertIn("tank.shell", moves)
            self.assertTrue(all(set(change) == {"moved_mm"} for change in moves.values()))
            protected = [k for k in a["parts"] if k.startswith(("frame.", "motor."))]
            self.assertIn("motor.crank", protected)
            reach = changes.compare(a, b, protected=protected)
            self.assertTrue(reach["parts"]["tank.shell"]["reshaped"])
            self.assertTrue(reach["parts"]["tank.1.flash"]["reshaped"])
            self.assertTrue(reach["parts"]["saddle.pad"]["reshaped"])
            self.assertTrue(all(k.startswith(("tank.", "saddle.")) for k in reach["parts"]))
            self.assertEqual(reach["mounts"]["saddle"], {"moved_mm": [-120, 0, 0]})
            local = changes.compare(a, c)
            self.assertTrue(local["parts"]["side.1.roundel"]["removed"])
            self.assertTrue(local["parts"]["side.1.wallet"]["added"])
            self.assertTrue(all(k.startswith("side.1.") for k in local["parts"]))
            self.assertFalse(local["mounts"])
            protected.extend(k for k in c["parts"] if k.startswith("side."))
            self.assertIn("side.1.wallet", protected)
            # The same wallet and the opposite number plate must survive the conversion.
            trail = changes.compare(c, d, protected=protected)
            short = changes.load(bare, level)
            if find_spec("numpy"):
                self.check_gold_strips(bare, short)
            scrambler = changes.compare(short, d)
            self.assertTrue(all(k.startswith(("tank.", "saddle.", "side.1.")) for k in scrambler["parts"]))
            self.assertEqual(trail["mounts"]["front"], {"moved_mm": [120, 40, 0]})
            self.assertTrue(trail["parts"]["lamp.cowl"]["removed"])
            self.assertTrue(trail["parts"]["pipe.shield"]["added"])
