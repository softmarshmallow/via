# Breakwater

A coastal city built around a double-pylon bridge. Follow the raised expressway past the palms, then look up from the avenue below.

[![Breakwater from the bay](../../docs/reports/breakwater.webp)](../showreel/short/README.md)

[Watch the film](../showreel/short/README.md) · [Camera and light](../showreel/short/city.py) · [Coast](coast.toml) · [City layout](build.py)

## Move downtown

Run from a checkout with [libvia installed](../../docs/install.md). Each command writes an editable world, a local model pack, a checked build and a `city.glb`. The default GLB is about 126 MiB.

```sh
python examples/breakwater/build.py runs/breakwater
python examples/breakwater/build.py runs/west --downtown -3
```

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="../../docs/reports/breakwater.webp">
  <img src="../../docs/reports/downtown.webp" alt="Downtown moves across the expressway while the bridge and mountains stay put." width="100%">
</picture>

The tallest tower moves from x = 264 m to x = −396 m. The surrounding lots get a new mix of heights. The road grid and coastline stay put.

![Street level between the towers](../../docs/reports/avenue.webp)

## What makes the city

- The example lays out 17 by 10 blocks. [Avenues](avenues.py) join 110 m street segments with 22 m intersections. Via places repeated sets of lights, palms and traffic in street coordinates.
- The [expressway](causeway.py) uses the same curve for its deck, footprint, supports and vehicles. It stands 18 m above the lower streets. Via's planar network counts 180 regions because the expressway divides ten blocks. Crossing in plan creates no ramp between levels.
- [Midtown](midtown.py) and [Towers](towers.py) provide nine models each. The default layout places 1,075 buildings, 198 intersections and 2,381 palms. [Curb](curb.py) adds shelters and street furniture to 127 segments.
- [Beach furniture](strand.py) fills the sand between the palms and the water. Each of the 12 lifeguard stations has a clear path to the sea.
- Via builds the coastal terrain, the street network, the elevated surface and the instance records. The [Blender pass](../showreel/short/README.md) uses the kit's palette for glass and lamp masks, then moves the exported vehicles along the through lanes.

This is an exterior scene for visual review. The GLB contains static placements. Traffic simulation, playable collision and interiors are outside this example.
