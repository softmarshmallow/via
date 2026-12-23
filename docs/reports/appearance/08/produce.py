"""Run the two-cut drawing through the installed SDK. No material definitions."""

from hashlib import sha256
from pathlib import Path
import sys

import via


def main(dest):
    m = via.library("appearance.measure")
    t = via.library("appearance.transfer")
    # The drawing, paths and registration are all contained in this file.
    surface = m.Surface(source="two ash sections", revision=sha256(Path(__file__).read_bytes()).hexdigest(),
                        domain="paired end faces", frame="cut XY")
    basis = ((0, 0, 1), (1, 0, 0), (0, 1, 0))
    sections = {
        name: t.Section("timber", m.RigidFrame(basis, (x, 0, 0)), [(0, 100), (-80, 80), (-60, 60)])
        for name, x in [("end-a", 24.5), ("end-b", 27.5)]
    }
    roof = m.Cover(m.Rectangle((2, 0), (22, 60)), 500)
    paths = t.Paths([(-48, 0, 500), (-24, 0, 500), (0, 0, 500)], [1, 2, 1], [roof])
    probes = [(52.11, 32.11), (24, 42.125), (53, 0), (53.0004, 0), (53.85, 0.18)]
    for density in (1, 2):
        folder = dest / f"{density}x"
        grid = t.Grid((-80, -60), (160, 120), (160*density, 120*density))
        t.write(folder, surface, grid, coordinates=sections, visibility=paths,
                boundary=m.Rectangle((0, 0), (50, 30)), distance_range_mm=(-40, 60),
                margin_mm=3, probes_mm=probes)
        print(folder, t.margin_threshold(folder, 3), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
