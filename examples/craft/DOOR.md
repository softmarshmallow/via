# Reading Room · Double Doors

![Two teal leaves with walnut panels, amber glass diamonds and brass levers under a semicircular fanlight](previews/door.webp)

Open the left leaf. Now press its lever. The spindle stays put in the
open door while the grip moves down and sideways. The other door,
hinge pins and fanlight stay fixed through both edits.

## Make the entrance

Start in `examples/craft` with the [Craft setup](README.md#make-one).
The [drawing](door.py) uses millimetres, Y up and +Z towards the viewer.
Left and right are as seen from the front.

```sh
blender -b --factory-startup --python-exit-code 1 -P door.py -- build/door
via pack check build/door/pack.toml
via pack list build/door/pack.toml
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- door "$PWD/build/door"
```

Open `build/door/close.glb` or use asset `door` in
[the pack](../../spec/assets.md). The 2.190 m wide entrance stands
3.516 m high with its origin under the centre of the sill. Each build
is one static pose grouped by finish. An engine that needs working
doors must supply its own moving bodies, controls and collision.

## Swing, press and refit

```sh
blender -b --factory-startup --python-exit-code 1 -P door.py -- build/open --edit
blender -b --factory-startup --python-exit-code 1 -P door.py -- build/turn --edit --press
blender -b --factory-startup --python-exit-code 1 -P door.py -- build/vent --swap
python changes.py build/door build/open --protect right.glass
python changes.py build/open build/turn --protect left.plate
python changes.py build/door build/vent
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- door "$PWD/build/turn" door "$PWD/build/vent"
BLENDER=blender python -m unittest -v test_door
```

The lever turns 24° around its spindle in the leaf's XY plane.
The leaf carries the result through a 58° swing around its vertical
pin. Its handle on the inside uses the same fitting turned to face
the other way. Follow the two calls to `carry` in `draw` and the
matching calls to `point` for the outside grip.

| Edit | [Construction comparison](CONSTRUCTION.md) | Left grip in pack mm, right / front / rise |
| --- | --- | --- |
| Closed | 149 parts | 240 / 108 / 1,070 |
| `--edit` | 41 parts rotate, 15 of their origins move | 605 / 640 / 1,070 |
| Add `--press` | Only the eight handle parts turn, both tips also move | 598 / 651 / 1,010 |
| `--swap` alone | Only `left.panel` changes to a painted panel with five through slots | 240 / 108 / 1,070 |

Add `--right` independently to open the other leaf. Omit all flags
to restore. The [test](test_door.py) checks measured mounts, protects
unaffected parts and compares the restored files byte for byte.

## Catch a misplaced knuckle

```sh
blender -b --factory-startup --python-exit-code 1 -P door.py -- build/misfit --edit --misfit
```

The pin marker is still correct. The middle left knuckle sits 4 mm off
axis and the first failing ray reports **−1.18 mm** of clearance.
Omit `--misfit` to centre the bore. This drawing checks the
[exported triangles](fit.py) before writing any files.

- Probe each of six pins towards its moving knuckle along four radial
  directions at mid-height. Expect 1.5 ± 0.1 mm of clearance.
- Probe vertically above the sill near each hinge line. Expect 8 ± 0.01 mm.
- Compare each symmetric outer lever tip's bounds centre with its grip
  marker within 0.001 mm. A differently shaped tip needs its own datum.

A missed surface leaves the measurement unknown and stops export.
These tests sample individual poses. They leave the full swing path,
mechanical strength and passage for a player unverified.
