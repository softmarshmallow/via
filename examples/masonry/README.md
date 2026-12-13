# Fixed masonry courses

Two levels of boxed blocks stand on separate `footing.top` and `bed.top`
surfaces over sloping terrain. A single opening is reserved across both levels.
The top course offsets its joints wherever the kit allows it. A second taxon lays
a rail line turned about 37 degrees.

Run from the checkout root after [installation](../../docs/install.md). Inspect the steps before granting trust.

```sh
via trust examples/masonry/world.toml
via build examples/masonry/world.toml --out build/masonry
via check build/masonry
via build examples/masonry/world.toml --change move_opening --against build/masonry --out build/masonry-move
via check build/masonry-move
```

The lower step returns the two paths and one shared layout. The course step
fills it, and a final lint reads named instances from the finished build. Both
steps re-read the layout after `move_opening` narrows the first blocked span by
300 mm on its left side. The pieces on the right keep their ids and transforms.
`higher_ground` changes the terrain under the wall. `unfillable` requires 2150 mm
from a kit whose nearest pitch sums are 2100 and 2400 mm. `clear_course` removes
one fitted rail and shows that the final lint checks the held result.

The bed surfaces are standard Via surfaces and appear in the build's mesh list.
A custom loader for this assembly can load its ordinary kit instances and use
their physical collision. The example is a placement and conformance fixture.

## Cuttable curves

`PYTHONPATH=lib python examples/masonry/curved.py` prints the section schedules
for an open path with a reserved opening and a circular ring. In the ring's
odd course, one piece crosses station zero and is returned once. The example
uses the same API a mesh baker can call before preparing pack assets.
See the [course contract](../../spec/masonry.md#4-cuttable-courses-along-a-path).


### Concentric course edges

Run `python -m unittest discover -s lib/masonry -p test_curve.py -k shared_chord`
from the checkout root. Three concentric bands use staggered stock joints
over a shared angular chord grid. The test measures the distance from each
edge vertex to the adjacent band's boundary in both directions and checks
positive, reversed and closed examples. The 4000 mm band uses 32 chords.
With a 300 mm maximum station step, its chord knots and stock joints are the
complete section grid. Reducing the step inserts sections along the same chords.
See the [chord grid contract](../../spec/masonry.md#41-shared-chord-grids-for-concentric-bands).

## Masonry on grade

Run `PYTHONPATH=lib python examples/masonry/graded.py` from the checkout root.
It batch-samples a synthetic bank under the wall centre and both faces, then
fits the same wall and named opening with embedded, stepped and raked coping.
The tables show the footing band beneath each coping piece and the finished
crest at both ends. Heights and geometry use millimetres in the library. The
tables display metres.

### Visual grade-wall fixture

The fixture builds three walls on copies of the same bank, one each with embedded,
stepped and raked coping. Each wall uses the same plan and reserves the same opening.
The producer sweeps the masonry planner's sections and heights into three GLB
assets, then writes a Via world and pack that place them on the bank.

![Three masonry walls on grade with embedded, stepped and raked coping](../../docs/reports/masonry-grade.png)

The nearest wall keeps a level crest as the bank covers more of its lower
courses. The middle wall's coping steps by course heights, and the far wall's
coping is cut to follow the hill. Bed joints stay level on all three walls.

From the checkout root with Via on your path and Python 3.11 or later:

```sh
PYTHONPATH=lib python3 examples/masonry/grade_world.py --out runs/grade-world &&
VIA_LIB=lib via build runs/grade-world/world.toml --out runs/grade-world-built --store runs/grade-world.store &&
via check runs/grade-world-built &&
godot --path engines/godot --rendering-method gl_compatibility res://showcase.tscn -- \
    --build runs/grade-world-built --bookmark overview --size 1600,900 \
    --fov 34.5 --sun 106,34 --out runs/masonry-grade.png
```

To change the hill's rise, edit `HILL_RISE` in metres in [grade_world.py](grade_world.py)
and rerun the commands. The producer resamples the hill and rebakes all three walls.

Use the `embedded`, `stepped` or `raked` bookmark to look at one wall, or
`passage` to look through the aligned openings. Godot needs a display to draw
the view. To export the same build as a single glTF scene, run
`python3 engines/gltf/export.py runs/grade-world-built --out runs/grade-world.glb`.

## Stone garden

The [stone garden](garden/README.md) combines cut masonry courses, carved openings,
and procedural planting in a walk-through cloister.

## Bed or two seats

Compare the [stone garden](garden/README.md) with the
[timber trestle](trestle/README.md). Both use the
[same support measurements](../../spec/masonry.md#8-measuring-support-before-export).
The first needs a bed under each exposed stone. In the second a wide opening
between the ends is intentional, and losing either end breaks the assembly.

## Breaches in straight courses

Two copies of a garden boundary share an intact stock schedule and a reserved
passage. The breached copy loses material through progressively wider upper
courses. A lower stone has a shallow facing recess. Two selected fragments sit
on a prepared gravel bed and name the full-depth losses they came from.
Ordinary blocks and fragments have 9 mm chamfers. The support audit uses
the dressed stone meshes and the fixed foundation solids. The visible scene
uses terrain at the seating level and omits the buried foundation proxies.

From the checkout root, with Python 3.11 or later and Via on your path:

```sh
PYTHONPATH=lib python3 examples/masonry/breach.py --out runs/breach
VIA_LIB=lib via build runs/breach/world.toml --out runs/breach-built --store runs/breach.store
via check runs/breach-built
python3 engines/gltf/export.py runs/breach-built --pack runs/breach --out runs/breach.glb
```

`runs/breach/meshes/intact.glb` and `runs/breach/meshes/damaged.glb` have the
same local origin. `runs/breach.glb` places the two states in one scene.
`runs/breach/damage.json` records the reserved passage, effective break edges,
source-linked loss and debris bounds, and measured beds for both states.
The `intact` and `damaged` Godot bookmarks use the same eye height and view
relative to each wall. Use `detail` to inspect the broken edge and debris, or
`chip` to see the recess from its exposed side.

```sh
godot --path engines/godot --rendering-method gl_compatibility res://showcase.tscn -- \
    --build runs/breach-built --bookmark damaged --fov 52 --sun 135,40 \
    --size 1280,720 --out runs/breach-damaged.png
```

Try `--width-mm 730 --seed 37 --pitch-mm 880 --carted-away` in a second output
directory. The pitch applies to the east run. The west fabric and the named
passage keep their schedule. The loss records persist with the fall site empty.
The sample lets a break retreat to the next head joint where a cut would
leave less than 110 mm of stock. A change that strands a stone or cuts a fixed
seat gives a diagnostic before export. See
[the breach contract](../../spec/masonry.md#11-breaches-in-straight-courses).
