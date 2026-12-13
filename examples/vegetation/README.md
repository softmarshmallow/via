# Ruin garden

For a standalone model with no surrounding scenery, start with the
[reference broadleaf](#reference-broadleaf).

Bake a tree on a slope, grow a shoot between two rocks, and lead a second
shoot through the open window of a ruined wall. The garden is a standalone
Via example with procedural geometry, named obstacles and fixed viewpoints.

Compare the contact and silhouettes in each view with the [real-world photographs and matching native views](REFERENCES.md).

![Ruin garden from the overview camera](../../docs/reports/vegetation-garden.jpg)

## Run

From the Via root, build the CLI and the terrain tool once. Use Python 3.11 or
newer for the example and its tests. Native captures use the Godot version
listed in `engines/godot/GODOT_VERSION` and a working graphical session.

```sh
cargo build -p via-cli -p via-terrain
VIA_BIN="$PWD/target/debug/via" PYTHONPATH=lib:sdk/python python3 -B examples/vegetation/demo.py --out runs/vegetation --review
```

Use `GODOT` to choose a particular Godot executable. The default run bakes
and checks the packs and worlds. Pass `--review` for the native images or
`--source-only` for the generated meshes and source checks. Each invocation
prints a new output directory. Open its `report.md` for the comparison and
fixed views. `report.json` contains timings, measurements, build identities
and geometry digests.

| Variant | What to look at |
| --- | --- |
| `base` | Use `basal_side` to read the tree from its contact with the slope through its low bend. Use `wall_growth` for the hanging ivy tips and `moss_ledge` for the cushions rolling over a stone ledge and the fern growing from the adjoining joint. The flat-ground control uses the same tree seed. |
| `slope-flat` (native review) | Compare `slope_profile` in `base` and `slope-flat`. The camera and tree seed are identical. Levelling the soil at the root removes the downhill sweep. The selected specimen samples grade and downhill direction over its root footprint. |
| `rock-moved` | Use `rock_root` for the root flare, `rock_gap` at eye level, and `rock_throat` for passage from above. Follow the shoot from the rooted base into the cleft and look for a fresh tip beyond it. A 120 mm stem passes through a 300 mm gap and stops before the rocks when the gap narrows to 80 mm. |
| `window-closed` | Compare `aperture` with the base. Use `aperture_growth` and `aperture_exit` to see the sill crossing and distal fork from opposite sides. The required branch route fails when the opening is filled. The diagnostic records its branch, host and location. The separate `preview/` shows the accepted prefix. |
| `mosaic` | Compare `overview` and `downhill` with the base. Overlapping faceted leaf clusters replace the crowns of the two foreground trees. Both retain their original woody geometry. |
| `grove-256` | Check the build manifest for 256 scattered tree placements sharing one model file. |

In the comparison below the left column shows the base. From top to bottom, the right column shows mosaic crowns, the narrowed rock gap and the closed window.

![Fixed-view foliage, rock gap and window comparisons](../../docs/reports/vegetation-comparison.jpg)

The camera poses, field of view, lighting and render size are fixed across
the four garden variants. Contact and clearance checks read the emitted GLB
triangles independently of the growth input. The source tests also bake the
same tree and world into fresh directories and compare the resulting bytes.
The size and timings in the report describe the local build and capture.

```sh
VIA_BIN="$PWD/target/debug/via" PYTHONPATH=lib:sdk/python python3 -B -m unittest discover -s examples/vegetation
```

## Reference broadleaf

The installed `broadleaf` pack provides a seven-metre, open-grown oak with
a low fork, scanned bark and masked foliage. Its shape takes cues from
[summer and winter photographs of a pedunculate oak](https://naturescalendar.woodlandtrust.org.uk/what-we-record-and-why/species-we-record/trees/oak-pedunculate/).
Select `pack = "broadleaf"` in the world and place `tree_oak`. The
[single-tree world](broadleaf_world.toml) is a complete example.

```sh
via build examples/vegetation/broadleaf_world.toml --out build/broadleaf
```

In a source checkout set `VIA_LIB="$PWD/lib"` when using a development binary.
The shipped specimen includes its textures and requires no authoring tools.
Its footprint covers the trunk. A game can supply a trunk collider and distance
models for its camera and target hardware.

If a world already uses a custom pack, copy `broadleaf/tree_oak.glb` under
that pack's model root and copy the [asset entry](../../lib/packs/broadleaf.toml)
into its manifest. Set `file` to the copied model's relative path, declare
the `plant/tree` taxon if needed, then run `via pack accept path/to/pack.toml`.
Replacing an existing oak entry in full also replaces its old distance-model bindings.

![Stock oak, trunk and low fork from the built-in pack](../../docs/reports/broadleaf-bark.jpg)

The near view shows the [baked branch junction](../../spec/vegetation.md#bark-at-a-branch-junction).
The stock oak uses 20,300 triangles, including 1,680 additional triangles at
the large junctions. Its embedded junction material adds one wood primitive.
The reusable model is baked once and shared by instances.

To author another seed, height or appearance, use the [public Python
API](../../spec/vegetation.md#broadleaf-appearance-and-stock-pack) or run:

```sh
PYTHONPATH=lib python3 -B examples/vegetation/standard_tree.py --out runs/broadleaf --source-only
```

The command prints a run directory containing `natural/tree_oak.glb` and
its local pack. Choose `--look leaf-cards` for the tintable grayscale bark,
`--look stylized` for the mosaic crown or `--look fine-leaf` for smaller leaves.
The recipe for the distributed model and accepted pack facts is
`python3 tools/packgen/broadleaf.py --via path/to/via`.

![Existing starter oak, broadleaf with stylized foliage, and the same broadleaf with fine foliage, from the same camera](../../docs/reports/vegetation-reference-tree.jpg)

Run the native comparison to see all three models from the front, side and
rear with fixed cameras and lighting. The report includes triangle counts
and independently hashes the emitted wood and foliage in both new looks.

```sh
VIA_BIN="$PWD/target/debug/via" PYTHONPATH=lib:sdk/python python3 -B examples/vegetation/standard_tree.py --out runs/broadleaf --review
```

## Bark and leaf materials

The [default textures](../../lib/packs/vegetation/materials/README.md)
are available independently of the tree generator. The material study puts
the bark on a cylinder, the opaque leaf tissue on a curved surface, and the
masked sprays on cards. To export the swatches on their own:

```sh
PYTHONPATH=lib python3 -B examples/vegetation/material_study.py --out runs/plant-surfaces --source-only
```

To review the swatches in Godot alongside a matched tree comparison:

```sh
VIA_BIN="$PWD/target/debug/via" PYTHONPATH=lib:sdk/python python3 -B examples/vegetation/material_study.py --out runs/plant-surfaces --compare-tree
```

Both trees grow from the same seed. The fine-leaf specimen models individual
blades. The textured specimen lays folded sprays along the terminal shoots
and wraps the bark along each branch. To export only the textured tree, use
`standard_tree.py --out runs/broadleaf --look leaf-cards --source-only`.

![Plant materials on simple geometry and two same-seed trees](../../docs/reports/vegetation-surface-study.jpg)

The bark comparison uses the same tree, trunk camera and sun on both sides.
The close view shows the longitudinal furrows. The whole tree shows how
quietly the surface reads from a distance.

![Previous and revised bark on the same tree and material swatch](../../docs/reports/vegetation-bark-comparison.jpg)

The bark's grayscale tile and its normal map are shared across tints. Supply
an sRGB hex colour when exporting the textured tree. White shows the grain
in neutral light. The exported GLB stores the tint as a linear RGB
`baseColorFactor`, which can also be changed in a material editor.

```sh
PYTHONPATH=lib python3 -B examples/vegetation/standard_tree.py --out runs/broadleaf --look leaf-cards --bark-tint '#F8AE8D' --source-only
```

![Three bark tints on the same tree, with fixed lighting and relief](../../docs/reports/vegetation-bark-tints.jpg)

To verify the bark texture and tangent frames through the Via Godot model loader,
generate a swatch GLB and run the headless regression:

```sh
study=$(PYTHONPATH=lib python3 -B examples/vegetation/material_study.py --out runs/plant-surfaces --source-only)
godot --headless --path engines/godot --script res://tests/test_model_normal_map.gd -- "$study/swatches/material_swatches.glb"
```

## Treefall gap

A young broadleaf grows at the edge of a gap left by a fallen canopy tree.
Compare two possible histories of the same site. In the left image a tree
fell to the left of the sapling. In the right image the other canopy tree
fell. The downed stem identifies the disturbance in each view. Look at the
lowest living fork first, then follow the crown toward the canopy opening.
The two images share the sapling seed, soil position, camera and render sun.

![Same understorey sapling grown beside left and right treefalls](../../docs/reports/vegetation-treefall-gap.jpg)

From below the crown, the strip of sky changes sides. The young tree keeps
branches facing the surrounding forest as well as those extending into the gap.

![Same branches and their canopy opening seen from below](../../docs/reports/vegetation-treefall-canopy.jpg)

```sh
VIA_BIN="$PWD/target/debug/via" PYTHONPATH=lib:sdk/python python3 -B examples/vegetation/forest_gap.py --out "$(mktemp -d)/forest" --review --intact
```

The report includes two zero-response controls. The `--intact` option also
samples a fifth tree with the light response enabled and both surrounding
trees still standing. Compare this tree to each fallen-tree case to see
what opening the canopy changed.

The [field references](REFERENCES.md#treefall-gap) cover the appearance of
a treefall and observed crown responses at gap edges. The [window trial](#window-light)
isolates the same response in a simple controlled enclosure.

## Window light

One room has a window in each side wall. The wall geometry also supplies
the opaque bounds for the specimen. The left image opens the left window.
The right image opens the right window. Both use seed 17, the same root,
foliage recipe, camera and render lighting. The tree has no branch guides.

![Same tree seed with the left and right shutters opened in turn](../../docs/reports/vegetation-sky-window.jpg)

The same trial bakes two controls with the growth response set to zero.
Both controls still enforce stem clearance. Their tree meshes must be
byte-identical. The report measures the positions of woody tips in metres
and each branch's tip offset from its own attachment. The latter measures
branch growth independently of movement inherited from the trunk.

```sh
VIA_BIN="$PWD/target/debug/via" PYTHONPATH=lib:sdk/python python3 -B examples/vegetation/sky_window.py --out "$(mktemp -d)/window" --review
```

The command prints the path to `report.json`. Its four sibling directories
each contain `views/room.png` and the corresponding generated meshes. Use
`--source-only` to reproduce the geometry and measurements without Godot.

## Ivy on a changing wall

[Fold the wall, move the window or remove its adjoining face](climbing_wall/README.md) with one root and seed. Compare the dressed ivy and its bare stems from fixed native cameras. The [leaf finish study](climbing_wall/README.md#leaf-finish-comparison) shows the same plant with balanced tissue, natural scan colour or the example’s default tintable scan.

## Moss on masonry

Compare [bare sandstone, stone patina, surface-attached moss and both together](MOSS_STUDY.md#fixed-wall-comparison) on one wall under the same grazing light. The four-render command and reference shots are in the study. The [material and margin comparison](MOSS_STUDY.md#close-range-wall-moss) revisits the same wall at two distances with a photographic colour tile and a separately switchable normal.

## Authoring

Start with the [plant authoring contract](../../spec/vegetation.md).
`art.py` contains the two foliage treatments, the receiving wall and the
garden layout. `mesh.py` writes these shapes to ordinary pack models.
`demo.py` assembles the worlds and runs the normal Via build and native
review. Background trees share a prototype. The two foreground trees and
their immediate surroundings are individually authored in the garden model.

The library produces static geometry from supplied guides and surfaces.
Real-time wind, trampled grass and streamed vegetation are consumer choices.

Try the [native moss wall](moss_wall_native/README.md) to orbit the same seeded wall, toggle surface moss, edge shoots or patina, and compare the cost of the two representations.

Walk the [native meadow](moss_wall_native/meadow/README.md) to compare fine grass at the edge of a dirt path with its appearance across the clearing. The turf and grass tufts read the same world-space pigment field.

Inspect [a single giant tree](giant_tree/README.md) at full height, at eye level below a raised root and inside the crown.
