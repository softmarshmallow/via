"""Rebuild the prop pictures in Via's README. Every frame is its own build of the drawing.

    python docs/reports/props/make.py build/props

Use a Python environment with the libvia wheel and Pillow, with Godot 4.7 and img2webp
on PATH and a display. Pictures land in the output folder. Its `work` folder keeps
the drawings, models and full size frames.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image
import via

HERE = Path(__file__).resolve().parent
PREVIEWS = HERE.parents[2] / "examples/craft/previews"
RED = ["--top", "#973F2D"]
ASH = ["--wood", "art/ash.png", "--end", "art/ash-end.png", "--left", "art/ash-end.png"]
GALLERY = ("cinder", "locomotive", "cathedral", "ship", "typewriter", "racer",
           "leviathan", "camera", "storefront", "excavator", "guitar", "armour")


def run(*args, cwd=None):
    subprocess.run([str(a) for a in args], cwd=cwd, check=True, stdout=subprocess.DEVNULL)


def crank(work):
    """Lengthen the arm 3 mm at a time, swap the grip, then go back."""
    def make(state):
        reach, grip = state
        out = work / f"mill/{reach}-{grip}"
        run(sys.executable, "-m", "via.craft", "author.py", out, "--reach", reach, "--grip", grip, cwd=work / "craft")
        return out / "close.glb"
    states = [(reach, "pear") for reach in range(104, 150, 3)] + [(149, "barrel")]
    with ThreadPoolExecutor(4) as pool:
        models = list(pool.map(make, states))
    longest = len(models) - 2
    out = [(0, 1300), *((i, 60) for i in range(1, longest)), (longest, 1100), (longest + 1, 1500), (longest, 500)]
    return models, out + [(i, 60) for i in range(longest - 1, 0, -1)], longest


def rail(work):
    """Cut 84 mm off the lower rail 6 mm at a time, repaint it, change the timber, then undo the cut."""
    def make(edit):
        out = work / "rail" / "_".join(e.strip("-#").replace("/", "-") for e in edit)
        run(sys.executable, "rail.py", out, *edit, cwd=work / "appearance/rail")
        return out / "rail.gltf"
    cuts = list(range(252, 167, -6))
    edits = [["--trim-to", str(n)] for n in cuts]
    edits += [["--trim-to", "168", *RED], ["--trim-to", "168", *RED, *ASH], [*RED, *ASH]]
    with ThreadPoolExecutor(4) as pool:
        models = list(pool.map(make, edits))
    last = len(cuts) - 1
    out = [(0, 1300), *((i, 60) for i in range(1, last)), (last, 1100), (last + 1, 1300), (last + 2, 1300), (last + 3, 1500)]
    return [f"{models[0]}+{m}" for m in models], out, last + 1


def film(name, out, work, drawing):
    models, beats, still = drawing(work)
    shots = work / "shots" / name
    shots.mkdir(parents=True)
    run("godot", "--path", work / "viewer", "--script", "loop.gd", "--rendering-method", "gl_compatibility",
        "--audio-driver", "Dummy", "--", name, shots, *models)
    small = []
    for i in range(len(models)):
        with Image.open(shots / f"{i:02}.png") as image:
            small.append(shots / f"{i:02}-small.png")
            image.convert("RGB").resize((960, 600), Image.Resampling.LANCZOS).save(small[-1])
    frames = [arg for i, ms in beats for arg in ("-d", ms, small[i])]
    run("img2webp", "-loop", "0", "-min_size", "-lossy", "-q", "92", "-m", "4", *frames, "-o", out / f"{name}.webp")
    with Image.open(small[still]) as image:
        image.save(out / f"{name}-still.webp", quality=90, method=6)


def gallery(out):
    sheet = Image.new("RGB", (6 * 320, 2 * 280))
    for i, name in enumerate(GALLERY):
        with Image.open(PREVIEWS / f"{name}.webp") as image:
            card = image.convert("RGB").resize((320, 280), Image.Resampling.LANCZOS)
        sheet.paste(card, (i % 6 * 320, i // 6 * 280))
    sheet.save(out / "gallery.webp", quality=90, method=6)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path, help="a new folder")
    out = parser.parse_args().out.resolve()
    work = out / "work"
    work.mkdir(parents=True)
    for name in ("craft", "appearance"):
        shutil.copytree(via.runtime_path() / "examples" / name, work / name)
    shutil.copytree(work / "craft/viewer", work / "viewer")
    shutil.copy(HERE / "loop.gd", work / "viewer")
    gallery(out)
    film("crank", out, work, crank)
    film("rail", out, work, rail)


if __name__ == "__main__":
    main()
