# Via

**A world compiler for games.** Describe terrain, routes, buildings and vegetation in TOML. Via builds a directory of geometry, fields and placements that a game engine can load. Change a street and the houses follow it. Keep a stream fixed and move the crossing along it.

[Install](docs/install.md) · [Example gallery](examples/README.md) · [Godot loader](engines/godot/README.md) · [Python SDK](sdk/python/README.md) · [Specification](docs/README.md)

[![Two Godot renders from the same camera. The straight street on the left bends on the right, changing frontage and tree cover.](docs/reports/street-bend.jpg)](examples/demo/README.md)

The [street edit](examples/demo/changes/bend.toml) changes one path. The town goes from 54 houses to 53. The [example](examples/demo/README.md) measures how the houses turn, whether doors face the street and where trees can still grow. Both views use the same camera and the optional Kenney building kit.

## Install

Use Python 3.11 or newer in an activated virtual environment. When the matching preview wheel is available from your package index, install the compiler and [Python SDK](sdk/python/README.md) together.

```sh
python -m pip install libvia==1.0.0a0
python -c "import via; print(via.runtime_path())"
via --version
python -m via --version
```

The wheel targets macOS 11+, Windows and Linux with glibc 2.28+, each on x64 and ARM64. Pip installs NumPy. The package provides `via`, the `via-terrain` worker and the `via-cavern` authoring tool. The wheel and compiler have separate version numbers.

If pip finds no matching preview, check for a [portable archive](docs/install.md#portable-archives) with Python included or [build from source](docs/install.md#building-from-source).

## Try a first edit

From a new, writable directory, copy the bundled Ford example and move its crossing downstream. These commands work in a POSIX shell or PowerShell.

```sh
python -c "from pathlib import Path; import shutil, via; shutil.copytree(via.runtime_path() / 'examples/ford', Path('ford'))"
via build ford/world.toml --out build/ford
via check build/ford
via build ford/world.toml --change downstream --against build/ford --out build/ford-downstream
via check build/ford-downstream
```

With a portable archive or a source checkout, skip the copy and use `examples/ford/world.toml` from its root. The [installation guide](docs/install.md) shows where to find the libraries and Godot reader.

This example needs no model download or engine editor. On a fresh install the optional lint step reports `protocol.untrusted_skipped`. Via can still build and check the result. A trusted step runs local code with your permissions. Inspect the listed programs and code folders before granting trust in a [world that uses steps](spec/protocol.md).

In [Ford](examples/ford/world.toml), the two lanes meet at a point along the stream. The cottage sits 60% of the way along the west lane, 12 m from its centre. The downstream edit changes just the crossing's position.

```toml
[change.downstream.feature.ford]
on = { ref = "beck", t = 0.8 }
```

[![Plans from the two builds. The stream stays put. Both lanes turn to meet the new crossing and the cottage moves with its lane.](docs/reports/ford.svg)](examples/ford/README.md)

The crossing moves 63.9 m in plan and the cottage moves 39.8 m. The [walkthrough](examples/ford/README.md) shows how to redraw these plans, compare eye-level views and try a larger building.

## Explore the examples

| [Masonry on a slope](examples/masonry/garden/README.md) | [Wind and sand supply](examples/dunes/README.md) |
|---|---|
| [![Ruined stone windows in a garden](docs/reports/stone-garden.png)](examples/masonry/garden/README.md) | [![Crests across a sand sea](examples/dunes/review/sand-sea.jpg)](examples/dunes/README.md) |
| Vary courses, openings and fitted stonework. | Compare landforms with wind and sand supply controlled separately. |

The [example index](examples/README.md) separates small worlds, multi-world builds, authoring tools and test fixtures. Try [stacked cave paths](examples/caverns/README.md) to test collision or [Atlas](examples/atlas/README.md) to inspect 13 imports, streaming budgets and seams.

## Use the build

- **Godot 4.7.2** — [load a scene, stream chunks or compare two builds](engines/godot/README.md). The loader runs in the editor and at runtime.
- **Other tools** — read the [build directory](spec/build.md) directly. For a static preview from a source checkout, run `python3 engines/gltf/export.py build/ford --out build/ford.glb`. The GLB omits the editable rules and runtime streaming behavior. An Unreal integration remains a design proposal.
- **Custom rules** — add a kind in a [library](docs/layers.md) or write a generate or lint step with the [Python SDK](sdk/python/README.md). The [worked project](examples/example/README.md) uses both.

Pin a release or commit for projects that depend on exact output. The [conformance suite](tools/conformance/README.md) checks reproducibility and diagnostics. A valid build can still report placement warnings. Review the affected views and set project limits with `--fail-on CODE`.

[Documentation](docs/README.md) · [llms.txt](llms.txt) · [Open work](TODO.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE) · [Asset credits](ASSETS.md)
