"""Cut the ten 24 fps shots into a silent 26-second film."""

import argparse
from pathlib import Path
import subprocess

# Source, first file number (PNG only), in point and exclusive out point.
SHOTS = (
    ("valley/%04d.png", 0, 0, 96),
    ("meadow/meadow.mp4", None, 0, 66),
    ("sand-close.mp4", None, 4, 52),
    ("sand-flight.mp4", None, 12, 72),
    ("garden/%04d.png", 1, 0, 90),
    ("harbour/%04d.png", 0, 20, 92),
    ("city/%04d.png", 0, 0, 192),
)
CITY_CURVE = "curves=all='0/0 0.2/0.124 0.54/0.52 0.8/0.83 1/1'"
CITY_FINISH = "eq=saturation=1.14,vignette=PI/7"
VALLEY_CURVE = "curves=all='0/0 0.22/0.125 0.45/0.407 0.75/0.82 1/1'"
VALLEY_FINISH = "eq=saturation=1.22,vignette=PI/7"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shots", type=Path)
    parser.add_argument("movie", type=Path)
    parser.add_argument("--city-only", action="store_true")
    args = parser.parse_args()
    shots = SHOTS[-1:] if args.city_only else SHOTS
    inputs = []
    graph = []
    for i, (source, start, first, last) in enumerate(shots):
        if start is not None:
            for frame in range(first, last):
                path = args.shots / (source % (start + frame))
                if not path.is_file():
                    parser.error(f"Missing frame {path}")
            inputs.extend(["-framerate", "24", "-start_number", str(start)])
        inputs.extend(["-i", args.shots / source])
        filters = [f"trim=start_frame={first}:end_frame={last}", "setpts=PTS-STARTPTS", "settb=1/24"]
        if source.startswith("valley/"):
            filters.append(VALLEY_CURVE)
        elif source.startswith("city/"):
            filters.append(CITY_CURVE)
        filters.extend(["scale=1280:720:flags=lanczos:out_color_matrix=bt709:out_range=tv", "setsar=1"])
        if source.startswith("valley/"):
            filters.extend(["format=yuv444p", VALLEY_FINISH])
        elif source.startswith("city/"):
            filters.extend(["format=yuv444p", CITY_FINISH])
        filters.append("format=yuv420p")
        graph.append(f"[{i}:v]" + ",".join(filters) + f"[s{i}]")
    tracks = "".join(f"[s{i}]" for i in range(len(shots)))
    graph.append(f"{tracks}concat=n={len(shots)}:v=1:a=0[out]")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-n",
            *inputs,
            "-filter_complex",
            ";".join(graph),
            "-map",
            "[out]",
            "-map_metadata",
            "-1",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "6",
            "-preset",
            "slow",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-r",
            "24",
            "-movflags",
            "+faststart",
            args.movie,
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
