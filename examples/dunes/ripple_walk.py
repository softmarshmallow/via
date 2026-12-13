"""A continuous eye-height descent on a windward dune. Requires FFmpeg."""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from ripple_surface import Surface, render, smooth

FPS = 24
FRAMES = FPS * 6
WIDTH, HEIGHT = 960, 540
SAMPLE_WIDTH, SAMPLE_HEIGHT = 1280, 720
HFOV = 80


def camera(surface, frame):
    t = frame / (FRAMES - 1)
    x, y = 873 - 7 * t, 238 + 8 * t
    # Follow the walkable surface. Millimetres of loose sand do not shake the eye.
    eye = (x, y, float(surface.base(x, y)) + 1.68)
    look = float(smooth(0.31, 0.93, t))
    return eye, -47 + 42 * look, 48 - 38 * look


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("height", type=Path)
    parser.add_argument("movie", type=Path)
    args = parser.parse_args()
    surface = Surface(np.load(args.height))
    # One fixed world-space sample lattice covers the entire shot.
    surface.prepare(834, 215, 896, 279, step=0.015)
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
        f"{SAMPLE_WIDTH}x{SAMPLE_HEIGHT}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-vf",
        f"scale={WIDTH}:{HEIGHT}:flags=lanczos",
        "-c:v",
        "libx264",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(args.movie),
    ]
    track = []
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in range(FRAMES):
            eye, bearing, down = camera(surface, frame)
            # Three samples across a half-frame shutter keep passing crests legible.
            total = np.zeros((SAMPLE_HEIGHT, SAMPLE_WIDTH, 3), dtype=np.uint16)
            for offset in (-1 / 6, 0, 1 / 6):
                pose = camera(surface, frame + offset)
                total += render(surface, *pose, HFOV, SAMPLE_WIDTH, SAMPLE_HEIGHT)
            encoder.stdin.write(((total + 1) // 3).astype(np.uint8))
            track.append(
                {
                    "frame": frame,
                    "eye_m": eye,
                    "bearing_deg": bearing,
                    "down_deg": down,
                    "strength": float(surface.strength(*eye[:2])),
                }
            )
    if encoder.returncode:
        raise subprocess.CalledProcessError(encoder.returncode, command)
    receipt = {"fps": FPS, "hfov_deg": HFOV, "track": track}
    args.movie.with_suffix(".json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
