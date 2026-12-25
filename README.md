# Via

**A world compiler for games.** Describe a world in TOML. Via builds the terrain, geometry and object placements your game can load.

[**Watch the film · 26s**](examples/showreel/short/README.md) · [Quickstart](#move-a-crossing) · [Make props](#make-the-props-too) · [Gallery](examples/README.md) · [Godot](engines/godot/README.md) · [Python SDK](sdk/python/README.md) · [Docs](docs/README.md)

```sh
python -m pip install libvia==1.0.0a3
```

Use Python 3.11+ in a virtual environment. One install gives you the native compiler, terrain worker, libraries, Godot loader, Python SDK and two tools for making props. Run `via` in the terminal or `import via` in Python.

<a href="examples/showreel/short/README.md">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/reports/valley.webp">
    <img src="docs/reports/film.webp" alt="The valley, meadow and dune ridge lead into a stone garden, an island harbour and a drive through Breakwater." width="100%">
  </picture>
</a>

[**Six worlds in 26 seconds**](examples/showreel/short/README.md) · Each world is a separate Via build. The film adds light, materials and camera paths. Start with [**Highwater**](examples/highwater/README.md), where one edit raises the water 6 m and Via redraws the shoreline.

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

## Make the props too

<a href="examples/README.md#author-a-standalone-prop"><img src="docs/reports/props/gallery.webp" alt="A hand mill, locomotive, cathedral, sailing ship, typewriter, motorcycle, deep sea hunter, camera, tea shop, excavator, guitar and suit of armour, all drawn in Python." width="100%"></a>

Each of these is a Python drawing that comes with Via. Change a number, run it again and you have a new glTF model. No modelling program, and no world needed.

| [**Via Craft** · Lengthen the crank](examples/craft/README.md) | [**Via Appearance** · Cut the painted rail](examples/appearance/rail/README.md) |
|---|---|
| <a href="examples/craft/README.md"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/reports/props/crank-still.webp"><img src="docs/reports/props/crank.webp" alt="The crank of a hand mill grows by 45 mm and its grip travels with it. Then a walnut barrel replaces the dark grip."></picture></a> | <a href="examples/appearance/rail/README.md"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/reports/props/rail-still.webp"><img src="docs/reports/props/rail.webp" alt="A teal rail loses 84 mm, turns red and changes from walnut to ash. Its scratches stay lined up with the original above."></picture></a> |
| The grip follows the arm. The cabinet stays put. | Each scratch keeps its place on the wood that is left. Repaint the rail or draw it in ash and the marks are still there. |

**[Craft](spec/craft.md)** builds a prop from named parts in millimetres. Compare two versions part by part, and let the drawing check its joints at every level of detail. **[Appearance](spec/appearance.md)** keeps a finish editable. Paint wood in layers, or [send a surface's measurements to your own material](docs/sdk-workflow.md#hand-off-data-to-a-material-artist). Use either one alone or [paint a Craft part](docs/sdk-workflow.md#put-the-paint-on-a-craft-part).

```sh
python -c "import via, shutil; shutil.copytree(via.runtime_path() / 'examples/craft', 'craft')"
cd craft
python -m via.craft author.py build/mill
python -m via.craft author.py build/longer --reach 132
python changes.py build/mill build/longer
```

The last command lists what changed. The arm is longer and every part of the grip moved 22 mm. Open both `close.glb` files in a glTF viewer to see it. Then [try the other 23 drawings](examples/craft/USAGE.md#other-drawings) or [paint a rail](examples/appearance/USAGE.md). A world uses the result like any other [asset](spec/assets.md).

## Explore the examples

[Review a stair and its neighbours](examples/exchange/README.md) · Draw two levels, open one shop and test a gallery after every rail has gone. Use the checkout and libvia 1.0.0a3 for the build comparison.

[Open Saffron Passage in Bellport](examples/bellport/SAFFRON.md) · Connect a spice street to an upper workshop and a tea porch. Shorten a lease, then [compare a measured turn with the player's walk](examples/README.md#follow-one-question).

<a href="examples/breakwater/README.md">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/reports/breakwater.webp">
    <img src="docs/reports/downtown.webp" alt="Downtown moves from one side of the expressway to the other. The road grid and bridge stay put." width="100%">
  </picture>
</a>

[**Breakwater**](examples/breakwater/README.md) · Move downtown 660 m west. All 198 intersections stay in place. [See the street view](docs/reports/avenue.webp) or [rebuild the film](examples/showreel/short/README.md).

| [Sunspire · Move the island](examples/sunspire/README.md) | [Stone garden · Fit an arch](examples/masonry/garden/README.md) |
|---|---|
| <a href="examples/sunspire/README.md"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/reports/quay.webp"><img src="docs/reports/sunspire.webp" alt="The harbour moves west and the viaduct grows from four arches to six."></picture></a> | [![Open stone arches and tracery in a woodland clearing](docs/reports/cloister.webp)](examples/masonry/garden/README.md) |
| [**Meadow · Walk through the grass**](examples/vegetation/moss_wall_native/meadow/README.md) | [**Sand sea · Shape a dune ridge**](examples/dunes/README.md) |
| [![Grass at blade height beside a mossy boulder](docs/reports/meadow.webp)](examples/vegetation/moss_wall_native/meadow/README.md) | [![A crest winds through a field of smaller dunes](docs/reports/sand.webp)](examples/dunes/README.md) |

[Bend a town street](examples/demo/README.md) · [Test stacked cave paths](examples/caverns/README.md) · [Join 13 worlds](examples/atlas/README.md) · [All examples](examples/README.md)

## Use your world

- **Godot 4.7.2** · [Install the included loader](docs/install.md#files-in-the-wheel) to open a build in the editor or [stream chunks at runtime](engines/godot/README.md).
- **Python** · [Write a step](sdk/python/README.md) to generate features or check a rule, such as the maximum grade of a road.
- **Static glTF** · [Export a checked build to GLB](docs/install.md#export-a-static-glb) with the bundled exporter.
- **OpenUSD** · [Export the finished world](docs/install.md#export-an-openusd-stage) and open it in Blender. Keep your edits in a [layer of their own](spec/usd.md#7-layers-on-top), and they still land after the next build. This is newer than 1.0.0a3, so run it from a checkout for now.
- **Other engines** · Read the [build directory](spec/build.md) for terrain fields, geometry and object placements.

## Installation details

[libvia on PyPI](https://pypi.org/project/libvia/) is available for macOS 11+, Windows and Linux with glibc 2.28+, each on x64 and ARM64. The current release is an alpha. Pin `libvia==1.0.0a3` to reproduce this example.

Run `python -m via --version` to check the compiler in your Python environment. The compiler and the Python package have separate version numbers. See the [installation guide](docs/install.md) for other setups.

[Documentation](docs/README.md) · [llms.txt](llms.txt) · [Open work](TODO.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE) · [Asset credits](ASSETS.md)
