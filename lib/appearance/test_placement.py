"""Placement §6. A model's own axes and scale apply exactly once."""

from pathlib import Path
import tomllib
import unittest

if not __package__:
    __package__ = "lib.appearance"

from . import placement as p


ROWS = tomllib.loads((Path(__file__).resolve().parents[2] /
                      "spec/vectors/appearance/placement.toml").read_text(encoding="utf-8"))["vector"]


class Placement(unittest.TestCase):
    def test_second_drawing_two_plaques(self):
        # Shared colour alone would accidentally merge two distinct interaction targets.
        plain = p.Binding((b"one",), "door sign", "none")
        switch = p.Binding((b"one",), "switch", "none")
        far = p.Binding((b"one", b"far"), "door sign", "none")
        offers = {"north": ("sign", plain), "south": ("spare", plain), "east": ("key", switch),
                  "far": ("overview", far)}
        self.assertEqual(len({binding.models[0] for _, binding in offers.values()}), 1)
        self.assertEqual(len({asset for asset, _ in offers.values()}), 4)
        self.assertEqual(p.share(offers), dict(north="sign", south="sign", east="key", far="overview"))
        with self.assertRaises(ValueError):
            p.share(dict(offers, west=("sign", switch)))
        with self.assertRaises(ValueError):
            p.Binding((), "switch", "box")

    def test_reordered_and_untouched_names(self):
        # An unrequested label moved even though the two requested rows still agree.
        same = p.Pose(xy_mm=(0, 0), z_m=0, face_mdeg=0, scale=1)
        moved = p.Pose(xy_mm=(0, 10), z_m=0, face_mdeg=0, scale=1)
        plaque = p.Instance("sign", same, 1, "wood", ("one",))
        other = p.Instance("sign", moved, 1, "wood", ("one",))
        before = {"hall#north": plaque, "hall#south": plaque}
        after = {"hall#south": other, "hall#north": plaque}
        # Checking only the requested northern plaque misses the moved neighbour.
        self.assertEqual(after["hall#north"], before["hall#north"])
        self.assertEqual(p.differences(before, after), {"hall#south": "placement_changed"})
        self.assertEqual(p.differences(before, {"hall#south": plaque}), {"hall#north": "missing_instance"})

    def test_instance_transform(self):
        row = ROWS["instance_transform"]
        given, expected = row["input"], row["expected"]
        pose = p.Pose(**given["instance"])
        asset = p.asset_mm(given["model_point_m"], given["to_asset"])
        self.assertEqual(list(asset), expected["asset_mm"])
        self.assertEqual(list(pose.world_mm(asset)), expected["world_mm"])

    def test_translation_and_clockwise_turn(self):
        asset = p.asset_mm([.1, .2, .3], [-1, 0, 0, .3, 0, 0, 1, -.1, 0, 1, 0, .25])
        self.assertEqual(asset, (200, 200, 450))
        pose = p.Pose(xy_mm=(10, 4), z_m=-.02, face_mdeg=45000, scale=.5)
        east, north, up = pose.world_mm(asset)
        self.assertAlmostEqual(east, 151.42135623731)
        self.assertAlmostEqual(north, 4)
        self.assertEqual(up, 205)

    def test_invalid_pose(self):
        for bad in (0, -1, True, float("nan")):
            with self.subTest(scale=bad), self.assertRaises(ValueError):
                p.Pose(xy_mm=(0, 0), z_m=0, face_mdeg=0, scale=bad)
        with self.assertRaises(ValueError):
            p.asset_mm([1, 2, 3], [0]*11)
