"""Build registered moss-only maps from two ambientCG Moss001 2K PNGs."""

import argparse
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

DEST = Path(__file__).resolve().parents[4] / "lib" / "packs" / "vegetation" / "materials"
# Top-left pixels on the 1024-wide review thumbnail, in output row-major order.
CROPS = (
    (568, 116), (760, 190), (846, 328), (704, 159),
    (802, 277), (600, 90), (548, 289), (735, 189),
    (564, 231), (578, 152), (768, 146), (740, 123),
    (613, 95), (749, 209), (571, 150), (947, 386),
)
SIDE, STEP, GRID, SOURCE = 128, 108, 4, 2048


def read_image(path):
    data = subprocess.check_output(
        ("ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb48le", "-")
    )
    return np.frombuffer(data, "<u2").reshape(SOURCE, SOURCE, 3).astype(float) / 65535


def linearize(rgb):
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def srgb(rgb):
    return np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)


def quilt(image):
    period = STEP * GRID
    result = np.zeros((period, period, 3))
    total = np.zeros((period, period))
    fade = (np.arange(SIDE - STEP) + 0.5) / (SIDE - STEP)
    weight = np.ones(SIDE)
    weight[:len(fade)] = 0.5 - 0.5 * np.cos(np.pi * fade)
    weight[-len(fade):] = weight[:len(fade)][::-1]
    weight = weight[:, None] * weight[None, :]
    for index, (x, y) in enumerate(CROPS):
        row, column = divmod(index, GRID)
        ys = (np.arange(SIDE) + row * STEP) % period
        xs = (np.arange(SIDE) + column * STEP) % period
        coords = np.ix_(ys, xs)
        patch = image[2 * y:2 * y + SIDE, 2 * x:2 * x + SIDE]
        result[coords] += patch * weight[:, :, None]
        total[coords] += weight
    return result / total[:, :, None]


def save(name, image):
    Image.fromarray(np.rint(np.clip(image, 0, 1) * 255).astype(np.uint8)).save(DEST / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path, help="Directory containing the extracted Moss001 2K maps")
    source_dir = parser.parse_args().source_dir
    color = read_image(source_dir / "Moss001_2K-PNG_Color.png")
    normal = read_image(source_dir / "Moss001_2K-PNG_NormalGL.png")
    save("moss001-mat-color.png", srgb(quilt(linearize(color))))
    blended_normal = quilt(normal * 2 - 1)
    unit_normal = blended_normal / np.linalg.norm(blended_normal, axis=-1, keepdims=True)
    save("moss001-mat-normal-gl.png", 0.5 * unit_normal + 0.5)


if __name__ == "__main__":
    main()
