"""Fly over the native height field built by examples/dunes/sand_sea.py.

Run from the Via checkout with NumPy, a C++17 compiler and FFmpeg with libx264.
Pass runs/sand-sea/native/fields/height.npy and the destination MP4.
Add --close for the three-second wind ripple shot along the same ridge.
"""

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np

FPS = 24
FLIGHT_FRAMES = 4 * FPS
CLOSE_FRAMES = 3 * FPS


def camera(frame):
    """Climb from the lee side, curving north over the first saddle."""
    t = frame / (FLIGHT_FRAMES - 1)
    eye = (1445 - 149 * t + 39 * t**2, 52 + 144 * t + 24 * t**2, 126 + 90 * t)
    return eye, -6.5 + 11 * t - 1.5 * t**2, 11.5 + 6.5 * t


def close_camera(frame):
    """Skim the ripples and rise over the crest, clear of the native bed."""
    t = frame / (CLOSE_FRAMES - 1)
    eye = (1262 + 1.32 * t, 31.92 + 2.33 * t, 63.56 + 0.56 * t)
    return eye, 34 + 4 * t, 17 - 9 * t


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("height", type=Path)
    parser.add_argument("movie", type=Path)
    parser.add_argument("--close", action="store_true", help="Track along the wind ripples")
    args = parser.parse_args()

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "dunes"))
    from ripple_surface import Surface, render

    surface = Surface(np.load(args.height))
    if args.close:
        # One fixed patch covers the foreground throughout the tracking shot.
        surface.prepare(1248, 24, 1308, 78, step=0.009)
        pose, frames, hfov = close_camera, CLOSE_FRAMES, 72
        width, height = 1280, 720
        sample_width, sample_height = 1920, 1080
    else:
        pose, frames, hfov = camera, FLIGHT_FRAMES, 64
        width, height = 1920, 1080
        sample_width, sample_height = 2560, 1440
    args.movie.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{sample_width}x{sample_height}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-vf",
        f"scale={width}:{height}:flags=lanczos:out_color_matrix=bt709",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "12",
        "-pix_fmt",
        "yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
        str(args.movie),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in range(frames):
            # Three samples across a 180-degree shutter under the same west sun.
            total = np.zeros((sample_height, sample_width, 3), dtype=np.uint16)
            for offset in (-1 / 6, 0, 1 / 6):
                total += render(
                    surface,
                    *pose(frame + offset),
                    hfov,
                    sample_width,
                    sample_height,
                    enabled=args.close,
                )
            encoder.stdin.write(((total + 1) // 3).astype(np.uint8))
    if encoder.returncode:
        raise subprocess.CalledProcessError(encoder.returncode, command)


if __name__ == "__main__":
    main()
