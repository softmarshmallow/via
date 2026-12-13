"""Encode a silent in-page film preview from the final cut for Markdown hosts."""

import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as work:
        frames = Path(work)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                args.film,
                "-vf",
                "select='not(mod(n,2))',scale=640:360:flags=lanczos",
                "-fps_mode",
                "passthrough",
                "-threads",
                "3",
                frames / "%04d.png",
            ],
            check=True,
        )
        shots = sorted(frames.glob("*.png"))
        if len(shots) != 26 * 12:
            parser.error("Expected the 26-second cut at 24 fps.")
        cmd = ["img2webp", "-loop", "0", "-lossy", "-q", "75", "-m", "4"]
        for i, shot in enumerate(shots):
            # Round the elapsed time so every second lasts exactly 1000 ms.
            duration = round((i + 1) * 1000 / 12) - round(i * 1000 / 12)
            cmd.extend(["-d", str(duration), shot])
        subprocess.run([*cmd, "-o", args.out], check=True)


if __name__ == "__main__":
    main()
