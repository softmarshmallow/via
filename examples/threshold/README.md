# Two lofts and one bridge

The dyer and printer are independent places, with a 3 m approach inside
each. Build each alone and retain its lint. The ward answers the dyer and
offers its own exit. The district imports only the ward and the printer.
Its ranked join layer answers both exits at an agreed clear width. The
market sign belongs to a third party. A change to it touches neither exit.

Test a missing answer, mismatched width and explicit end. With both answers
correct, lift the dyer's floor, turn and move the printer, and move the sign
onto the bridge and away. Check actual level and direction at each end,
the complete itinerary and the named obstacles. Undo each change. A
separately inhabited bridge would own its interior and offer two exits.
Here only the crossing needs an owner. There is no third settlement.

## Run in a clean copy

Use Python 3.12 with `libvia==1.0.0a3` and Godot 4.7 on PATH.
This folder is the entire example. From a copy, review the worlds,
local kind defaults, [child lint](steps/lint.py), [host](check.py) and
[Godot binding](crossing.gd) before granting local trust. To test a development build,
set `WHEEL` to its full path.

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python "${WHEEL:-libvia==1.0.0a3}"
out=$(mktemp -d)
.venv/bin/python -IB check.py --trust --display --out "$out/lofts"
```

Use a fresh output folder outside the source. The check runs in a temporary
copy with a separate trust profile. Omit `--display` for build and geometry
only. Use `--walk` for headless motion. Display mode also walks. See
`summary.json`, the individual build folders, `walk.log` and paired PNGs.
With Bellport's report, pass the loft output folder to `spatial_views.py`
using `--bridge`.

## What changed

- Each child publishes a `sill` with 1.6 m width. The ward answers
  `house.sill` and exposes `porch`. The district joins `west.porch` to
  `east.sill` in the higher ranked [join layer](join.toml). Only direct
  imports owe the district answers. Check the children's own
  `diagnostics.json` and `meets.json`. Their lints do not run in the parent.
- `forgotten.toml` leaves both exits unanswered. `mismatch.toml` answers
  at 1.2 m. Expect two errors for each. `end.toml` ends both without a deck.
- [world.toml](world.toml) moves and turns the printer with `turn`.
  Its new normal faces north. `lift` raises the dyer from 3 to 3.45 m.
  Width still agrees. Inspect the sill offset separately from the first
  body hit against the planned level. Going down that step and going up it
  produce different results.
- `block` moves the hanging sign over the deck. Its underside is 1,380 mm
  above a crossing that reserves 2,100 mm. The capsule passes. `away` moves
  the same fixture clear. Compare old and new bounds under `changed`.
  Each edit starts from the original and must restore its identity.

The district binds the delivered positions and attributes to a small set
of axial boxes. Only eastward spans are supported. The host checks both
approaches and the full crossing in world millimetres, then Godot binds
the same boxes for a separate capsule test. The sign has no collider.
Two camera positions inside the turned jamb are explicitly skipped.
These are schematic views. No automatic joint across imports, host lint
inheritance or arbitrary mesh coverage is assumed.
