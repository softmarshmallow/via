# Highwater

One water level controls a mountain inlet, the gravel at its edge and the lower limit of the forest.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="../../docs/reports/valley.webp">
  <img src="../../docs/reports/highwater.webp" alt="A river widens across the valley and replaces a stand of trees at the bend." width="100%">
</picture>

From a checkout with [libvia installed](../../docs/install.md), run the following in a fresh output directory.

```sh
python examples/highwater/build.py runs/highwater
```

Open `runs/highwater/base.glb` and `runs/highwater/flood.glb` in a glTF viewer. In [valley.toml](valley.toml), try a smaller rise and rerun with a new output name.

```toml
[change.flood.let]
level = 6
```

The height field stays identical. The number of grid points under water rises from 11,380 to 21,301. The habitat and shore masks change the count of trees, scrub and rocks from 7,747 to 4,792. Each view represents established vegetation at that water level.

[Forest](forest.py) builds five plant models. The [pack builder](build.py) adds three boulders using the rock planner. Via applies the field and scatter rules. The [film](../showreel/short/README.md) renders 25 builds in Blender with light, mist and a water material that reads the compiled depth. The exported GLBs use a simple water surface.

The example compares two independent stores with `--against`. The first alpha can reuse a stale feature attribute when a referenced `let` changes. See [open graph work](../../TODO.md#specgraphmd).
