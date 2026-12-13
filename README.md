# Via

**A world compiler for games.** Describe a world in TOML. Via turns it into terrain, geometry and object placements your game can load. Bend a street and the houses along it turn to face the new road.

[PyPI](https://pypi.org/project/libvia/) · [Quickstart](#move-a-crossing) · [Gallery](examples/README.md) · [Godot](engines/godot/README.md) · [Python SDK](sdk/python/README.md) · [Docs](docs/README.md)

```sh
python -m pip install libvia
```

Run this in a Python 3.11+ virtual environment. **Use `via` in the terminal and `import via` in Python.** The package includes the native compiler, terrain worker, Python SDK, libraries, Godot loader and a sample world. Pip installs NumPy automatically.

[![A straight street and a bent street seen from the same Godot camera. The houses turn and the tree cover changes.](docs/reports/street-bend.jpg)](examples/demo/README.md)

[Moving the high street 40 m north](examples/demo/changes/bend.toml) takes this town from 54 houses to 53. Via fits each plot to the new street and recalculates where trees can grow. [See how the town works](examples/demo/README.md) or [watch eight edits](docs/reports/demo-timelapse.mp4). This scene uses the optional Kenney building kit.

## Move a crossing

**Ford** has a stream, two lanes and a cottage. Move the crossing and both lanes follow it. Everything you need ships with Via. Run these commands in an empty folder.

```sh
python -c "import via, shutil; shutil.copytree(via.runtime_path() / 'examples/ford', 'examples/ford')"
via build examples/ford/world.toml --out build/ford
via check build/ford
via build examples/ford/world.toml --change downstream --against build/ford --out build/moved
via check build/moved
python examples/ford/plot.py build/ford build/moved build/ford.svg
```

> If you see `protocol.untrusted_skipped`, Via skipped an optional check. You can continue. [Review a world's steps](spec/protocol.md#7-trust) before granting permission to run its code.

Open **`build/ford.svg`** in a browser. The crossing moves 63.9 m on the map. The cottage moves 39.8 m to stay 12 m from the west lane.

[![Ford before and after the edit. Both lanes meet the crossing farther south, and the cottage follows the west lane.](docs/reports/ford.svg)](examples/ford/README.md)

The second build applies this change from [world.toml](examples/ford/world.toml). It moves the crossing from 55% to 80% of the way along the stream.

```toml
[change.downstream.feature.ford]
on = { ref = "beck", t = 0.8 }
```

In `examples/ford/world.toml`, change `t = 0.8` to `t = 0.3`. Rerun the last three commands and reopen the SVG. Inspect `build/moved/changes.json` to see which features moved.

## Explore the examples

| [Masonry on a slope](examples/masonry/garden/README.md) | [Wind and sand supply](examples/dunes/README.md) |
|---|---|
| [![Ruined stone windows in a garden](docs/reports/stone-garden.png)](examples/masonry/garden/README.md) | [![Crests across a sand sea](examples/dunes/review/sand-sea.jpg)](examples/dunes/README.md) |
| Vary courses, openings and fitted stonework. | Compare landforms with wind and sand supply controlled separately. |

Explore [stacked cave paths](examples/caverns/README.md) to test collision or [Atlas](examples/atlas/README.md) to inspect 13 connected worlds and their seams. The [gallery](examples/README.md) lists the files and assets each example needs.

## Use your world

- **Godot 4.7.2** · [Install the included loader](docs/install.md#files-in-the-wheel) to open a build in the editor or [stream chunks at runtime](engines/godot/README.md).
- **Python** · [Write a step](sdk/python/README.md) to generate features or check a rule, such as the maximum grade of a road.
- **Other engines** · Read the [build directory](spec/build.md) for terrain fields, geometry and object placements.

## Installation details

[libvia on PyPI](https://pypi.org/project/libvia/) is available for macOS 11+, Windows and Linux with glibc 2.28+, each on x64 and ARM64. The current release is an alpha. Pin `libvia==1.0.0a0` to reproduce this example.

Run `python -m via --version` to check the compiler in your Python environment. The compiler and the Python package have separate version numbers. See the [installation guide](docs/install.md) for other setups.

[Documentation](docs/README.md) · [llms.txt](llms.txt) · [Open work](TODO.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE) · [Asset credits](ASSETS.md)
