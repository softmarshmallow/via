"""Trade tenants, insert one bay and move from a corner to a straight row."""

import changes
import compare
from test_gallery import DrawingCase


class Storefront(DrawingCase):
    def test_frontage(self):
        base = self.draw("storefront", "corner")
        wider = self.draw("storefront", "wider", "--edit")
        tenant = self.draw("storefront", "stationer", "--swap")
        row = self.draw("storefront", "row", "--inline")
        folded = self.draw("storefront", "folded", "--fold")
        for folder in [base, wider, tenant, row, folded]:
            sockets = ["entry", "till", "west", "east", "lane", "court"]
            if folder == wider:
                sockets.append("middle")
            points = compare.check(folder / "pack.toml", sockets)
            self.assertEqual(points["entry"], (0, 0, 0))

        for level in ["close", "play", "far"]:
            a, b, c, d = (changes.load(folder, level) for folder in [base, wider, tenant, row])
            fixed = [k for k in a["parts"] if k.startswith(("entry.", "east.", "lane.", "court."))]
            front = changes.compare(a, b, protected=fixed)
            self.assertEqual(set(front["mounts"]), {"middle", "west"})
            self.assertEqual(front["parts"]["middle.glass"], {"added": True})
            self.assertEqual(set(front["parts"]["west.glass"]), {"moved_mm"})
            shop = changes.compare(a, c, protected=[k for k in a["parts"] if ".tenant." not in k])
            self.assertFalse(shop["mounts"])
            self.assertTrue(shop["parts"]["east.tenant.tray"]["refinished"])
            self.assertTrue(shop["parts"]["west.tenant.logo1"]["reshaped"])
            shade = changes.compare(a, changes.load(folded, level))
            self.assertFalse(shade["mounts"])
            self.assertTrue(shade["parts"]["court.tenant.shade.strip0"]["reshaped"])
            self.assertTrue(all(".tenant.shade." in k for k in shade["parts"]))
            straight = changes.compare(a, d)
            self.assertEqual(set(straight["parts"]["west.glass"]), {"rotated", "moved_mm"})
        self.draw("storefront", "lift", "--edit", "--lift", rejection="west.tenant.tray gap 22")
        self.draw("storefront", "blocked", "--block", rejection="entry.shelf reaches")
        self.unchanged(base, self.draw("storefront", "restore"))
