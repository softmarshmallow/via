"""Make a five-second town cut and a looping animated preview.

Requires FFmpeg with libx264, and img2webp from libwebp.
Supply 0.png through 5.png in base, bend, height, forest, river, pine order.
"""

import argparse
import subprocess
import tempfile
from pathlib import Path

FPS = 24
HOLD = 10
WIPE = 12
STEP = HOLD + WIPE
COUNT = 6
GRADE = (
    "curves=all='0/0 0.24/0.08 0.5/0.39 0.8/0.80 1/0.99',"
    "scale=1280:720:flags=lanczos:out_color_matrix=bt709:out_range=tv,"
    "format=yuv444p,eq=saturation=1.08,vignette=PI/6"
)


def encode(inputs: Path, output: Path, temp: Path) -> None:
    # Add the base view once more to close the preview loop. Each graded
    # frame is held before and after the wipe so unchanged pixels stay still.
    sources = []
    graph = []
    for i in range(COUNT + 1):
        sources.extend(["-framerate", str(FPS), "-i", inputs / f"{i % COUNT}.png"])
        graph.append(f"[{i}:v]{GRADE},tpad=stop_mode=clone:stop={STEP + WIPE - 1}[s{i}]")
    previous = "s0"
    for i in range(1, COUNT + 1):
        start = ((i - 1) * STEP + HOLD) / FPS
        graph.append(
            f"[{previous}][s{i}]xfade=transition=wiperight:duration={WIPE / FPS}:offset={start:.6f}[w{i}]"
        )
        previous = f"w{i}"
    cut_frames = COUNT * STEP - WIPE
    graph.extend(
        [
            f"[{previous}]split[cut][loop]",
            f"[cut]trim=end_frame={cut_frames},format=yuv420p,"
            "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709[mp4]",
            f"[loop]trim=end_frame={COUNT * STEP},"
            f"select='eq(mod(n,{STEP}),0)+gt(mod(n,{STEP}),{HOLD})',"
            "scale=608:342:flags=lanczos:in_color_matrix=bt709,format=rgb24[png]",
        ]
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            *sources,
            "-filter_complex",
            ";".join(graph),
            "-map",
            "[mp4]",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-crf",
            "13",
            "-movflags",
            "+faststart",
            output / "town.mp4",
            "-map",
            "[png]",
            "-fps_mode",
            "passthrough",
            "-threads",
            "3",
            temp / "%03d.png",
        ],
        check=True,
    )

    # WebP holds a single frame for each pause. Keep the 24 fps wipe cadence.
    cmd = ["img2webp", "-loop", "0", "-min_size", "-lossy", "-q", "94", "-m", "6"]
    for n in range(COUNT * WIPE):
        delay = 640 if n % WIPE == 0 else round(1000 / FPS)
        cmd.extend(["-d", str(delay), temp / f"{n + 1:03d}.png"])
    subprocess.run([*cmd, "-o", output / "town.webp"], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, help="Directory with 0.png through 5.png")
    parser.add_argument("output", type=Path, help="Directory for town.mp4 and town.webp")
    args = parser.parse_args()
    for i in range(COUNT):
        if not (args.inputs / f"{i}.png").is_file():
            parser.error(f"Missing {i}.png in {args.inputs}")
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output) as directory:
        encode(args.inputs, args.output, Path(directory))
