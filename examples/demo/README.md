# Move a street and rebuild a town

Bend the high street. Via turns the houses to face it, levels their plots and recalculates tree cover.

![Five edits to the town, starting with a bend in the high street](../../docs/reports/town.webp)

The [loop](../showreel/short/README.md#rebuild-the-readme-images) shows six builds from one Godot camera. It starts with the original town and applies `bend`, `city`, `forest`, `river` and `pines` in order. The first edit takes the town from 54 houses to 53.

[Watch the fixed-camera sweep](../../docs/reports/demo-sweep.mp4) or
[watch eight edits accumulate](../../docs/reports/demo-timelapse.mp4).
These are recorded runs. The scripts below read the counts and timings for
new pictures from your own builds.

## Build and check a street bend

[Install Via](../../docs/install.md) and run these commands from the checkout
root with Python 3.11 or newer. This example uses the optional
[Kenney Modular Buildings 2.1 kit](../borrowed/README.md#fetching-the-kit)
(CC0). Fetch it once or pass `--zip path/to/archive.zip` to the fetch script.
The script verifies the pinned SHA-256 before extraction.

```sh
export VIA_LIB="$PWD/lib"
python3 examples/borrowed/fetch.py
via pack check examples/demo/packs/demo.toml
via trust examples/demo/world.toml
```

Review the listed Python steps before granting trust. The next commands
build the [base world](world.toml) and then change only the
[high street path](changes/bend.toml). Both builds share a store.

```sh
via build examples/demo/world.toml --out build/demo --store build/demo.store
via check build/demo
python3 examples/demo/measure.py build/demo --world examples/demo/world.toml \
    --run build/demo.run.json --check base

via build examples/demo/world.toml --change examples/demo/changes/bend.toml \
    --out build/demo-bend --store build/demo.store
via check build/demo-bend
python3 examples/demo/measure.py build/demo-bend --base build/demo \
    --run build/demo-bend.run.json --check knob_bend
```

The straight street gives 54 houses. The bend gives 53, with 44 turned
off the axes. Check that every door faces a street, building overlap is zero
and trees stay off house plots. Omit `--check NAME` to see all measures as
JSON. [The measurement file](expect.toml) also records the reference machine
and timing bands. Budget several minutes per build on a laptop.
The build and measurements run without Godot.

## The knobs

Each [change file](changes/) sets one key. The gallery applies each change
independently, starting from the base world.

![Eleven views of the base and ten independent edits](../../docs/reports/demo-knobs.png)

| Edit | New value | Owner |
|---|---|---|
| [Widen the stream](changes/river.toml) | `width = 22` | `feature.stream` in [world.toml](world.toml) |
| [Move the high street](changes/north.toml) | `path = [[45, 165], [435, 165]]` | `feature.high_street` |
| [Bend the high street](changes/bend.toml) | `path = [[45, 110], [240, 150], [435, 110]]` | `feature.high_street` |
| [Widen the houses](changes/grand.toml) | `widths = [3]` | `step.rows.params` in [town.toml](layers/town.toml) |
| [Raise the roofs](changes/city.toml) | `heights = [4, 5, 6]` | `step.rows.params` |
| [Raise the hills](changes/hills.toml) | `relief = 11` | `let` in [world.toml](world.toml) |
| [Thicken the woods](changes/forest.toml) or [thin them](changes/farmland.toml) | `woods = 0.35` or `woods = -0.35` | `let` |
| [Change species](changes/pines.toml) | `assets = ["s_tree_pine"]` | `scatter.woods` in [growth.toml](layers/growth.toml) |
| [Reseed](changes/seed.toml) | `seed = 7` | [world.toml](world.toml) |

Compare [the masonry example](../masonry/README.md#visual-grade-wall-fixture)
to see how courses and coping follow a slope. This town uses level plots.
The bend leaves gaps between rows where two plots cannot share ground.
Moving the street beyond y = 165 can bring a house into the lane's first lot.

## Capture your own comparison

Use Godot 4.7.2 with a display and Forward+ support. Install FFmpeg with
libx264 and Pillow 10.1 or newer in your Python environment. The scripts
find `via` and `godot` on PATH or use the executable paths in `VIA` and
`GODOT`. They run the [showcase scene](../../engines/godot/showcase.gd)
with a low western sun and a fixed lighting setup.

```sh
python3 -m pip install 'Pillow>=10.1'
python3 examples/demo/sweep.py build/sweep
python3 examples/demo/compose.py build/sweep
```

The sweep builds nine positions from y = 125 to 165 in 5 m steps. It builds
the comparison pair first, then the intervening positions. Look for
`hero.png`, `sweep.mp4` and `sweep.gif` in `build/sweep`. For just the two
endpoints, run the sweep with `--step 40` in a fresh output folder.

```sh
python3 examples/demo/timelapse.py build/tl
python3 examples/demo/compose.py build/tl
```

The timelapse builds nine cumulative states and ten separate edits. It
writes `gallery.png`, `timelapse.mp4`, `timelapse.gif` and the numbered
frames for the [showreel](../showreel/README.md). Both captures require an
empty destination. Each build and render keeps a log beneath it. To recapture
a completed timelapse from the same builds, run
`python3 examples/demo/timelapse.py build/tl --redraw` and pass the fresh
subfolder it prints to `compose.py`.
