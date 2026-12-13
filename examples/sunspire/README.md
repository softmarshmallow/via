# Sunspire

Move the harbour twenty metres west and watch two stone arches fill the gap.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="../../docs/reports/quay.webp">
  <img src="../../docs/reports/sunspire.webp" alt="Four arches become six as the smaller island moves west. The church stays put." width="100%">
</picture>

Run from a checkout with [libvia installed](../../docs/install.md).

```sh
python examples/sunspire/build.py runs/sunspire
```

Compare `base.glb` and `wide.glb` in the output folder. Both include the buildings and a plain sea surface. To try a fifth arch, change the edit in [islands.toml](islands.toml) to `at = [-60, 0]` and choose a fresh output path. Use whole 10 m bays.

```toml
[change.wide.feature.quay]
at = [-70, 0]
```

The harbour is a set of 25 items. Its origin, the island's height formula and the start of a Via viaduct all use the same quay. The eastern end stays at x = −10 m. A run repeats the arch model at 10 m intervals. The original edit changes the instance count from 155 to 157.

[Architecture](architecture.py) and [scenery](scenery.py) supply the meshes. [Build](build.py) writes the kit and placements. [Film the scene](../showreel/short/README.md) to add the depth-coloured sea and tilt-shift camera.
