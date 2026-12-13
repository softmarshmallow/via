# Bedrock and talus

A curved bedrock exposure rises from a surveyed apron. The same crest profile
supports continuous ledges, a jointed face, and a hybrid. A fourth view authors
three finite outcrops with tapered ends and real terrain gaps. All four views
use the same talus placements so the differences in bedrock can be reviewed
directly.

## Build

Run from the checkout root with Python 3.11 or later. The scripts use both the
glTF exporter under `engines` and the land library under `lib`. On macOS or Linux,
include both directories in the import path.

```sh
PYTHONPATH=.:lib python3 -B examples/rock/build.py --out runs/rock --mode all --style both
PYTHONPATH=.:lib python3 -B -m unittest discover -s examples/rock
```

Import a `*.glb` in a glTF viewer. The file includes metre-scale terrain,
exposed bedrock, instanced detached stones, vertex colour, and rough dielectric
materials. `layout.json` records the surveyed crest, fitted footprint, and
detached placements in Via millimetres and millidegrees. `surfaces.json` gives
the source shell geometry counts, and `bindings.json` records the asset selected
for each detached stone.

`--mode continuous` emphasises bedding. `--mode jointed` uses stronger
fractures and grooves. `--mode hybrid` combines both. `--mode finite` places
three separate hybrid outcrops on the same ground source. The natural and
illustrated styles use the same transforms and meshes with different material
palettes. `--step-mm` sets the bedrock sampling resolution independently of
the `--boulders` and `--fragments` budgets.
`--bedding-continuity 750` carries ledges across internal crest stations.

The detached tool uses a role, seed, bedding break fractions and dip to make a
local stone mesh. Its stock includes wedges, chunky pieces and low slabs.
The stand-alone geometry helper is reusable directly from `clasts.py`. A
placement's size is its uniform scale in metres against the approximately
one-metre prototype. Orientation defaults to a local toe bearing for boulders;
`--orientation global` uses a common frame. Smaller fragments have freely
drawn headings in either mode. Each placement shares the selected terrain
source with bedrock. Five ground probes seat its pivot into the apron. The
generated prefix of each role retains its ids and transforms when a budget
increases. Larger budgets add progressively finer material to the available
apron.

Use `--stone boulder` or `--stone fragment` to export a single stock model
at its local origin. The same optional `--pack` and `--style` apply there.

## Role pack swap

```sh
PYTHONPATH=.:lib python3 -B examples/rock/build.py \
  --out runs/rock-pack --pack examples/rock/override.toml
cmp runs/rock/layout.json runs/rock-pack/layout.json
```

The optional Via-format pack files models under `rock/boulder` or
`rock/fragment`. The example selects a binding by role and seeded variant.
The example pack replaces boulders with the shipped starter model. Generated
fragments remain the fallback for that role. Placement identities, bearing,
ground samples and requested sizes travel independently of the bound model.

The preview accepts trusted, self-contained GLB 2.0 models with one static
triangle mesh and identity node transforms. The ground-centred origin stays
within 8 mm of the base. Assets use +Y up, +Z or -Z front and an optional
uniform pack scale. The measured, scaled role space is 0.70–1.23 m wide,
0.30–1.02 m deep, and 0.17–0.86 m tall for boulders or 0.17–0.71 m tall for
fragments. The preview checks the actual vertex bounds against this space
before it resolves the pack. It preserves the standard metallic-roughness,
base-colour, normal, occlusion and emissive inputs and embedded JPEG/PNG
textures for accepted models.

## Render at the foot

With Blender on the command path:

```sh
blender --background --python examples/rock/render.py -- \
  runs/rock/hybrid-natural.glb --view foot --out runs/rock/foot.png
blender --background --python examples/rock/render.py -- \
  runs/rock/finite-natural.glb --view overview --out runs/rock/finite.png
```

The natural review shader adds small-scale grain, stretched sediment texture,
and variations in surface roughness using metre coordinates. The illustrated
style keeps the colour and shape of the exported GLB as drawn. The example
exports authoring geometry and leaves runtime collision and navigation to the
host.

## Dry ravine composition

```sh
PYTHONPATH=.:lib python3 -B examples/rock/compose.py --out runs/rock-ravine
blender --background --python examples/rock/render.py -- \
  runs/rock-ravine/ravine-natural.glb --view ravine --out runs/rock-ravine/ravine.png
```

Five exposures share one terrain surface and retain their own crest alignment,
bedding dip, ledge depth and joint spacing. The low slab spur and terrace sit
between taller faces, with talus becoming finer toward the open ravine floor.
Use `--view ravine_detail` to review ground contacts and layers from closer
to the terrace. The natural review material adds broader dust and iron-stained
patches alongside small grain. The composition accepts the same optional role
pack and illustrated style as the single-crest fixture.
Add `--lower-beds --bedding-continuity 750` to expose deeper ledges along
lower and steeper bedding interfaces. The `ledges` camera frames these cuts
at the east crown.
Add `--east-shelves` to widen the exposed side of the east crown and give it
an authored toe-to-crest profile with two broad benches between steeper rises.

## Kilometre-scale survey

```sh
PYTHONPATH=.:lib python3 -B examples/rock/scale.py
```

This independent fixture surveys a crest over 4 km long beside a parallel
route, then rebuilds two adjoining spans using different interior resolutions.
It checks the shared edge positions and strata values, verifies that the
ground batches stay inside the requested spans, and reports survey time,
local build times, ground samples, triangle counts, and span-local origins.
Use `--bedding-continuity 750` to run the same seam checks with continuous ledges.

## Move a named rockfall

```sh
PYTHONPATH=.:lib python3 -B examples/rock/rockfall_demo.py --out runs/rockfall
for phase in before after; do
  blender --background --python examples/rock/render.py -- \
    "runs/rockfall/${phase}-natural.glb" --view rockfall --out "runs/rockfall/${phase}.png"
done
```

The two builds resolve `crossing_fall` to opposite banks of one dry cut.
The first bank has a bench with a raised lip that catches the generated
rubble. The second bank opens onto the cut's floor. In both builds the
scar is cut into the rendered surface and the same two authored slab
poses travel with the source. The lower fall at the near end of the open
bank retains its source and debris. The two JSON files record the source
frames, authored local poses, and resolved placements in millimetres
with angles in degrees. Generated clasts follow the resolved support plane;
the slabs keep their authored pitch and roll. The `rockfall` view fixes the camera and lighting
and applies a single neutral matte material for comparison.
