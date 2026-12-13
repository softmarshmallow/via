"""Encode the README comparisons from rendered frames."""

import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from cut import CITY_CURVE, CITY_FINISH, VALLEY_CURVE, VALLEY_FINISH


def loop(target, paths, hold, step):
    cmd = ["img2webp", "-loop", "0", "-min_size", "-lossy", "-q", "83", "-m", "5"]
    for frame in [*paths, *paths[-2:0:-1]]:
        delay = hold if frame in (paths[0], paths[-1]) else step
        cmd.extend(["-d", str(delay), frame])
    subprocess.run([*cmd, "-o", target], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stills", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--skyline", action="store_true", help="Encode the two city overviews only")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:

        def render(path, effect, frame):
            target = Path(tmp) / f"{frame}.png"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-i", path, "-vf", effect, "-frames:v", "1", target], check=True
            )
            return target

        if args.skyline:
            grade = f"{CITY_CURVE},scale=1120:-2:flags=lanczos,format=yuv444p,{CITY_FINISH}"
            views = [render(args.stills / name / "0000.png", grade, name) for name in ("east", "west")]
            loop(args.out / "downtown.webp", views, 1950, 0)
            return

        grade = f"{VALLEY_CURVE},scale=1024:-2:flags=lanczos,format=yuv444p,{VALLEY_FINISH}"
        stages = [render(args.stills / f"view{i:02}.png", grade, i) for i in range(25)]
        loop(args.out / "highwater.webp", stages, 1150, 65)
        subprocess.run(
            ["cwebp", "-quiet", "-q", "90", stages[0], "-o", args.out / "valley.webp"], check=True
        )
        bays = [
            render(args.stills / name / "0000.png", "scale=960:-2:flags=lanczos", name)
            for name in ("base", "wide")
        ]
        loop(args.out / "sunspire.webp", bays, 1550, 0)


if __name__ == "__main__":
    main()
