"""Draw two Ford builds at the same scale. Input coordinates come from the builds."""

import argparse
import json
from pathlib import Path

import numpy as np


def panel(build, title, left):
    features = json.loads((build / "features.json").read_bytes())["features"]
    rows = {row["name"]: row for row in features}
    data = build / "instances"
    names = (data / "names.txt").read_text(encoding="utf-8").splitlines()
    x, y, face = (np.load(data / f"{key}.npy", allow_pickle=False) / 1000 for key in ("x", "y", "face"))
    yield f'<g transform="translate({left} 0)">'
    yield f'<text x="0" y="17" font-size="10" font-weight="bold">{title}</text>'
    yield f'<text x="256" y="17" font-size="7" text-anchor="end">{len(names)} instances</text>'
    yield '<g transform="translate(0 220) scale(1 -1)" clip-path="url(#window)">'
    yield '<rect width="256" height="256" fill="#f1ecd9"/>'
    for key in ("beck", "lane_west", "lane_east"):
        row = rows[key]
        points = " ".join(f"{i},{j}" for i, j, _ in row["points"])
        colour = "#4390ad" if key == "beck" else "#c69b56"
        width = row["attrs"]["width"]
        yield f'<polyline points="{points}" stroke="{colour}" stroke-width="{width}" fill="none"/>'
    for name, i, j, angle in zip(names, x, y, face, strict=True):
        if name.startswith("trees#"):
            yield f'<circle cx="{i:.3f}" cy="{j:.3f}" r="2.45" fill="#48735b"/>'
        elif name == "cottage":
            yield (f'<rect x="-4" y="-3" width="8" height="6" fill="#a33623" stroke="#fff" '
                   f'transform="translate({i:.3f} {j:.3f}) rotate({-angle:.3f})"/>')
    i, j, _ = rows["ford"]["at"]
    yield f'<circle cx="{i}" cy="{j}" r="4" stroke-width="2" stroke="#122c36" fill="white"/>'
    yield '</g></g>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("downstream", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 548 240" width="1096" height="480"',
        ' font-family="system-ui, sans-serif" fill="#122c36">',
        '<title>Ford, before and after moving the crossing downstream</title>',
        '<defs><clipPath id="window"><rect y="14" width="256" height="180" rx="3"/></clipPath></defs>',
        '<rect width="548" height="240" fill="#faf9f5"/>',
        *panel(args.base, "Base", 12),
        *panel(args.downstream, "Downstream", 280),
        '<g font-size="8" transform="translate(16 223)">',
        '<circle r="3" fill="white" stroke="#122c36" stroke-width="1.5"/><text x="8" y="3">Crossing</text>',
        '<rect x="66" y="-3" width="8" height="6" fill="#a33623"/><text x="79" y="3">Cottage</text>',
        '<circle cx="136" r="3" fill="#48735b"/><text x="143" y="3">Tree</text>',
        '<path d="M180 0h12" stroke-width="3" stroke="#c69b56"/><text x="197" y="3">Lane</text>',
        '<path d="M238 0h12" stroke-width="4" stroke="#4390ad"/><text x="255" y="3">Stream</text>',
        '<path d="M436 -3v5h50v-5" fill="none" stroke="#122c36"/><text x="492" y="3">50 m</text>',
        '</g></svg>',
    ]
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
