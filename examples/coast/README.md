# coast

A headland ending at the sea in a sheer cliff, a sea cave under it, and a harbour beach where a beck
runs to the sea under a bridge (docs/plan.md M5; challenges 7 and 8). Walkable surfaces belong to named features and connect at explicit meetings
(spec/surfaces.md 1, R25 and 3.3). The camera and collision also see placed model geometry.

For a cave assembled from a named approach and a layout, see the
[reusable land recipe](../caverns/README.md). This coast example spells out its own surfaces and meetings.

- **The cliff says it is sheer.** Two `sheer_cliff`s (lib/land). The face is the kind's surface, a
  1 m strip rising 20 m, whose mesh has vertices across the strip only on its outline, so its brink is
  drawn along the cliff's line (1 mm off) where the terrain alone would stair-step it at the 0.5 m
  posts (491 mm). The terrain's own step under it is cut (surfaces.md 1.3).
- **The cave** meets the beach at the sill of `sea_cave.floor`. The lower chamber and upper
  limestone span cross at the same plan point, 5 m apart. The east ramp and return landing connect
  them through explicit meetings. The headland's skylight cut follows the flared stone shaft.
  The cliff faces still meet the mouth's two named jambs.
- **The bridge** (lib/ways `crossing`) owns a deck that is its kind surface, so the beck runs on
  beneath it; its parapet is lib/ways' `parapet` step, its water checked by `crossings`.

| File | What |
|---|---|
| `world.toml` | Terrain, cave surfaces and meetings, the beck and harbour bridge, and the reach and crossing lints. |
| `layers/views.toml` | Bookmarks at the mouth, inside the cave, along the face, from the sand, on and beside the bridge. |
| `changes/move_cave.toml` | Moves the mouth, authored chamber and skylight footprints, route, and interior bookmark 16 m west and 2 m south. The shell instances and cliff ends follow the mouth mounts. |
| `changes/no_cavern_ramp.toml` | Removes the ramp surface and ramp stone asset and checks that the upper span is sealed from the mouth. |
| `changes/long_deck.toml` | The deck 16 m to 24 m: its two ends 12 m off the beck's line. |
| `cave_points.json` | Points for `via query surfaces_at`, starting at the shared lower and upper crossing point. |
| `expect.toml`, `measure.py` | Coast measurements, including the height difference, skylight cut and route checks. |
| `pack.toml`, `pack.facts.toml` | Local cavern pack with starter materials and the `starter_fence_post` binding for the harbour parapet. |
| `assets/cavern.glb`, `assets/cavern_ramp.glb` | Mouth-local rock enclosure and ramp footing. Via supplies the walkable tops and their collision. |

## Build

Run from the checkout root after [development setup](../../docs/install.md#7-development-and-windows).
Review the listed step code before approving trust. The final sheet is optional and needs
[Godot](../../engines/godot/README.md) with a display.
Keep `examples/coast` in place. Its pack includes the starter pack from `../../lib/packs`.
The surface query uses the same world and working directory as the base build.

```sh
export VIA_LIB="$PWD/lib"
world=examples/coast/world.toml
move=examples/coast/changes/move_cave.toml
cut=examples/coast/changes/no_cavern_ramp.toml
via pack check examples/coast/pack.toml
via trust "$world"
via build "$world" --out build/coast
via query "$world" surfaces_at --in examples/coast/cave_points.json --out build/coast.sat.json
sdk/python/.venv/bin/python examples/coast/measure.py build/coast --surfaces build/coast.sat.json --check base
via trust "$world" --change "$move"
via build "$world" --change "$move" --against build/coast --out build/coast+move_cave
sdk/python/.venv/bin/python examples/coast/measure.py build/coast+move_cave --check move_cave
via trust "$world" --change "$cut"
via build "$world" --change "$cut" --against build/coast --out build/coast+no_cavern_ramp
sdk/python/.venv/bin/python examples/coast/measure.py build/coast+no_cavern_ramp --check no_cavern_ramp
engines/godot/sheet.sh --before build/coast --after build/coast+move_cave \
    --out review/coast --option water=tag:water_level
```

The route lint runs in the standalone coast build. Atlas imports the finished coast features,
meetings, meshes and bookmarks under `coast.*` and runs its own lints on the composed world.

## Matte cavern

Walk in from the beach. The low throat opens onto a chamber with offset limestone shelves below a daylight shaft.
A light patch on the chamber floor is visible from both levels. Cross under the natural arch, turn east onto the 15 m ramp,
then double back along its upper shelf. At the crossing the two floors have identical
east/north coordinates and elevations of 1.5 and 6.5 m. The ramp gains 5 m and is the
only walking connection. The cave pack supplies the walls, ceiling, rock arch, deposits
and ramp footing. The Via surfaces supply the walking tops. Both remain in the ordinary
coast build and share the same entrance datum.

[Godot lower chamber](review/godot-lower.jpg) · [Godot upper shelf](review/godot-upper.jpg) · [Route section](review/routes.png) · [Collision results](review/collision.json)

The Godot showcase retains the lower and upper survey cameras for revision comparisons.
Two additional standing views show the [roof lip and light court](review/godot-light-court.jpg)
and the [opposing ledge](review/godot-shelf-edge.jpg). All four cameras use the same
compiled scene, sun, local shaft volume and bounced light. The [lower](review/lower.jpg) and
[upper](review/upper.jpg) Cycles plates use a separate matte lighting rig for comparison.
The [stock showcase](review/reader.jpg) shows the same build under the general outdoor rig.

For the lower chamber, compare the sloping roof lip and diagonal light terminating on the
floor in Trần Tuấn Việt’s [photograph of Sơn Đoòng’s first doline](https://commons.wikimedia.org/wiki/File:A_Beam_Through_the_Darkness_-_Son_Doong_Cave.jpg).
For the upper route, compare the near shelf, the dark cleft and the opposite rock face in
[Uncharted 4, Chapter 13](https://www.gamesradar.com/uncharted-4-collectibles-guide/10/).
The shaft, walking surfaces and five-metre rise are built to the dimensions of this coast.
The example generates its rock geometry and rough vertex-coloured materials locally.
Bedding relief is limited at narrow faces and held fixed along mesh boundaries.

### Reproduce the views and collision checks

Run the base, `move_cave` and `no_cavern_ramp` builds above first. Use Python 3.11+, Godot matching
`engines/godot/GODOT_VERSION`, and Blender 5.x for the two Cycles images.
The exporter reads the placed GLBs, native surface meshes and cut terrain from each
build. The renderer and the collision review consume the same triangles.

```sh
c=examples/coast
out=runs/coast-cavern
mkdir -p "$out"
python3 "$c/cavern_demo.py" build/coast "$out/with.json"
python3 "$c/cavern_demo.py" build/coast+no_cavern_ramp "$out/without.json"
python3 "$c/cavern_demo.py" build/coast "$out/low.json" --low-roof
python3 "$c/collision_qa.py" "$out/with.json" "$out/without.json" --low-roof "$out/low.json" --report "$out/collision.json"
godot --headless --path engines/godot --script "$PWD/$c/native_reader_qa.gd" -- "$PWD/build/coast" default
godot --headless --path engines/godot --script "$PWD/$c/native_reader_qa.gd" -- "$PWD/build/coast+move_cave" moved
godot --headless --path engines/godot --script "$PWD/$c/native_reader_qa.gd" -- "$PWD/build/coast+no_cavern_ramp" no-ramp
godot --path engines/godot --rendering-method forward_plus --script "$PWD/$c/cavern_showcase.gd" -- "$PWD/build/coast" "$PWD/$out/godot"
blender --background -P "$c/cavern_render.py" -- "$out/with.json" "$out"
godot --path engines/godot --rendering-method forward_plus res://showcase.tscn -- \
  --build "$PWD/build/coast" --out "$PWD/$out/reader.png" --eye 100.65,79.5,3.19 \
  --at 98.4,95,7.6 --size 1440,820 --fov 60 --sun 125,76
```

Godot samples supported capsule positions on a 0.5 m grid, casts a 1.8 m tall,
0.33 m radius capsule between neighbours and records a witness path. The ramp removal
must leave the lower passage and the upper shelf individually walkable. A third run
inserts a 1.30 m ceiling across the throat only in the test exchange and must block
entry. Further rays test the open shaft, closed roof and arch underside. The
`native_reader_qa.gd` checks also load the ordinary build through Via's Godot reader.
The stock reader must use the placed GLB triangles for `collision = "mesh"`. A box proxy fills the empty chamber and fails the native checks. These checks cover walking with the documented step and grade limits.

To rebuild the two packed assets after a geometry edit, run
`python3 examples/coast/cavern_asset.py`, then `via pack accept examples/coast/pack.toml`
and `via pack check examples/coast/pack.toml` using the usual pack workflow.

## Ground contact and layered rock

This independent synthetic survey exercises the optional land authoring tools without
building the coast world or loading an engine. Run it from the Via checkout with Python
3.11 or later.

```sh
PYTHONPATH=lib:sdk/python python3 -B examples/coast/ground_demo.py --out /tmp/via-ground
```

Open `base/ground.svg` for an equal-axis plan, equal-axis section views, and the two
footings under the lintel. Import `base/ground.obj` as a metric Y-up model with its
sibling `ground.mtl`. The display cuts through the front of the central bays, exposing
the measured layer interfaces. The complete end bays retain the fitted toes beside the
track. The full surveyed footprints and sections remain available in `ground.json`.

The 400 mm protected track uses the same rounded outline in SVG and 3D. The OBJ clips
that outline into the original survey triangles and gives the resulting strip its own
material. The new boundary vertices interpolate those triangles. The rounded ends use
a faceted outline snapped to millimetres. Each `ground.json` also records bearing
measurements and route diagnostics. The exercise checks these variants before writing them:

| Variant | Edit | Result |
|---|---|---|
| `base` | Track crosses the original western toe | The adjacent face widths trim and the crest remains fixed. |
| `moved-path` | Move the track east | The old toe returns, the eastern toe trims, and the middle section is byte-equivalent. The SVG marks the former track in white. |
| `crest-dip` | Raise and move one crest station and reverse the dip | The sections carry the authored change and bands tilt in the other direction. The plan marks the previous crest station. |
| `impossible` | Move the track across the required crest | The scarp is refused. Both views show the proposed track in red, and the plan retains the rejected crest line. |

The synthetic survey, geometry and diagnostics are generated by the example. See the
[ground authoring contract](../../spec/fields.md#optional-authoring-tools-for-ground-contact-and-layered-rock)
for the sampling and footprint guarantees.
