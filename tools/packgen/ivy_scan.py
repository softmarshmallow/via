"""Bake opaque climbing-wall ivy atlases offline from ambientCG Leaf Set 029."""

import argparse
import hashlib
import io
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, PngImagePlugin

# Pixel landmarks in the 2048-square original: root, tip, left and right lobe.
LEAVES = (
    ((166, 358), (614, 335), (283, 86), (290, 604)),
    ((129, 1717), (647, 1706), (262, 1400), (277, 2017)),
    ((754, 1026), (1338, 1015), (912, 727), (882, 1323)),
    ((1516, 1015), (2006, 1026), (1679, 712), (1694, 1340)),
)
INPUTS = {
    "Color": "3f81e664880a893efbcaefa32086e3bad54fb9cb103858ecac67f367940c8e2c",
    "Opacity": "3e8624d352429609732ef581f3daa5d2c154fc15181556ca3324f093b1ed9f9a",
}
SIZE = 384


def source(archive, name, mode):
    data = archive.read(f"LeafSet029_2K-PNG_{name}.png")
    if hashlib.sha256(data).hexdigest() != INPUTS[name]:
        raise ValueError(f"Unexpected LeafSet029 {name} source")
    return Image.open(io.BytesIO(data)).convert(mode)


def warp(color, opacity, landmarks):
    root, tip, left, right = np.array(landmarks, dtype=float)
    axis = tip - root
    # Shear each side independently, keeping the root-to-tip line continuous.
    v, u = (np.indices((SIZE, SIZE)) + 0.5) / SIZE
    axial = (0.88 - v) / 0.86
    offset = np.where((u < 0.5)[..., None], left, right) - root - 0.35 * axis
    samples = root + axial[..., None] * axis + abs(u - 0.5)[..., None] / 0.46 * offset
    x, y = samples.round().astype(int).transpose(2, 0, 1)
    # Do not pick up the next leaf in the source sheet. Use only fully
    # covered pixels, eroded before resampling to exclude the scan's halo.
    cell = root.astype(int) * 3 // 2048
    valid = (x * 3 // 2048 == cell[0]) & (y * 3 // 2048 == cell[1])
    x, y = x.clip(0, 2047), y.clip(0, 2047)
    valid &= opacity[y, x] == 255
    rgb = color[y, x].copy()
    # Reflect tissue across the silhouette. Folding indices within covered
    # texels also handles narrow rows near the tip without sampling background.
    rows = np.flatnonzero(valid.any(axis=1))
    for row in rows:
        indices = np.flatnonzero(valid[row])
        rank = indices.searchsorted(np.arange(SIZE))
        rank[: indices[0]] = np.arange(-indices[0], 0)
        rank[indices[-1] :] = np.arange(
            len(indices) - 1, len(indices) - 1 + SIZE - indices[-1]
        )
        rgb[row] = rgb[row, indices[reflect(rank, len(indices))]]
    return rgb[rows[reflect(np.arange(SIZE) - rows[0], len(rows))]]


def reflect(index, count):
    phase = index % (2 * count)
    return np.minimum(phase, 2 * count - 1 - phase)


def encode(linear):
    value = np.clip(linear, 0, 1)
    srgb = np.where(
        value <= 0.0031308, 12.92 * value, 1.055 * value ** (1 / 2.4) - 0.055
    )
    return (srgb * 255).round().astype("uint8")


def treatments(rgb):
    srgb = rgb / 255
    linear = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    y = np.sum(linear * [0.2126, 0.7152, 0.0722], axis=2)
    # Separate broad tissue drift from vein-scale contrast in linear light.
    gray = Image.fromarray((y * 255).round().astype("uint8"))
    broad = np.asarray(gray.filter(ImageFilter.GaussianBlur(11))) / 255
    fine = np.asarray(gray.filter(ImageFilter.GaussianBlur(0.85))) / 255
    median = np.median(y[SIZE // 3 : 4 * SIZE // 5, SIZE // 3 : 2 * SIZE // 3])
    neutral = 0.5 + (1.55 * (broad - median) + 3.2 * (fine - broad) + 0.75 * (y - fine))
    return rgb, encode(neutral.clip(0.15, 0.96))


def bake(archive, output):
    with zipfile.ZipFile(archive) as inputs:
        color = np.asarray(source(inputs, "Color", "RGB"))
        opacity = np.asarray(
            source(inputs, "Opacity", "L").filter(ImageFilter.MinFilter(7))
        )
    atlases = [Image.new("RGB", (SIZE * 2, SIZE * 2)) for _ in range(2)]
    for i, landmarks in enumerate(LEAVES):
        tiles = treatments(warp(color, opacity, landmarks))
        for atlas, tile in zip(atlases, tiles):
            atlas.paste(
                Image.fromarray(tile).convert("RGB"), (i % 2 * SIZE, i // 2 * SIZE)
            )
    output.mkdir(exist_ok=True, parents=True)
    metadata = PngImagePlugin.PngInfo()
    metadata.add(b"sRGB", b"\x00")
    for atlas, name in zip(atlases, ("color", "neutral")):
        atlas.save(output / f"ivy029-{name}.png", pnginfo=metadata, optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    bake(args.archive, args.output)
