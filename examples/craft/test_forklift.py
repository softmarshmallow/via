"""Test independently authored load and carriage, including a blocked transfer."""

import changes
import compare
from test_gallery import DrawingCase


class Marlin(DrawingCase):
    def test_refit(self):
        base = self.draw("forklift", "base")
        wide = self.draw("forklift", "wide", "--edit")
        head = self.draw("forklift", "head", "--swap")
        self.draw("forklift", "blocked", "--jam", rejection="load.brace")
        self.unchanged(base, self.draw("forklift", "undo"))
        for folder in (base, wide, head):
            compare.check(folder / "pack.toml", ["heel", "cargo", "axle"])
        for level in ("close", "play", "far"):
            before = changes.load(base, level)
            fixed = [k for k in before["parts"] if not k.startswith("head.")]
            spacing = changes.compare(before, changes.load(wide, level), protected=fixed)
            self.assertEqual(spacing["parts"]["head.right.blade"], {"moved_mm": [0, 0, 75]})
            self.assertFalse(spacing["mounts"])
            replaced = changes.compare(before, changes.load(head, level), protected=fixed)
            self.assertTrue(replaced["parts"]["head.right.blade"]["reshaped"])
            self.assertTrue(replaced["parts"]["head.slider"]["added"])

    def test_transfer(self):
        for name in ("carriage", "pallet", "rack"):
            self.draw("forklift", name, "--part", name)
        for pose in ("approach", "insert", "seat", "lift", "place", "deposit", "withdraw"):
            self.draw("forklift", pose, "--pose", pose)
        self.draw("forklift", "steel", "--edit", "--swap", "--steel", "--drums")
        for level in ("close", "play", "far"):
            seated = changes.load(self.root / "seat", level)
            lifting = changes.compare(seated, changes.load(self.root / "lift", level))
            for key in seated["parts"]:
                if key.startswith(("load.", "head.")):
                    self.assertEqual(lifting["parts"][key], {"moved_mm": [0, 370, 0]})
            shelf = changes.load(self.root / "deposit", level)
            deposited = shelf["parts"]
            left = [k for k in deposited if k.startswith(("load.", "rack."))]
            away = changes.compare(shelf, changes.load(self.root / "withdraw", level), protected=left)
            self.assertEqual(away["mounts"]["heel"], {"moved_mm": [-1100, -18, 0]})
            self.assertNotIn("cargo", away["mounts"])
            for module, prefix in (("carriage", "head."), ("pallet", "load."), ("rack", "rack.")):
                loose = changes.load(self.root / module, level)["parts"]
                self.assertEqual(loose.keys(), {k for k in deposited if k.startswith(prefix)})
                for key, part in loose.items():
                    for fact in ("shape", "shading", "finish", "material"):
                        self.assertEqual(part[fact], deposited[key][fact], key)

    def test_independent_skid(self):
        import os
        import subprocess

        from test_gallery import HERE

        head = self.draw("forklift", "attachment", "--swap", "--edit", "--part", "carriage")
        command = [
            os.environ["BLENDER"],
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "-P",
            HERE / "forklift.py",
            "--",
            head,
            "--check-load",
        ]
        for name, flags in [("bad", ["--jam"]), ("good", ["--steel", "--drums"])]:
            load = self.draw("forklift", name, "--part", "pallet", *flags)
            result = subprocess.run(
                command + [load], check=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
            )
            if flags == ["--jam"]:
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("load.brace", result.stdout)
                self.assertIn("seated brace clearance 6.00 mm", result.stdout)
                self.assertIn("entry at -", result.stdout)
            else:
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertEqual(result.stdout.count("23 entry poses clear"), 3)
        self.draw("forklift", "drop", "--pose", "deposit", "--drop", rejection="rack.beam1")

    def test_unseen_brace(self):
        from forklift import transfer

        with self.assertRaisesRegex(ValueError, "unknown.*load.brace"):
            transfer({}, {}, "close")

    def test_first_obstruction(self):
        right = "entry at -750 mm. head.right.blade crosses load.brace"
        left = "entry at -350 mm. head.left.blade crosses load.stop"
        self.draw("forklift", "late", "--stop", rejection=left)
        self.draw("forklift", "early", "--jam", rejection=right)
        self.draw("forklift", "both", "--stop", "--jam", rejection=right)
