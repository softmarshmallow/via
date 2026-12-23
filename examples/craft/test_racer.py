"""Preserve a local replacement while rebuilding a road twin as a scrambler."""

import changes
import compare
from test_gallery import DrawingCase


class Oriole(DrawingCase):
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
            scrambler = changes.compare(changes.load(bare, level), d)
            self.assertTrue(all(k.startswith(("tank.", "saddle.", "side.1.")) for k in scrambler["parts"]))
            self.assertEqual(trail["mounts"]["front"], {"moved_mm": [120, 40, 0]})
            self.assertTrue(trail["parts"]["lamp.cowl"]["removed"])
            self.assertTrue(trail["parts"]["pipe.shield"]["added"])
