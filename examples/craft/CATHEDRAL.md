# Cathedral of the Tides

![Flying buttresses beneath slate roofs, a glazed rose between twin belfries and a taller spire at the crossing](previews/cathedral.webp)

Extend the nave without redrawing the west front. Follow the two new
bays from the aisle windows through the arches to the ridge. Compare
the moving crossing against the fixed door.

## Draw and inspect

Run from `examples/craft` with the [optional tools](README.md#reproduce-the-gallery).

```sh
blender -b --factory-startup --python-exit-code 1 -P cathedral.py -- build/cathedral
via pack check build/cathedral/pack.toml
via pack list build/cathedral/pack.toml
blender -b --factory-startup --python-exit-code 1 -P cathedral.py -- build/long --edit
via pack check build/long/pack.toml
python changes.py build/cathedral build/long --protect west.front.panel0
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- cathedral "$PWD/build/cathedral" cathedral "$PWD/build/long"
BLENDER=blender python -m unittest -v test_gallery.Gallery.test_cathedral
```

Open either `close.glb` directly. To place [the pack](README.md#from-a-fitting-to-a-building)
use asset `cathedral`. The origin lies on the west threshold with +Y up
and +Z facing out. The steps and foundation extend 0.93 m below that
datum. Allow room below the threshold to expose the approach. The tallest
finial reaches 61.15 m. The untextured materials are intentional. Stone
profiles, tracery, coloured panes and gilding are geometry.

## Read the drawing

In [cathedral.py](cathedral.py), start at `assemble`. Work in metres.
Each `Elevation` draws a local XY face, adds depth towards its viewer,
then turns the whole member. For example, the same rose and projecting
portal turn 90 degrees to face out of the transept.

* `bay` repeats on a 6 m pitch. Each bay owns the two piers at its far
  end. `flyer` draws two stone arcs between each pier and the nave wall.
* `--edit` changes five bays to seven. The west towers and existing
  bays stay put. The crossing moves from −42 to −54 m along Z, taking
  the transept, choir and east end with it. The paving adapts separately.
* Compare `close.json` by part name, local shape, finish and `at_mm`.
  The regression checks those changes, then draws the original again
  and compares the bytes. Omit `--edit` to restore the short nave.

## Break one bearing

```sh
blender -b --factory-startup --python-exit-code 1 -P cathedral.py -- build/miss --unseat
```

This must fail before writing the pack. Sliding the first right arch
540 mm inward leaves the door and crossing mounts intact but pulls the
arch off the outer pier.
Restore the arch at its bay origin. The drawing samples the exported
triangles at both ends of each arch, requiring 200–800 mm of insertion
at the chosen heights. It also checks a ray through the central doorway
and one through the front of each belfry.

This is an exterior model. Some window lights sit on solid backing.
The samples leave the interior, continuous clearance, structural capacity
and playable access unverified. The pack records dimensions and mounts.
It has no rule about stone seating.
