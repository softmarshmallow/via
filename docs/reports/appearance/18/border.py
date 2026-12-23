"""Widen the matte area on the existing ash plaque. No Via dependency."""

from pathlib import Path
from shutil import copyfile
import sys

import numpy as np
from PIL import Image


source, destination = map(Path, sys.argv[1:])
with Image.open(source / "finish.png") as image:
    packed = np.array(image)
assert packed.shape == (240, 320, 3)
# Nearest point of each pixel to the centred plate, in half-millimetres.
y, x = np.ogrid[:240, :320]
dx = np.maximum(0, np.maximum(60 - (x + 1), x - 260))
dy = np.maximum(0, np.maximum(60 - (y + 1), y - 180))
band = dx * dx + dy * dy <= 14 * 14
packed[:, :, 1][band] = packed[120, 160, 1]
destination.mkdir()
for name in ("studio.gltf", "pack.toml", "enamel.png"):
    copyfile(source / name, destination / name)
Image.fromarray(packed).save(destination / "finish.png")
