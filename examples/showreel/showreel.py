"""Render a short silent film from eleven Via worlds and an optional town timelapse."""

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from examples.demo import capture

FPS = 24
SIZE = (1280, 720)
# World, duration, captions and orbit expressed as radius and height ratios, sweep and start bearing.
SHOTS = [
    ("vale", 2.8, "Terrain", "A valley shaped by height formulas and a lake in a hollow", (0.62, 0.55, 40, 200)),
    ("strait", 2.5, "Water", "Two islands linked by a ferry crossing", (0.5, 0.45, 35, 160)),
    ("city", 2.8, "Roads", "Freeways, viaducts and interchanges between districts", (0.32, 0.45, 35, 210)),
    ("county", 2.5, "A county", "A settlement fitted into rolling terrain", (0.55, 0.5, 35, 150)),
    ("village", 2.5, "Houses from a kit", "Timber houses follow an uphill street", (0.75, 0.6, 45, 200)),
    ("monastery", 2.3, "Building on a slope", "A courtyard levelled into the hillside", (0.45, 0.5, 40, 190)),
    ("temple", 2.3, "Kit buildings", "A ring of columns on a shared podium", (0.95, 0.55, 50, 210)),
    ("court", 2.3, "Kit buildings", "Halls and hipped roofs around a central axis", (0.8, 0.55, 50, 160)),
    ("block", 2.3, "Kit buildings", "Repeated wall and window modules form a city block", (0.85, 0.28, 45, 200)),
    ("glade", 2.5, "Tree cover", "A clearing kept open by distance and slope", (0.55, 0.5, 40, 200)),
    ("high_street", 2.5, "Kenney's Modular Buildings", "A street laid out with a third-party kit", (0.38, 0.45, 40, 200)),
]
DEMO = (20, 100)
END = 1.7
FADE = 5


def build_of(out, world, builds):
    if builds and (builds / world / "manifest.json").is_file():
        capture.check(builds / world, out / "builds" / f"{world}.check.log")
        return builds / world
    return capture.build(out, world, world)


def render(out, shot, build):
    world, secs, _, _, (rs, hs, sweep, start) = shot
    data = json.loads((build / "manifest.json").read_text())
    x0, y0, x1, y1 = data["frame"]["extent"]
    fields = data["fields"].values()
    surface = next((v for v in fields if v.get("role") == "surface"), None)
    lo, hi = (surface["min"], surface["max"]) if surface else (0, 0)
    radius = rs * max(x1 - x0, y1 - y0)
    cz = lo + 0.35 * (hi - lo)
    orbit = (round((x0 + x1) / 2, 2), round((y0 + y1) / 2, 2), round(cz, 2),
             round(radius, 2), round(hs * radius + hi - cz, 2), start, start + sweep, round(secs * FPS))
    folder = out / "frames" / world
    folder.mkdir()
    water = any("water_level" in (v.get("tags") or []) for v in fields)
    capture.draw(build, folder / "f_%03d.png", folder.with_suffix(".log"), size=SIZE,
                 fov=50, sun=(250, 24), orbit=orbit, water=water)


def demo_frames(take):
    if take is None:
        return []
    signature = take / "lettered.sha256"
    if not signature.is_file() or not (take / "timelapse.json").is_file():
        raise SystemExit(f"Run examples/demo/compose.py on a complete timelapse before using {take}.")
    settings = json.loads((take / "timelapse.json").read_text())
    count = settings["per"] * len(settings["states"])
    if count < DEMO[1]:
        raise SystemExit(f"The selected timelapse needs at least {DEMO[1]} frames.")
    if capture.sequence_digest(take, count) != signature.read_text().strip():
        raise SystemExit(f"Timelapse frames or settings changed in {take}. Recompose the take.")
    return [take / "lettered" / f"{i:03d}.png" for i in range(*DEMO)]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--builds", type=Path, help="Reuse checked base builds under DIR/<world>")
    parser.add_argument("--timelapse", type=Path, help="A completed demo timelapse folder")
    parser.add_argument("--jobs", type=int, default=3, help="Concurrent Godot processes")
    args = parser.parse_args(argv[1:])
    if args.jobs <= 0:
        parser.error("--jobs must be positive")
    take = demo_frames(args.timelapse)
    out = args.out.resolve()
    capture.fresh_output(out)
    (out / "builds").mkdir()
    (out / "frames").mkdir()
    builds = args.builds.resolve() if args.builds else None
    pairs = [(s, build_of(out, s[0], builds)) for s in SHOTS]
    with ThreadPoolExecutor(args.jobs) as pool:
        jobs = [(shot[0], pool.submit(render, out, shot, build)) for shot, build in pairs]
        for world, job in jobs:
            job.result()
            print(f"Rendered {world}", flush=True)
    cut(out, take)
    return 0


def dissolve(clips, blend):
    """Keep only the outgoing tail and consume each incoming head once."""
    pending = deque()
    for clip in clips:
        frames = iter(clip)
        for j in range(len(pending)):
            yield blend(pending.popleft(), next(frames), (j + 1) / (FADE + 1))
        for image in frames:
            pending.append(image)
            if len(pending) > FADE:
                yield pending.popleft()
    yield from pending


def cut(out, take):
    from PIL import Image, ImageDraw

    font = capture.font

    def letter(shot):
        world, secs, title, says, _ = shot
        for i in range(round(secs * FPS)):
            with Image.open(out / "frames" / world / f"f_{i:03d}.png") as frame:
                img = frame.convert("RGB").resize(SIZE)
            d = ImageDraw.Draw(img, "RGBA")
            d.rectangle([0, SIZE[1] - 112, SIZE[0], SIZE[1]], fill=(0, 0, 0, 120))
            d.text((40, SIZE[1] - 100), title, font=font("sans", 38, True), fill=(255, 255, 255))
            d.text((40, SIZE[1] - 52), says, font=font("sans", 24), fill=(200, 230, 210))
            d.text((SIZE[0] - 40, SIZE[1] - 46), f"examples/{world}", anchor="ra",
                   font=font("sans", 20), fill=(170, 170, 170))
            yield img

    def town():
        for file in take:
            with Image.open(file) as frame:
                img = frame.convert("RGB").resize(SIZE)
            d = ImageDraw.Draw(img, "RGBA")
            d.rectangle([0, SIZE[1] - 62, SIZE[0], SIZE[1]], fill=(0, 0, 0, 120))
            d.text((40, SIZE[1] - 50), "One line changes the town (examples/demo)",
                   font=font("sans", 30, True), fill=(255, 255, 255))
            yield img

    def end_card():
        image = Image.new("RGB", SIZE, (20, 22, 26))
        draw = ImageDraw.Draw(image)
        draw.text((SIZE[0] // 2, SIZE[1] // 2 - 80), "Via", anchor="ma",
                  font=font("sans", 80, True), fill=(240, 240, 240))
        draw.text((SIZE[0] // 2, SIZE[1] // 2 + 36), "A world compiler for games", anchor="ma",
                  font=font("sans", 28), fill=(180, 190, 200))
        for _ in range(round(END * FPS)):
            yield image

    folder = out / "cut"
    folder.mkdir()
    clips = [letter(shot) for shot in SHOTS]
    if take:
        clips.append(town())
    clips.append(end_card())
    count = 0
    for image in dissolve(clips, Image.blend):
        image.save(folder / f"{count:04d}.png")
        count += 1
    with TemporaryDirectory(dir=out) as temp:
        movie = Path(temp) / "showreel.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
                        "-i", str(folder / "%04d.png"), "-frames:v", str(count),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22",
                        "-movflags", "+faststart", str(movie)], check=True)
        movie.replace(out / movie.name)
    print(f"Saved {out / 'showreel.mp4'} ({count} frames at {FPS} fps).")


if __name__ == "__main__":
    if not {"--help", "-h"}.intersection(sys.argv):
        if not shutil.which("ffmpeg"):
            sys.exit("Install FFmpeg with libx264 support before rendering.")
        if importlib.util.find_spec("PIL") is None:
            sys.exit("Install Pillow 10.1 or newer before rendering.")
    sys.exit(main(sys.argv))
