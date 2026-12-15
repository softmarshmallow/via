"""Independent claims in ENU mm. Keep the references out of the stock list."""

import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "steps")]
from inspect_market import examine
from market import assemble

PARAMS = tomllib.loads((ROOT / "world.toml").read_text())["step"]["market"]["params"]


def scene(**overrides):
    p = dict(PARAMS, **overrides)
    return p, assemble(p, [6000, 1500], [5500, 1800], ((2000, -2000), (6000, 0)))


class Market(unittest.TestCase):
    def test_mouth(self):
        report = examine(*scene(stair=1500))
        self.assertEqual(report["arrival"], [[2000, 2500]])
        self.assertEqual(examine(*scene(stair=1500, mouth=1500))["arrival"], [])
        self.assertEqual(examine(*scene())["arrival"], [])

    def test_shell(self):
        self.assertEqual(scene(scope="direct")[1], scene()[1])
        for choice in ("shop", "upper"):
            p, stock = scene(scope=choice)
            self.assertEqual(examine(p, stock)["missing"], [])
            del stock["shop/floor"]
            self.assertEqual(examine(p, stock)["missing"], ["shop/floor"])
        self.assertFalse(examine(*scene())["missing"])
        self.assertEqual(examine(PARAMS, None)["state"], "unknown")

    def test_sign(self):
        p, stock = scene()
        stock["guest"] = {"bounds": [3400, 500, 2099, 3600, 600, 2400], "mesh": True, "body": False}
        self.assertEqual(examine(p, stock)["apron"], ["guest"])
        stock["guest"]["bounds"][2] = 2100
        self.assertEqual(examine(p, stock)["apron"], [])
        self.assertEqual(examine(p, stock)["strip"], "review")
        for purpose in ("court", "service", "buffer"):
            self.assertEqual(examine(dict(p, strip=purpose), stock)["strip"], purpose)

    def test_pane(self):
        for top, want in ((3999, 0), (4000, 0), (4001, 1000), (4400, 400000)):
            result = examine(*scene(roof=top))
            self.assertEqual(result["covered_mm2"], want)
        self.assertEqual(examine(*scene(roof=4400, pane="cut"))["covered_mm2"], 0)
        self.assertEqual(examine(*scene(roof=4400, pane="blind"))["pane"], "exempt")
        self.assertEqual(examine(*scene(roof=4400, pane="observe"))["pane"], "review")
        self.assertEqual(examine(*scene(roof=4400, pane="north"))["pane"], "unknown")

    def test_continuation(self):
        for mode in ("rail", "wall", "west", "none", "mesh", "body"):
            gaps = examine(*scene(edge=mode))["gaps"]
            both = [[0, 1000], [2000, 6000]]
            east = [[2000, 6000]]
            self.assertEqual(
                gaps["hand"],
                both if mode in ("none", "body") else east if mode in ("west", "wall") else [],
            )
            self.assertEqual(
                gaps["body"], both if mode in ("none", "mesh") else east if mode == "west" else []
            )
            self.assertEqual(
                gaps["visible"],
                both if mode in ("none", "body") else east if mode == "west" else [],
            )
        self.assertEqual(examine(*scene(edge="wall", hand_end=True))["gaps"]["hand"], [])

    def test_absent(self):
        for height, want in ((3000, []), (2999, [[2000, 6000]]), (0, [[2000, 6000]])):
            result = examine(*scene(edge="west", adjacent=height))
            self.assertEqual(result["gaps"]["body"], want)
        p, stock = scene(edge="west", adjacent=3000)
        stock["quay"]["bounds"][0] = 3000
        self.assertEqual(examine(p, stock)["gaps"]["body"], [[2000, 3000]])

    def test_different_host(self):
        # Independently bound south rim on a detached landing. Lower ramp beneath.
        stock = {
            "gallery": {"bounds": [0, 0, 2750, 7500, 1800, 3000], "body": True, "mesh": True},
            "landing": {"bounds": [2000, -1500, 2900, 5500, 0, 3000], "body": True, "mesh": True},
            "ramp": {"bounds": [5500, -1500, 1300, 7500, 0, 1500], "body": True, "mesh": True},
            "kerb": {"bounds": [5500, -90, 3000, 7490, 0, 4200], "body": True, "mesh": True},
            "coping": {"bounds": [0, -70, 3000, 1000, 0, 4300], "body": True, "mesh": True},
        }
        from inspect_market import rim

        result = rim(PARAMS, stock)
        self.assertEqual(result["joined"], [[2000, 5500]])
        self.assertEqual(result["gaps"]["body"], [[7490, 7500]])
        self.assertEqual(result["gaps"]["hand"], [[0, 1000], [5500, 7500]])

    def test_each_lip(self):
        p, stock = scene()
        stock["west/top"]["bounds"][3] -= 1
        stock["east/top"]["bounds"][0] += 1
        self.assertEqual(examine(p, stock)["gaps"]["hand"], [[999, 1000], [2000, 2001]])
        stock["west/top"]["bounds"][3] += 1
        self.assertEqual(examine(p, stock)["gaps"]["hand"], [[2000, 2001]])

    def test_observation_and_missing_data(self):
        p, stock = scene(edge="none")
        hint = examine(dict(p, protection=False), stock)
        self.assertEqual(hint["edge"], "review")
        self.assertEqual(hint["state"], "clear")
        self.assertEqual(hint["gaps"]["body"], [[0, 1000], [2000, 6000]])
        self.assertEqual(examine(p, {"gallery": {}})["state"], "unknown")
        p, stock = scene()
        stock["east/top"]["grip"] = False
        self.assertEqual(examine(p, stock)["gaps"]["hand"], [[2000, 6000]])
        p, stock = scene()
        del stock["tower/pane"]
        self.assertEqual(examine(p, stock)["state"], "unknown")

    def test_native_inventory_has_to_be_complete(self):
        from trial import verify_inventory

        with self.assertRaisesRegex(ValueError, "missing"):
            verify_inventory({"base": "a", "undo": "b"}, {"base": {}})

    def test_aperture_is_independent_of_stock(self):
        p, stock = scene()
        stock["tower/pane"]["bounds"][0] += 300
        self.assertEqual(examine(p, stock)["pane"], "failed")
        self.assertEqual(examine(*scene(roof=4400))["exposed_mm2"], 800000)

    def test_only_declared_ends_may_differ(self):
        p, stock = scene()
        stock["stair/15"]["bounds"][0] += 100
        self.assertIn("stair/15 → gallery", examine(p, stock)["missing"])
        p, stock = scene()
        stock["outsider"] = {
            "bounds": [1000, -100, 3000, 1100, 100, 3500],
            "mesh": True,
            "body": False,
        }
        self.assertEqual(examine(p, stock)["arrival"], [[1000, 1100]])

    def test_wrong_kit(self):
        with self.assertRaisesRegex(ValueError, "edge"):
            scene(edge="misspelled")

    def test_undo(self):
        p, stock = scene()
        original = examine(p, stock)
        self.assertEqual(original["state"], "clear")
        self.assertEqual(examine(*scene(edge="none"))["state"], "failed")
        self.assertEqual(examine(*scene()), original)


if __name__ == "__main__":
    unittest.main()
