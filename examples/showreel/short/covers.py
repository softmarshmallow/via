"""Small stills from the same takes for the gallery and reduced motion."""

import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from cut import CITY_CURVE, CITY_FINISH


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shots", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        for source, name, width in (
            ("city/0013.png", "breakwater", 1280),
            ("city/0109.png", "avenue", 960),
            ("garden/0082.png", "cloister", 640),
            ("meadow/meadow.mp4", "meadow", 640),
            ("sand-flight.mp4", "sand", 640),
            ("harbour/0050.png", "quay", 640),
        ):
            filters = [f"scale={width}:-2:flags=lanczos"]
            if source.startswith("city/"):
                filters = [CITY_CURVE, *filters, "format=yuv444p", CITY_FINISH]
            if source.endswith(".mp4"):
                filters.insert(0, "select=eq(n\\,38)")
            image = Path(work) / f"{name}.png"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    args.shots / source,
                    "-vf",
                    ",".join(filters),
                    "-frames:v",
                    "1",
                    image,
                ],
                check=True,
            )
            subprocess.run(
                ["cwebp", "-quiet", "-q", "91", image, "-o", args.out / f"{name}.webp"], check=True
            )


if __name__ == "__main__":
    main()
