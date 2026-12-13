# Stone garden

A roofless limestone cloister stands above a grassy bank. A broken footpath
leads past the curved wall, through the pointed doorway, and into the court.
The main wall surrounds a carved window with open tracery.

![The stone garden's roofless cloister, winding path, and woodland bank](../../../docs/reports/stone-garden.png)

[Stonework](stonework.py) uses Via's cuttable masonry planner for course
schedules and its pointed profiles for the openings and bands. The producer
trims the planned blocks against the broken crest and arch profiles, bevels
them, and adds the jambs, mouldings and tracery.
[Grove](grove.py) bakes the planting, ivy and scattered edge stones.
[Garden](garden.py) writes the pack and world, including the height formula
used to fit the models to the terrain and the paint masks for grass, moss,
earth and the path.

## Swap the window insert

The pierced panel is an independent model. Its local origin is the centre
of its lower bed. The cloister owns the transition pieces. Both models
carry named mounts. Their connectors are declared in the pack. The host
sets the height, so raising the window carries the same panel upwards.

Compare the [default quatrefoil](../../../docs/reports/stone-garden-arch.png)
with the [round opening](../../../docs/reports/stone-garden-oculus.png).
Both use the same cloister mesh, seating stones and camera.

Generate a second design, or supply a static GLB from a modelling tool.
Run the commands from the repository root.

```sh
PYTHONPATH=lib python3 examples/masonry/garden/garden.py \
    --insert oculus --out runs/stone-garden-round
PYTHONPATH=lib python3 examples/masonry/garden/garden.py \
    --insert-glb runs/stone-garden-round/meshes/insert.glb \
    --window-rise-mm 1510 --out runs/stone-garden-custom
via pack check runs/stone-garden-custom/pack.toml
VIA_LIB=lib via build runs/stone-garden-custom/world.toml \
    --out runs/stone-garden-custom-built --store runs/stone-garden-custom.store
via check runs/stone-garden-custom-built
```

Use the generated panel as a scale template. Export a self-contained GLB
in metres with +Y up and -Z front. Use closed meshes with outward winding,
indexed triangles and float positions. Bake rotations and scale before
export. Leave out skinning, compression and animation. Add two empty
nodes in the active scene, without rotation or scale.

| GLB node | Local translation in metres | Pack connector |
|---|---|---|
| `mount_foot` | `[0, 0, 0]` | `tracery_foot` |
| `mount_crown` | `[0, 0.68, 0]` | `tracery_crown` |

Keep the part inside 820 mm width, 360 mm depth and 680 mm height.
The foot must have a flat, centred contact patch of 180 by 150 mm.
The crown needs 90 by 130 mm. Leave room for the pointed arch above.
The generator checks the projected profile against the arch and central
lancet. Pass `--bearing-report runs/stone-garden-fit.json` to inspect
the clearances and the sampled contact area at each seat.

The [example reader](custom.py) measures the replacement. The [insert
check](../../../spec/masonry.md#9-replaceable-inserts) checks both points
and the actual contact patches before the example writes the pack. The
model keeps its own materials. A subsequent Via build resolves the joints
again from the pack and the GLB nodes. Inspect the two pairs in
`meets.json`. A direct file swap skips the example's area measurements,
so run the generator with `--insert-glb` for each replacement.

## Inspect the arch shoulders

![Fitted limestone courses meeting the pointed arch](../../../docs/reports/stone-garden-arch.png)

Follow a horizontal joint from the field of the wall to the outside of
the pointed arch. The last stone has a shaped end. The radial joints in
the ring stop at the ring. The fitting pass moves nearby course joints
when a regular layout would leave a thin strip beside the opening.
The [outline pass](../../../spec/masonry.md#61-physical-outlines-and-face-triangles)
then recovers each connected piece before its bevel and caps are made.
The example dresses those boundaries and keeps the carved arch bands
separate. Change the width, rise and block pitch below to inspect the fit
on both sides of the window and above the door.

## Reading a broken wall

The arch controls the opening. A separate outline controls how much wall
survives. Long runs of level courses end abruptly, with a lower section
between two surviving lengths. Only occasional exposed corners are chipped.
Changing the rise cuts a new opening in this outline.

Three photographs help distinguish these shapes. At
[Easby Abbey](https://abarothsworld.com/photogallery/Easby/Easby%20Abbey%2010.jpg)
a long wall continues almost level above the pointed window. In the
[chapter house at Netley](https://www.uksouthwest.net/hampshire/netley-abbey/netley-abbey-chapter-house-east-wall.html)
a deep notch interrupts the upper wall between openings. At
[Byland Abbey](https://www.geograph.org.uk/photo/7855556)
lost facing exposes the core beneath a continuous upper edge. The example
models the first two effects. The photos are references only.

## Build and check

Run from the checkout root with Via on your path and Python 3.11 or later.

```sh
PYTHONPATH=lib python3 examples/masonry/garden/garden.py --out runs/stone-garden
via pack check runs/stone-garden/pack.toml
VIA_LIB=lib via build runs/stone-garden/world.toml \
    --out runs/stone-garden-built --store runs/stone-garden.store
via check runs/stone-garden-built
PYTHONPATH=lib python3 -m unittest discover -s examples/masonry/garden
```

The bake measures the crown link, the lower joints of the quatrefoil, the
jambs at the sill and the adjoining lancet jambs from the emitted stone
triangles. The geometry tests also probe the clear doorway and glazing and
check edits at the window and stock bounds.

### Inspect the exposed beds

The [crest fitter](crest.py) assumes the intact mortared courses and main
arch rings are fixed supports. It measures the exposed stock on three straight
walls in local station and depth coordinates. Each stone needs a seat across
the central 60% of its depth (at most 252 mm), inset at either end by the
smaller of 9 mm and 10% of its width. The recipe requires 76% sampled coverage
and at most 26 mm of edge overhang. A cell counts with up to 21 mm of joint
clearance or 12 mm of penetration. The first pass samples at most every
7.5 mm. When one more row or column of missed samples could reverse a
pass, or an edge is within one step of the overhang limit, the fitter
checks again at 3.75 mm. Each bed records its final spacing in the report.
These are visual tolerances for this model.

The fitter also checks stones above missing or exposed stock, even when
those stones sit below the local crest. It can shorten a stone,
shift it within its slot or deepen its bed where the cut allows. It discards
unusable fragments and checks that a proposed stone preserves earlier seats.
A separate [support graph](../../../spec/masonry.md#8-measuring-support-before-export)
reads the appended triangles again before export. An invalid surviving bed
stops the bake. The curved boundary, ornament and planting are outside this
check. The fixed supports are assumptions, so the result says nothing about
the stability of the whole structure.

```sh
PYTHONPATH=lib python3 examples/masonry/garden/garden.py --out runs/stone-garden \
    --stone-seed 917801 --bearing-report runs/stone-garden-bearing.json
```

The optional JSON report records the inputs, policy, roots, accepted stones,
their measured beds and supporting neighbours, and reasons for omissions.
The seed controls stone dressing. Keep it fixed when comparing edits.

### Edit the masonry

All dimensions are in millimetres. The window rise is measured from spring to
crown, and width is the full clear span at spring. Block pitch sets the stock
length for the main wall courses.

| Flag | Default | Supported range |
| --- | ---: | ---: |
| `--window-rise-mm` | 1360 | 1200–1540 |
| `--window-width-mm` | 2080 | 1800–2320 |
| `--block-pitch-mm` | 340 | 270–440 |

```sh
PYTHONPATH=lib python3 examples/masonry/garden/garden.py \
    --window-rise-mm 1510 --out runs/stone-garden-tall
PYTHONPATH=lib python3 examples/masonry/garden/garden.py \
    --window-width-mm 2280 --block-pitch-mm 400 --out runs/stone-garden-wide
```

The window opening, carved bands, sill and tracery follow the edited profile.
For each version, check the generated pack and build its world as above.

## View and export

Use `overview` to see the wall fragments and bank together. `approach` starts
at standing eye level on the footpath and looks through the doorway. The
showcase needs a Godot 4 display to render images.

```sh
godot --path engines/godot --rendering-method gl_compatibility res://showcase.tscn -- \
    --build runs/stone-garden-built --bookmark overview --size 1600,960 \
    --fov 17.3 --sun 127,46 --out runs/stone-garden-overview.png
godot --path engines/godot --rendering-method gl_compatibility res://showcase.tscn -- \
    --build runs/stone-garden-built --bookmark approach --size 1280,720 \
    --fov 48 --sun 127,46 --out runs/stone-garden-approach.png

python3 engines/gltf/export.py runs/stone-garden-built --out runs/stone-garden.glb
```

Blender 5.3 can render the overview and a repeatable close-up of the arch
shoulders from the exported scene.

```sh
blender --background --python examples/masonry/garden/render.py -- \
    runs/stone-garden.glb runs/stone-garden-blender.png
blender --background --python examples/masonry/garden/render.py -- \
    runs/stone-garden.glb runs/stone-garden-arch.png --view arch
```

The pack holds the cloister, its replaceable window insert and the grove.
The path is terrain paint. Regenerate the pack and world after changing
the terrain or the garden's design.
