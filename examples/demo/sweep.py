"""Build, measure and render a sweep of the high street from one fixed camera."""

import argparse
import json
import sys
from pathlib import Path

if __package__:
    from . import capture
else:
    import capture

WORLD = "examples/demo/world.toml"
# One camera for every frame: from over the stream's far bank, south-east of the town, across it
# to the wooded hill (world metres). Ours, chosen by looking.
EYE, AT, FOV = (350, 25, 105), (235, 170, 10), 46
SUN = (255, 18)                      # bearing, elevation: a low sun from the west, long shadows
SIZE = (1920, 1080)
LINE = "path = [[45, {y}], [435, {y}]]"


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--from", type=int, dest="start", default=125)
    parser.add_argument("--to", type=int, default=165)
    parser.add_argument("--step", type=int, default=5)
    parser.add_argument("--base", type=int, default=125)
    parser.add_argument("--hero", type=int, default=165)
    args = parser.parse_args(argv[1:])
    if args.step <= 0:
        parser.error("--step must be positive")
    ys = list(range(args.start, args.to + 1, args.step))
    base_y, hero_y = args.base, args.hero
    if base_y not in ys or hero_y not in ys or base_y == hero_y:
        parser.error("--base and --hero must be different steps of the sweep")
    out = args.out.resolve()
    capture.fresh_output(out)
    for d in ("changes", "builds", "frames", "measures"):
        (out / d).mkdir()

    def draw(name, label, size):
        capture.draw(out / "builds" / name, out / "frames" / f"{label}.png", out / "frames" / f"{label}.log",
                     size=size, fov=FOV, sun=SUN, eye=EYE, at=AT)

    print(f"sweep: base, then {len(ys) - 1} steps of the high street's line", flush=True)
    steps = []
    # The hero's step is built straight after the base, so its numbers (what ran, what changed) are
    # ones the README comparison measures. The remaining positions follow in order.
    order = [base_y, hero_y] + [y for y in ys if y not in (base_y, hero_y)]
    for y in order:
        name = "base" if y == base_y else f"y{y}"
        changes = []
        if y != 125:
            ch = out / "changes" / f"{name}.toml"
            ch.write_text("# The one line the demo changes (docs/design/demo.md): the high street's path.\n"
                          f"[feature.high_street]\n{LINE.format(y=y)}\n")
            changes.append(ch)
        capture.build(out, "demo", name, changes)
        draw(name, name, SIZE)
        m = capture.measure(out, out / "builds", name)
        steps.append({"y": y, "name": name, "line": LINE.format(y=y), "measures": m})
        print(f"sweep: y = {y}: {m.get('buildings')} houses, {m.get('trees')} trees, {m.get('warnings')} warnings, "
              f"{(m.get('build_ms') or 0) / 1000:.0f} s", flush=True)
    # The hero: the base and one step, large, from the same camera.
    draw("base", "hero_before", (2400, 1350))
    draw(f"y{hero_y}", "hero_after", (2400, 1350))
    (out / "sweep.json").write_text(json.dumps({
        "world": WORLD, "line": LINE, "base": base_y, "hero": hero_y, "steps": steps,
        "camera": {"eye": EYE, "at": AT, "fov": FOV, "sun": SUN, "size": SIZE},
        **capture.source_info(), "order": order,
        "store": "one, every build on it in `order`: the base, the hero's step, the others; none --against",
    }, indent=1))
    print(f"sweep: {out / 'sweep.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
