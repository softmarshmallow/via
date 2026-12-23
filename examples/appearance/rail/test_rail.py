"""Combined edits on the installed wheel. Run from here with python -m unittest."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from rail import Drawing, build


class MountedRail(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(redirect_stdout(StringIO()))

    def test_fitting_moves_with_one_piece(self):
        faces = []
        for name, changes, position, axis in [
            ("cut", {}, [.130, .022, 0], [1, 0, 0]),
            ("turn", dict(turn=True), [.130, .027, 0], [0, 1, 0]),
            ("join", dict(join=True), [.127, .022, 0], [1, 0, 0]),
        ]:
            folder = self.root/name
            build(folder, Drawing(saw=(100, 103), fitting=130, top="#973F2D",
                                  former_seat=211, strip=3, **changes))
            nodes = json.loads((folder/"rail.gltf").read_bytes())["nodes"]
            plate, = [n for n in nodes if n["name"] == "Brass fitting"]
            if "matrix" in plate:
                self.assertEqual(plate["matrix"][:3], axis)
                self.assertEqual(plate["matrix"][12:15], position)
            else:
                self.assertEqual(axis, [1, 0, 0])
                self.assertEqual(plate["translation"], position)
            faces.append((folder/"right-face.png").read_bytes())
        self.assertEqual(len(set(faces)), 1)

    def test_cut_through_or_past_plate(self):
        for cut in ((100, 103), (80, 122)):
            out = self.root/"unsupported"
            with self.assertRaisesRegex(ValueError, "brass fitting"):
                build(out, Drawing(saw=cut, fitting=99))
            self.assertFalse(out.exists())
