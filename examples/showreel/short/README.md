# Via in 26 seconds

[Download the film · 720p, 24 fps, 16.5 MB](https://raw.githubusercontent.com/softmarshmallow/via/main/docs/reports/via.mp4) · [Browse the worlds](../../README.md)

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="../../../docs/reports/breakwater.webp">
  <img src="../../../docs/reports/film.webp" alt="The valley, meadow and dune ridge lead into a stone garden, an island harbour and a drive through Breakwater.">
</picture>

| Start | Source | Camera |
|---|---|---|
| 0 s | [Highwater](../../highwater/README.md) | Follow the inlet above the tree line in Blender. |
| 4 s | [Meadow](../../vegetation/moss_wall_native/meadow/README.md) | Move through the grass in Godot. |
| 6.75 s | [Sand sea](../../dunes/README.md) | Skim the ripples, then climb above the ridge. |
| 11.25 s | [Stone garden](../../masonry/garden/README.md) | Assemble the exported masonry in Blender. |
| 15 s | [Sunspire](../../sunspire/README.md) | Pass the viaduct on the way to the bell tower. |
| 18 s | [Breakwater](../../breakwater/README.md) | Cross the bridge and cut down to the avenue. |

The worlds supply terrain, models and placements. The film adds light, materials, camera paths, moving cars and a timed stone reveal. The edit shows the results of separate builds. It makes no claim about build time or game frame rate.

## Build the new worlds

Run in a fresh checkout with [libvia installed](../../../docs/install.md) and a Python 3.11+ environment active. Each builder writes a local asset pack, checks the compiled world and exports GLB files. Open those directly to explore the geometry. No rendering tools are required for this step.

```sh
s=examples/showreel/short
python examples/highwater/build.py runs/highwater
python examples/sunspire/build.py runs/sunspire
python examples/breakwater/build.py runs/breakwater
python "$s/verify.py" runs/highwater runs/sunspire runs/breakwater
```

## Render the film

The capture commands use a POSIX shell, Blender 5.3 with Cycles, Godot 4.7.2 with Forward+ and a display, a C++17 compiler for the sand renderer and FFmpeg with libx264. Put the tools on your path. Use new output directories and allow several gigabytes for the frames. Lighting and sampling can vary by device.

```sh
mkdir -p runs/shots
blender -b --factory-startup --python-exit-code 1 -P "$s/landscape.py" -- \
    runs/highwater/base runs/shots/valley --valley --width 1344 --samples 13
blender -b --factory-startup --python-exit-code 1 -P "$s/landscape.py" -- \
    runs/sunspire/base runs/shots/harbour --width 1536 --samples 20
blender -b --factory-startup --python-exit-code 1 -P "$s/city.py" -- \
    runs/breakwater/city runs/shots/city
sh "$s/meadow.sh" runs/shots/meadow
python examples/dunes/sand_sea.py runs/sand-sea
height=runs/sand-sea/native/fields/height.npy
python "$s/sand_flight.py" "$height" runs/shots/sand-close.mp4 --close
python "$s/sand_flight.py" "$height" runs/shots/sand-flight.mp4
PYTHONPATH=lib python examples/masonry/garden/garden.py --out runs/stone-garden
via pack check runs/stone-garden/pack.toml
VIA_LIB=lib via build runs/stone-garden/world.toml --out runs/stone-garden-built --store runs/stone-garden.store
via check runs/stone-garden-built
python engines/gltf/export.py runs/stone-garden-built --out runs/stone-garden.glb
blender -b --factory-startup --python-exit-code 1 -P "$s/render_assembly.py" -- \
    runs/stone-garden.glb runs/shots/garden
python "$s/cut.py" runs/shots runs/via.mp4
```

To make only the final eight seconds, render the city and use `python "$s/cut.py" runs/shots runs/breakwater.mp4 --city-only`. The full cut is 624 frames at 24 fps, 1280 × 720, silent.

## Rebuild the README images

Install the WebP tools `cwebp` and `img2webp`. The inline film preview plays at 12 fps. The valley loop compares 25 water levels in steps of 25 cm with a fixed camera. The harbour loop compares the two island positions.

```sh
python "$s/covers.py" runs/shots runs/media
python "$s/preview_film.py" runs/via.mp4 runs/media/film.webp
python "$s/sweep.py" runs/highwater runs/stills
for name in base wide; do
    blender -b --factory-startup --python-exit-code 1 -P "$s/landscape.py" -- \
        "runs/sunspire/$name" "runs/stills/$name" --width 1920 --samples 22 --still
done
python "$s/loops.py" runs/stills runs/media
```

To compare the city layouts, render both from the same high camera. Use the default city from the first step and a second build with a different downtown column.

```sh
python examples/breakwater/build.py runs/west --downtown -3
python "$s/verify.py" runs/highwater runs/sunspire runs/breakwater --west runs/west
blender -b --factory-startup --python-exit-code 1 -P "$s/city.py" -- \
    runs/breakwater/city runs/overview/east --overview --width 1600 --samples 20
blender -b --factory-startup --python-exit-code 1 -P "$s/city.py" -- \
    runs/west/city runs/overview/west --overview --width 1600 --samples 20
python "$s/loops.py" runs/overview runs/media --skyline
```

For the optional [town loop](../../demo/README.md), follow the town guide to fetch the Kenney kit and review the steps before granting trust. Keep `VIA_LIB` set to the checkout's `lib` directory.

```sh
python "$s/town.py" runs/town
python "$s/encode_town.py" runs/town/frames runs/town
```
