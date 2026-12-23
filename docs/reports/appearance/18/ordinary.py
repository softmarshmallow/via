"""Round 1 on this plaque. Preserve the plate and metal in the existing game material."""

from pathlib import Path
from shutil import copyfile
import sys

import numpy as np
from PIL import Image


source, destination = map(Path, sys.argv[1:])
with Image.open(source / "enamel.png") as image:
    colour = np.array(image)
with Image.open(source / "finish.png") as image:
    keep = np.asarray(image)[:, :, 2] > 0
# Centred 100 x 60 mm illustration on a 160 x 120 mm face at two pixels per mm.
assert colour.shape == (240, 320, 3) and keep.shape == (240, 320)
keep[60:180, 60:260] = True
with Image.open(source / "ash.png") as wood:
    colour[~keep] = np.asarray(wood.resize((320, 240), Image.Resampling.LANCZOS))[~keep]
destination.mkdir()
for name in ("studio.gltf", "pack.toml", "finish.png"):
    copyfile(source / name, destination / name)
Image.fromarray(colour).save(destination / "enamel.png")
