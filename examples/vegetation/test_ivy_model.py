"""Conformance for standalone ivy baking without example imports."""

import tempfile
import unittest
from pathlib import Path

from vegetation.appearance.ivy import ivy_model
from vegetation.growth import Face
from vegetation.growth.climbing import cling


class IvyModel(unittest.TestCase):
    def test_game_mesh(self):
        faces = [
            Face("front", (-1, 0, 0), (1, 0, 0), (0, 0, 1), (1, 2)),
            Face("side", (0, 0, 0), (0, 1, 0), (0, 0, 1), (0.4, 2)),
        ]

        def grow(name, supports):
            return cling(
                name,
                supports,
                ("front", (0.8, 0.03)),
                profile="ivy",
                seed=3,
                length=1.6,
                guide=(0.5, 0, 1),
            )

        plant = grow("a", faces)

        def model(p, **options):
            return ivy_model(p, seed=3, leaf_finish="atlas", **options)

        mesh, counts = model(plant)
        self.assertGreater(sum(counts.values()), 0)
        self.assertEqual(len(mesh.streams), 2)
        self.assertEqual(len(mesh.uvs), 1)
        self.assertEqual(len(next(iter(mesh.uvs.values()))), 48 * sum(counts.values()))
        self.assertFalse(mesh.materials)
        lobes, same = model(plant, blade_scale=0.84, blade_width=0.83, lobed=True)
        self.assertEqual(counts, same)
        self.assertEqual(mesh.streams["ivy", False], lobes.streams["ivy", False])
        self.assertEqual(len(next(iter(lobes.uvs.values()))), 60 * sum(counts.values()))
        self.assertEqual(len(list(lobes.output_streams())), 2)
        full, _ = model(
            plant, detail="full", blade_scale=0.84, blade_width=0.83, lobed=True
        )

        def blade_vertices(source):
            positions = next(
                xyz
                for _, _, xyz, _, _, uv, _ in source.output_streams()
                if uv is not None
            )
            return set(zip(*[iter(positions)] * 3, strict=True))

        self.assertLess(blade_vertices(lobes), blade_vertices(full))
        # Compare the basal tip and adjacent cut on both windings, in local UVs.
        uv = next(iter(lobes.uvs.values()))
        for i in range(0, len(uv), 30):
            span = {
                round((0.88 - (v * 2 % 1)) / 0.86, 2): abs(u * 2 % 1 - 0.5)
                for u, v in zip(uv[i : i + 30 : 2], uv[i + 1 : i + 30 : 2], strict=True)
            }
            self.assertGreater(span[0.02], span[0.14])
        for kwargs in ({"blade_scale": 0}, {"blade_width": float("nan")}):
            with self.assertRaises(ValueError):
                model(plant, **kwargs)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ivy.glb"
            mesh.write(path)
            expected = path.read_bytes()
            model(grow("a", faces[::-1]))[0].write(path)
            self.assertEqual(expected, path.read_bytes())
        self.assertLess(
            sum(model(plant, density=0.4)[1].values()), sum(counts.values())
        )
        self.assertEqual(len(model([plant, grow("b", faces)])[0].streams), 2)
        with self.assertRaises(ValueError):
            model([plant, plant])
        with self.assertRaises(ValueError):
            model(plant, density=0)
