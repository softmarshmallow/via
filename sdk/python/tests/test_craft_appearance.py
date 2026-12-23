"""One board drawn with Craft and painted with Appearance, through their public calls.

Neither feature imports the other. These cases hold the conventions a maker relies on
when passing results between them. The guide is docs/sdk-workflow.md.
"""

from dataclasses import replace
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import zlib

import numpy as np

from test_appearance import wheel_layout
import via
from via import craft
from via.craft import _geometry

HEIGHT = 6
SCRATCH = (5.25, 4.25, 0)


def png(pixels):
    """Encode rows of 8-bit RGB. Any codec will do."""
    height, width, _ = pixels.shape

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    rows = b"".join(b"\0" + row.tobytes() for row in pixels)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def painted(piece, encode_png, margin=4):
    """The surviving front, as the guide draws it."""
    width, height = float(piece.stop_mm - piece.start_mm), float(piece.finish.grid.extent_mm[1])
    rows = [[(0, y, 0), (width, y, 0)] for y in (height, 0)]
    front = craft.grid(piece.name, "painted", rows, row_first=True)
    image = piece.image()
    w, h = image.size
    pixels = np.frombuffer(image.rgb, np.uint8).reshape(h, w, 3)
    pixels = np.pad(pixels, ((margin, margin), (margin, margin), (0, 0)), mode="edge")
    front = replace(front, uv=(front.uv * (w, h) + margin) / (w + 2*margin, h + 2*margin))

    def material(name, level, texture):
        return {"name": name, "pbrMetallicRoughness": {"baseColorTexture": texture("front")}}

    return craft.encode([front], {}, material=material, image=lambda key: encode_png(pixels))


def export(piece):
    return painted(piece, png)


def delivered(model, record):
    """Read XY in mm and UV back from the file."""
    scene, start = craft.verify(model, record)
    attributes = scene["meshes"][0]["primitives"][0]["attributes"]

    def read(name):
        accessor = scene["accessors"][attributes[name]]
        offset = start + scene["bufferViews"][accessor["bufferView"]]["byteOffset"]
        size = int(accessor["type"][-1])
        return np.frombuffer(model, "<f4", accessor["count"]*size, offset).reshape(-1, size)

    return read("POSITION")[:, :2] * 1000.0, read("TEXCOORD_0")


class PaintedBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        wheel_layout(cls)
        cls.measure = measure = via.library("appearance.measure")
        paint = via.library("appearance.painted_wood")
        face = measure.Surface(source="rail", revision="blank 24 x 6 mm", domain="front", frame="blank XY")
        grid = paint.Grid((0, 0), (24, HEIGHT), (48, 12))
        # A short scratch near the top left and a bare strip along the bottom.
        scratch, bare = bytearray(48*12), bytes(48*11) + b"\xff"*48
        scratch[3*48 + 9:3*48 + 13] = b"\xff"*4
        cls.board = paint.Piece(paint.PaintedWood(
            surface=face, grid=grid, wood=paint.Image((4, 12), bytes(range(144))),
            top="#2E6F6B", undercoat="#E5C996",
            shallow=paint.Mask(face, grid, bytes(scratch)), deep=paint.Mask(face, grid, bare)))

    def check_placement(self, piece):
        """Every pixel must land on the point where Appearance reads that colour."""
        sheets = []
        xy, uv = delivered(*painted(piece, lambda pixels: sheets.append(pixels) or png(pixels)))
        to_uv = np.linalg.lstsq(np.c_[xy, np.ones(len(xy))], uv, rcond=None)[0]
        sheet, = sheets
        width, height = piece.image().size
        for row in range(height):
            for column in range(width):
                point = ((column + 0.5)/2, HEIGHT - (row + 0.5)/2, 0)
                u, v = np.array((*point[:2], 1)) @ to_uv
                found = sheet[int(v*sheet.shape[0]), int(u*sheet.shape[1])]
                self.assertEqual(found.tobytes(), piece.sample(point).rgb, point)
        # A renderer repeats this image. The margin keeps opposite edges apart.
        for inner, outer in ((sheet[4], sheet[0]), (sheet[-5], sheet[-1]),
                             (sheet[:, 4], sheet[:, 0]), (sheet[:, -5], sheet[:, -1])):
            self.assertEqual(inner.tobytes(), outer.tobytes())

    def test_paint_stays_in_place_through_a_cut(self):
        for piece in (self.board, self.board.trim(17)):
            with self.subTest(length_mm=float(piece.stop_mm)):
                self.check_placement(piece)
                self.assertEqual(piece.sample(SCRATCH).layer, "undercoat")

    def test_new_coat_changes_only_the_finish(self):
        base = export(self.board)
        red = export(replace(self.board, finish=self.board.finish.retint("#973F2D")))
        self.assertEqual(craft.compare(base[1], red[1])["parts"], {"rail": {"refinished": True}})
        short = export(self.board.trim(17))
        # The margin takes a larger share of the shorter picture, so its UVs change too.
        self.assertEqual(craft.compare(base[1], short[1])["parts"],
                         {"rail": {"reshaped": True, "reshaded": True, "refinished": True}})
        self.assertEqual(export(self.board), base)

    def test_one_frame_places_both(self):
        still = craft.Frame(at=(100, 0, 50))
        self.assertEqual(self.measure.RigidFrame(origin_mm=still.at).apply(SCRATCH), still.point(SCRATCH))
        frame = craft.Frame.turn("z", 30, (100, 0, 50))
        pose = self.measure.RigidFrame(frame.rotation, frame.at)
        point = frame.point(SCRATCH)
        self.assertLess(max(abs(float(a) - b) for a, b in zip(pose.apply(SCRATCH), point)), 1e-9)
        self.assertEqual(replace(self.board, placement=pose).sample(pose.apply(SCRATCH)).layer, "undercoat")

    def test_checked_pack_survives_a_damaged_retry(self):
        delivery = via.library("appearance.delivery")
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        craft.write_pack(folder / "draft", "rail", {"close": export(self.board)})
        files = {p.name: p.read_bytes() for p in (folder / "draft").iterdir()}
        program = Path(_geometry._program())
        program = program.with_name("via" + program.suffix)

        def check(path):
            return subprocess.run([program, "pack", "check", path / "pack.toml"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0

        first = delivery.select(folder / "rail", source="24 mm", files=files, verify=check)
        with self.assertRaises(delivery.Held):
            delivery.select(folder / "rail", source="damaged", verify=check,
                            files={**files, "close.glb": files["close.glb"][:200]})
        self.assertEqual(delivery.selected(folder / "rail"), first)
