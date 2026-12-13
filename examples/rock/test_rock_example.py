"""Contract checks for the rock example's detached shapes and role binding."""

from collections import Counter
import json
from pathlib import Path
import shutil
import struct
import tempfile
import unittest

from engines.gltf.export import Gltf, read_gltf

from build import BREAKS, DIP, _add_talus, binding, ground, survey
from clasts import ROLES, place_talus, stone
from compose import _ground as ravine_ground, _make_surfaces
from pack import pick_overrides

HERE = Path(__file__).resolve().parent


class ExampleRockTest(unittest.TestCase):
    def test_clasts_are_seeded_watertight_meshes_with_bedding(self):
        for role in ROLES:
            mesh = stone(role, 3, dip_permille=DIP, breaks_permille=BREAKS)
            self.assertEqual(mesh, stone(role, 3, dip_permille=DIP, breaks_permille=BREAKS))
            self.assertNotEqual(mesh, stone(role, 5, dip_permille=DIP, breaks_permille=BREAKS))
            self.assertEqual(min(z for _, _, z in mesh.vertices_mm), 0)
            self.assertEqual({face.layer for face in mesh.faces}, set(range(len(BREAKS) + 1)))
            incidence = Counter(tuple(sorted((a, b))) for face in mesh.faces
                                for a, b in zip(face.indices, (*face.indices[1:], face.indices[0])))
            self.assertEqual(set(incidence.values()), {2})
            self.assertTrue(any(face.bedding == 1000 for face in mesh.faces))
            for face in mesh.faces:
                self.assertEqual(len(set(face.indices)), 3)

    def test_talus_budgets_orientation_and_ground(self):
        (plan,) = survey(23)
        local = place_talus(plan, ground, seed=23, boulders=32, fragments=500)
        more = place_talus(plan, ground, seed=23, boulders=84, fragments=2000)
        global_ = place_talus(plan, ground, seed=23, boulders=32, fragments=500,
                              orientation="global")
        old, new = ({row.id: row for row in rows} for rows in (local, more))
        self.assertEqual(len(more), 2084)
        self.assertEqual(old, {name: new[name] for name in old})
        self.assertEqual(len(old), len(local))
        self.assertTrue(any(a.face_md != b.face_md for a, b in zip(local, global_)))
        for a, b in zip(local, global_):
            self.assertEqual((a.id, a.xyz_mm, a.size_mm, a.variant),
                             (b.id, b.xyz_mm, b.size_mm, b.variant))
            if a.role == "fragment":
                self.assertEqual(a, b)
            self.assertLess(a.xyz_mm[-1], min(a.probe_ground_mm))
        with self.assertRaisesRegex(ValueError, "ground sample"):
            place_talus(plan, lambda points: [None] * len(points), seed=23,
                        boulders=1, fragments=0)

    def test_finite_endcaps_are_authored_separately(self):
        (connected,) = survey(23)
        finite = survey(23, finite=True)
        self.assertEqual(len(finite), 3)
        self.assertLess(sum(len(plan.sections) for plan in finite), len(connected.sections))
        for a, b in zip(finite, finite[1:]):
            self.assertLess(max(x for x, _ in a.footprint_mm), min(x for x, _ in b.footprint_mm))
        self.assertTrue(all(plan.contact.passed for plan in (*finite, connected)))

    def test_real_pack_replaces_one_role_at_same_placements(self):
        (plan,) = survey(23)
        rows = place_talus(plan, ground, seed=23, boulders=3, fragments=4)
        fallback = pick_overrides(None)
        supplied = pick_overrides(HERE / "override.toml")
        self.assertIsNone(binding(rows[0], fallback))
        self.assertEqual(binding(rows[0], supplied).id, "starter_weathered_boulder")
        self.assertTrue(all(binding(row, supplied) is None for row in rows if row.role == "fragment"))
        with tempfile.TemporaryDirectory() as tmp:
            scenes = []
            for i, (choice, style) in enumerate(((fallback, "natural"), (supplied, "natural"),
                                                  (fallback, "illustrated"))):
                g = Gltf()
                _add_talus(g, rows, choice, 23, style)
                path = Path(tmp) / f"talus{i}.glb"
                g.write(path)
                doc, _ = read_gltf(path)
                scenes.append(doc)
            base, swap, styled = (scene["nodes"][1:] for scene in scenes)
            self.assertEqual(base, styled)
            self.assertNotEqual(scenes[0]["bufferViews"], [])  # validate populated scene mesh
            self.assertIn("images", scenes[1])
            self.assertNotIn("images", scenes[0])
            for initial, replacement in zip(base, swap):
                for key in ("name", "translation"):
                    self.assertEqual(initial[key], replacement[key])
                for key in ("size_mm", "role", "section"):
                    self.assertEqual(initial["extras"][key], replacement["extras"][key])
                if initial["extras"]["role"] == "boulder":
                    self.assertNotEqual(initial["extras"]["binding"], replacement["extras"]["binding"])
                else:
                    for key in ("rotation", "scale", "extras"):
                        self.assertEqual(initial[key], replacement[key])

    def test_ravine_composes_five_exposed_rock_shells_and_grounded_stones(self):
        surfaces, talus = _make_surfaces(23)
        self.assertEqual(len(surfaces), 5)
        self.assertEqual(len({name for name, _ in surfaces}), 5)
        self.assertEqual(len({row.id for row in talus}), len(talus))
        self.assertGreater(len(talus), 650)
        centres = ravine_ground(tuple(row.xyz_mm[:2] for row in talus))
        self.assertTrue(all(row.xyz_mm[2] < ground for row, ground in zip(talus, centres)))
        self.assertTrue(all(shell.passed and shell.vertex_strata for _, shell in surfaces))

    def test_east_shelves_change_only_the_selected_exposure(self):
        ordinary, _ = _make_surfaces(23, bedding_continuity=750, lower_beds=True)
        shelved, _ = _make_surfaces(23, bedding_continuity=750, lower_beds=True, east_shelves=True)
        for (name, previous), (_, current) in zip(ordinary, shelved):
            if name == "east_crown":
                self.assertNotEqual(previous.vertices, current.vertices)
                self.assertLess(min(y for _, y, _ in current.vertices),
                                min(y for _, y, _ in previous.vertices))
                self.assertEqual(tuple(section.origin_mm for section in current.sections),
                                 tuple(section.origin_mm for section in previous.sections))
            else:
                self.assertEqual(previous, current)

    def test_incompatible_pack_cannot_change_a_role_size_envelope(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "oversized.toml"
            starter = HERE.parent.parent / "lib" / "packs" / "starter"
            shutil.copyfile(starter / "rock_a.glb", Path(tmp) / "rock.glb")
            path.write_text(
                '[taxon."rock/fragment"]\n[asset.oversized]\nfile = "rock.glb"\n'
                'taxon = "rock/fragment"\nscale = 4\n', encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "outside the fragment fit envelope"):
                pick_overrides(path)

    def test_glb_external_files_are_refused_even_if_they_are_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "positions.bin").write_bytes(bytes(12))
            doc = json.dumps({"buffers": [{"uri": "positions.bin", "byteLength": 12}]}).encode()
            doc += b" " * (-len(doc) % 4)
            header = struct.pack("<4s4I", b"glTF", 2, 28 + len(doc), len(doc), 0x4E4F534A)
            (root / "external.glb").write_bytes(header + doc + struct.pack("<2I", 0, 0x004E4942))
            path = root / "pack.toml"
            path.write_text(
                '[taxon."rock/boulder"]\n[asset.external]\nfile = "external.glb"\n'
                'taxon = "rock/boulder"\n', encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "embed every buffer and texture"):
                pick_overrides(path)


if __name__ == "__main__":
    unittest.main()
