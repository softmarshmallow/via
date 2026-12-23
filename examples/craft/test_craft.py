"""Run with VIA_BIN pointing at via. Set BLENDER for the optional mill replay."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import carrier
import changes
import compare

HERE = Path(__file__).resolve().parent
VIA = os.environ.get("VIA_BIN", "via")


class Mounts(unittest.TestCase):
    def test_parent_lift_and_undo(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            carrier.write(path)
            pack = path / "pack.toml"
            self.assertEqual(compare.check(pack, ["grip"]), {"grip": (0, 0, 206)})
            subprocess.run([VIA, "pack", "accept", pack], check=True)
            play = path / "play.glb"
            original = play.read_bytes()
            carrier.write(path, lift=30)
            lifted = compare.measure(path, "play.glb", ["grip"])
            self.assertEqual(lifted["grip"], (0, 0, 236))
            with self.assertRaisesRegex(ValueError, r"play.glb.*grip.*rise.*[+]30 mm"):
                compare.check(pack, ["grip"])
            diagnostics = path / "changes.json"
            subprocess.run([VIA, "pack", "check", pack, "--diagnostics", diagnostics], check=True)
            codes = [d["code"] for d in json.loads(diagnostics.read_text())["diagnostics"]]
            self.assertCountEqual(codes, ["asset.remodelled", "asset.untextured"])
            carrier.write(path, missing=True)
            with self.assertRaisesRegex(ValueError, r"play.glb.*grip.*unknown"):
                compare.check(pack, ["grip"])
            carrier.write(path)
            self.assertEqual(play.read_bytes(), original)
            compare.check(pack, ["grip"])
            with self.assertRaisesRegex(ValueError, "trim.*unknown"):
                compare.check(pack, ["grip", "trim"])

    def test_empty_contract_and_wrong_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            carrier.write(Path(tmp))
            pack = Path(tmp) / "pack.toml"
            with self.assertRaises(ValueError):
                compare.check(pack, [])
            pack.write_text(pack.read_text().replace("origin", "base_centre"))
            with self.assertRaisesRegex(ValueError, "origin"):
                compare.check(pack, ["grip"])


@unittest.skipUnless(os.environ.get("BLENDER"), "Set BLENDER to run the authoring checks")
class Mill(unittest.TestCase):
    def test_build_edit_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(
                [
                    os.environ["BLENDER"],
                    "-b",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "-P",
                    HERE / "author.py",
                    "--",
                    root,
                    "--verify",
                ],
                check=True,
            )
            for k in ("base", "long", "barrel", "undo"):
                pack = root / k / "pack.toml"
                subprocess.run([VIA, "pack", "check", pack], check=True)
                mounts = compare.check(pack, ["foot", "mouth", "pivot", "socket", "hand"])
                x = -110 if k in ("base", "undo") else -132
                self.assertEqual(
                    mounts,
                    {
                        "foot": (0, 0, 0),
                        "mouth": (0, 0, 200),
                        "pivot": (0, 0, 197),
                        "socket": (x, 0, 201),
                        "hand": (x, 0, 224),
                    },
                )
            for tag in ("close", "play", "far"):
                base, longer, barrel = [changes.load(root / k, tag) for k in ("base", "long", "barrel")]
                self.assertEqual(base["parts"].keys(), longer["parts"].keys())
                diff = changes.compare(base, longer)
                grip = {k for k in base["parts"] if k.startswith("grip.")}
                self.assertEqual(set(diff["parts"]), grip | {"arm"})
                for name in grip:
                    self.assertEqual(diff["parts"][name], {"moved_mm": [22, 0, 0]}, name)
                self.assertTrue(diff["parts"]["arm"]["reshaped"])
                fixed = longer["parts"].keys() - grip
                swap = changes.compare(longer, barrel, protected=fixed)
                self.assertTrue(all(k.startswith("grip.") for k in swap["parts"]))
                self.assertTrue(swap["parts"]["grip.knob"]["reshaped"])
                self.assertTrue(swap["parts"]["grip.knob"]["refinished"])
                self.assertEqual(swap["mounts"], {})
                for ext in (".glb", ".json"):
                    self.assertEqual(
                        (root / "base" / (tag + ext)).read_bytes(),
                        (root / "undo" / (tag + ext)).read_bytes(),
                    )


if __name__ == "__main__":
    unittest.main()
