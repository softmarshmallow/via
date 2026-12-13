"""Render cumulative edits on one orbit and individual edits from a fixed viewpoint."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

if __package__:
    from . import capture
else:
    import capture

WORLD = "examples/demo/world.toml"
# The knobs, in the order the timelapse turns them: (change file, what it says). Each change file
# is one line under its table (examples/demo/changes/).
KNOBS = [
    ("river", "the stream, 22 m across"),
    ("bend", "the high street, bent"),
    ("grand", "the houses, all three blocks wide"),
    ("city", "the town, four to six storeys"),
    ("hills", "the land, rolling hills"),
    ("forest", "the woods close in"),
    ("pines", "the woods, all pines"),
    ("seed", "the seed, drawn again"),
]
# The gallery: each knob alone, and two the timelapse does not turn: the hero's own line (the high
# street moved, which the bend's line replaces in the timelapse) and the woods cleared.
GALLERY = KNOBS + [("north", "the high street, 40 m north"), ("farmland", "the woods cleared")]
# The orbit: round (CX, CY) looking at CZ, RADIUS out, HEIGHT up; bearings FROM to TO over the
# whole timelapse (clockwise from north: from the south-east, round the south, to the south-west).
ORBIT = (230, 165, 15, 160, 95)
ARC = (122, 238)        # inside the world's extent all the way, its far edge out of frame (D's review)
GALLERY_EYE, GALLERY_AT = (350, 25, 105), (235, 170, 10)
FOV, SUN = 46, (255, 18)
SIZE = (1920, 1080)


def line_of(knob):
    """The change file's one line, as the frames letter it: its table and its key."""
    text = (capture.ROOT / f"examples/demo/changes/{knob}.toml").read_text().splitlines()
    body = [t for t in text if t.strip() and not t.startswith("#")]
    return body[0] if body[0].startswith("[") and len(body) == 2 else None, body[-1]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--frames-per-state", type=int, default=20)
    parser.add_argument("--fade", type=int, default=8)
    parser.add_argument("--redraw", action="store_true", help="Reuse existing builds and write to a fresh subfolder")
    args = parser.parse_args(argv[1:])
    per, fade = args.frames_per_state, args.fade
    if not 0 <= fade <= per or per == 0:
        parser.error("Use a positive frame count and a fade between zero and that count.")
    out = args.out.resolve()
    builds = out / "builds"
    if args.redraw:
        if not builds.is_dir():
            parser.error(f"Missing previous builds in {builds}")
        out = Path(tempfile.mkdtemp(prefix="redraw-", dir=out))
        print(f"Drawing into {out}", flush=True)
    else:
        capture.fresh_output(out)
        builds.mkdir()
    frames = out / "frames"
    frames.mkdir()
    (out / "measures").mkdir()

    def prepare(name, changes):
        if args.redraw:
            capture.check(builds / name, frames / f"{name}.check.log")
        else:
            capture.build(out, "demo", name, [f"examples/demo/changes/{k}.toml" for k in changes])

    def still(name, label):
        capture.draw(builds / name, frames / f"{label}.png", frames / f"{label}.log",
                     size=(1280, 720), fov=FOV, sun=SUN, eye=GALLERY_EYE, at=GALLERY_AT)

    n = len(KNOBS) + 1
    step = (ARC[1] - ARC[0]) / (n * per)                  # degrees a frame
    states = []
    for k in range(n):
        name = "base" if k == 0 else f"s{k}"
        prepare(name, [x for x, _ in KNOBS[:k]])
        a0 = ARC[0] + k * per * step
        count = per + (fade if k < n - 1 else 0)
        capture.draw(builds / name, frames / f"{name}_%03d.png", frames / f"{name}.log", size=SIZE,
                     fov=FOV, sun=SUN, orbit=(*ORBIT, a0, a0 + count * step, count))
        m = capture.measure(out, builds, name)
        table, line = line_of(KNOBS[k - 1][0]) if k else (None, None)
        states.append({"name": name, "knob": KNOBS[k - 1][0] if k else None, "says": KNOBS[k - 1][1] if k else None,
                       "table": table, "line": line, "frames": count, "measures": m})
        print(f"timelapse: {name}: {m.get('buildings')} houses, {m.get('trees')} trees, {m.get('warnings')} warnings, "
              f"{(m.get('build_ms') or 0) / 1000:.0f} s", flush=True)
    # The gallery: each knob alone, on the same store, from one eye; and the base.
    gallery = []
    still("base", "g_base")
    for knob, says in GALLERY:
        name = f"k_{knob}"
        prepare(name, [knob])
        still(name, f"g_{knob}")
        table, line = line_of(knob)
        gallery.append({"knob": knob, "says": says, "table": table, "line": line, "measures": capture.measure(out, builds, name)})
        print(f"timelapse: gallery {knob}", flush=True)
    (out / "timelapse.json").write_text(json.dumps({
        "world": WORLD, "states": states, "gallery": gallery, "fade": fade, "per": per,
        "orbit": {"centre": ORBIT[:3], "radius": ORBIT[3], "height": ORBIT[4], "arc": ARC, "fov": FOV, "sun": SUN},
        "gallery_eye": {"eye": GALLERY_EYE, "at": GALLERY_AT}, **capture.source_info(),
        "store": "one: the states in order, then each knob alone; none --against",
    }, indent=1))
    print(f"timelapse: {out / 'timelapse.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
