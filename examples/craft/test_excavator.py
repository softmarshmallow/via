"""Refit the same stick and check the actual wrist at three distances."""

import changes
import compare
from test_gallery import DrawingCase


class Excavator(DrawingCase):
    def test_attachments(self):
        base = self.draw("excavator", "base")
        long = self.draw("excavator", "long", "--edit")
        grade = self.draw("excavator", "grade", "--swap")
        wide = self.draw("excavator", "wide", "--wide")
        lifted = self.draw("excavator", "lift", "--lift", "10")
        self.draw("excavator", "short", "--edit", "--short", rejection="stick cylinder")
        self.draw("excavator", "miss", "--swap", "--misfit", rejection="wrist gap")
        self.unchanged(base, self.draw("excavator", "undo"))
        from fit import geometry

        for level in ("close", "play", "far"):
            mesh = (base / (level + ".glb")).read_bytes()
            faces = dict(geometry(mesh, changes.load(base, level)))
            for hand in (-1, 1):
                shoes = [v for k, v in faces.items() if k.startswith(f"track.{hand}.")]
                self.assertAlmostEqual(min(q[:, :, 1].min() for q in shoes), 0, places=4)
        marks = ["ring", "root", "wrist"]
        for folder in (base, long, grade, wide, lifted):
            mounts = compare.check(folder / "pack.toml", marks)
            self.assertEqual(mounts["ring"], (0, 0, 1100))
            if folder != lifted:
                self.assertEqual(mounts["wrist"], (-6450 if folder == long else -5670, 0, 1300))
            else:
                self.assertGreater(mounts["wrist"][2], 2000)
        for level in ("close", "play", "far"):
            a = changes.load(base, level)
            fixed = [k for k in a["parts"] if k.startswith(("cab.", "house.", "track."))]
            delta = changes.compare(a, changes.load(long, level), protected=fixed)
            self.assertEqual(delta["parts"]["stick.web"], {"moved_mm": [780, 0, 0]})
            self.assertTrue(delta["parts"]["boom.web"]["reshaped"])
            self.assertEqual(delta["mounts"]["wrist"], {"moved_mm": [780, 0, 0]})
            bucket = changes.compare(a, changes.load(grade, level))
            self.assertFalse(bucket["mounts"])
            self.assertTrue(bucket["parts"]["bucket.edge"]["reshaped"])
            self.assertTrue(all(k.startswith("bucket.") for k in bucket["parts"]))
            raised = changes.compare(a, changes.load(lifted, level), protected=fixed)
            self.assertEqual(set(raised["parts"]["bucket.edge"]), {"moved_mm", "rotated"})
            gauge = changes.compare(a, changes.load(wide, level))
            self.assertFalse(gauge["mounts"])
            self.assertTrue(gauge["parts"])
            self.assertTrue(all(k.startswith("track.") for k in gauge["parts"]))
