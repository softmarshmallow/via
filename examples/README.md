# Via example gallery

Start with [Ford](ford/README.md) for a small build, [the village](example/README.md) for an editable project or [the town](demo/README.md) for a visual comparison. All paths in this guide start at the repository root. [Install the compiler](../docs/install.md) first.

[![Five edits to the same town seen from one Godot camera](../docs/reports/town.webp)](demo/README.md)

[Watch six worlds in 26 seconds](showreel/short/README.md) · [Build the worlds and film your own cut](showreel/short/README.md#build-the-new-worlds)

## Run a world

For most directories containing `world.toml`, substitute the directory name below. Review the programs and code folders listed by `via trust` before consenting. Steps run as your user. Ford and the saved Basin build can be tried without trust.

```sh
name=glade
via trust "examples/$name/world.toml"
via build "examples/$name/world.toml" --out "build/$name"
via check "build/$name"
```

A file edit uses a checkout-relative path such as `--change examples/glade/changes/by_cause.toml`. An inline edit uses its name, as in `--change downstream`. Review trust again with the same edit when it changes the steps. Pass `--against build/glade` to compare against a base build. Read `diagnostics.json` for warnings and `changes.json` for affected placements.

`via check` checks the build directory. The per-example measures examine design choices such as slope, access and clearance. The [Godot reader](../engines/godot/README.md) adds rendered views and walking probes. Some studies have their own authoring command or use optional assets. Follow the linked recipe in those cases.

## First three worlds

| Guide | Try this | Inspect |
|---|---|---|
| [Ford](ford/README.md) | Move one crossing downstream. | Compare the [plans](../docs/reports/ford.svg) and the cottage's bearing. |
| [Glade](glade/README.md) | Compare two ways to place groups of trees. | Look along the lane and around the water. |
| [Village in a hollow](example/README.md) | Add a cottage and inspect the project's own lint. | Check which trees disappear and which steps rerun. |

[![The village in a hollow, river and farm plots](../docs/reports/hollow.jpg)](example/README.md)

## Larger examples and authoring tools

| Guide | How to explore it |
|---|---|
| [Highwater](highwater/README.md) | Raise a mountain inlet. Compare the two shorelines and forest boundaries. |
| [Sunspire](sunspire/README.md) | Move an island and extend the viaduct joining the harbour to the church. |
| [Breakwater](breakwater/README.md) | Move downtown across an elevated expressway. Inspect the city at street level. |
| [Town](demo/README.md) | Fetch the optional kit once. Bend the street and measure the frontage. |
| [Realm](realm/README.md) | Read the [player map](../docs/reports/realm-map.png) alongside the three settlements and routes. |
| [Atlas](atlas/README.md) | Inspect 13 world imports, chunk budgets and seams. Read the placement warnings before reusing a district. |
| [Caverns](caverns/README.md) | Build a vault and a cleft with `via-cavern`. Remove the ramp and check that the two paths disconnect. |
| [Masonry](masonry/README.md) | Start with staggered courses, then compare [sloping walls](../docs/reports/masonry-grade.png) and the [stone garden](masonry/garden/README.md). |
| [Vegetation](vegetation/README.md) | Place a single oak or compare [climbers around an opening](../docs/reports/vegetation-climber-window.jpg) after an edit. |
| [Showreel](showreel/README.md) | Render a sequence of worlds with Godot and assemble a film with FFmpeg. The guide lists the source of each shot. |

[![Stone garden with a fitted window on sloping ground](../docs/reports/stone-garden.png)](masonry/garden/README.md)

## Land and water

| Guide | What to change or inspect |
|---|---|
| [Basin](basin/README.md) | Load a saved erosion result without running the model, then compare a local run. |
| [Massif](massif/README.md) | Change the seed and find the barn that ends up too far from the road. |
| [Relief](relief/README.md) | Swap the 16-bit survey for its 8-bit copy and inspect the terraces. |
| [Vale](vale/README.md) | Move a mountain road and inspect the limit on terrain edits. |
| [Dunes](dunes/README.md) | Use the Python builder to vary sand supply and wind separately. Compare [surface ripples](dunes/review/wind-ripples.jpg). |
| [Rock](rock/README.md) | Use the authoring script to switch between continuous beds, jointed faces and finite outcrops. |
| [Coast](coast/README.md) | Follow the harbour route under a headland and check the ramp connection. |

[![Sand sea viewed from a crest](dunes/review/sand-sea.jpg)](dunes/README.md)

## Joining worlds

| Guide | What to change or inspect |
|---|---|
| [Border](border/README.md) | Follow a terrain join between two regions. |
| [County](county/README.md) | Move a settlement on a parent landscape and follow its named exit. |
| [Strait](strait/README.md) | Compare a single island with its imported placement and crossing. |

## Settlements

| Guide | What to change or inspect |
|---|---|
| [City](city/README.md) | Inspect the old district's relief warnings, road hierarchy and lots held back. |
| [College](college/README.md) | Follow connections between courts on a hill. |
| [Market](market/README.md) | Follow the street uphill and compare the ground beneath each frontage. |
| [Monastery](monastery/README.md) | Compare the level courtyard with the surrounding gorge. |
| [Quay](quay/README.md) | Follow the gate and waterfront on sloping terrain. |
| [Townland](townland/README.md) | Check the relationship between three districts and the river. |
| [Station](station/README.md) | Inspect the lighthouse interior and its exterior approach. |

## Asset kits

| Guide | What to change or inspect |
|---|---|
| [Block](block/README.md) | Compare twelve buildings made with the same kit around a block. |
| [Borrowed](borrowed/README.md) | Fetch and verify an optional CC0 kit. This also supplies High Street and Town. |
| [Court](court/README.md) | Inspect where the roofs meet over a timber courtyard. |
| [High Street](high_street/README.md) | Inspect the [street sheet](../docs/reports/high_street-sheet.png) and the imported kit's frontage. |
| [Temple](temple/README.md) | Compare the column spacing with the [podium](../docs/reports/temple-sheet.png). |
| [Village](village/README.md) | Check how timber buildings meet an uphill street. |
| [Works](works/README.md) | Follow the pipe between two [modular buildings](../docs/reports/works-sheet.png). |

## Test fixtures

[Kit](kit/README.md) exercises fit regressions. [Linear spans](linear-spans/README.md) checks a gap under a continuous overhead wire. The `pistol` and `sidearm` directories are historical object fixtures retained for regression coverage.
