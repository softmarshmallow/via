# Copper Kite 27 · mountain locomotive

![Green jacketed boiler with brass rings, a flared chimney, open red drivers and a coal tender](previews/locomotive.webp)

Turn a crank, change the driving wheels and exchange a coal bunker for a
water tank. Each export is a static inspection pose. The [drawing](locomotive.py)
uses millimetres, +X towards the pilot and +Y up. Its origin is at rail
height under the main axle. The tender travels with the engine in the pack.

## Draw one position

Use the [Craft setup](README.md#make-one) from this directory.

```sh
blender -b --factory-startup --python-exit-code 1 -P locomotive.py -- build/locomotive --sweep
via pack check build/locomotive/pack.toml
via pack list build/locomotive/pack.toml
```

Open `build/locomotive/close.glb` or use asset `locomotive` from its pack.
The `axle` mount is 645 mm above the origin. The `drawbar` is 4,050 mm
right and 915 mm up under the pack axes.

Follow one side of the engine in the source.

1. `Stock` sets radius and pitch. `wheel` builds up each centre from
   spokes, tyre, crank web and balance weight. The tyre bottom stays at
   rail height. The second bank leads by a quarter turn.
2. `crank` locates the pin at a 245 mm throw. `slider` uses the positive
   root of the remaining horizontal distance along a 2,050 mm link.
   The wrist pin stays on its guide line. A second eccentric leads the
   valve spindle. `link` widens the blank at each bore, including the
   centre eye of the coupling rod.
3. `check_drive` reads back the triangles. `--sweep` exports just the
   linkages and guides in memory at 15° intervals and checks all 24
   configurations. Only the requested complete pose is saved.
4. `shell`, `cab` and `tender` stay independent. The same [swept
   stock](shapes.py) used for the ship's spars also forms hoses, pipes and
   pilot bars here. Each drawing supplies lengths in its own units. The
   pilot hose carries a [starting seam](CONSTRUCTION.md#sections-and-joint-checks)
   down the bend before the drawing mirrors it.

## Refit and inspect

```sh
blender -b --factory-startup --python-exit-code 1 -P locomotive.py -- build/tall --edit --sweep
blender -b --factory-startup --python-exit-code 1 -P locomotive.py -- build/turned --angle 90
blender -b --factory-startup --python-exit-code 1 -P locomotive.py -- build/tank --tank
python changes.py build/locomotive build/tall --protect boiler
python changes.py build/locomotive build/turned --protect boiler
python changes.py build/locomotive build/tank --protect drive.right.rod
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- locomotive "$PWD/build/locomotive" locomotive "$PWD/build/tall" locomotive "$PWD/build/turned" locomotive "$PWD/build/tank"
BLENDER=blender python -m unittest -v test_locomotive
```

The driving diameter grows from 1,290 to 1,420 mm and axle spacing from
1,510 to 1,640 mm. The cylinders rise with the axles. The cab, tender,
leading and trailing trucks stay fixed. The tank swap leaves everything
outside the tender untouched. Omit the flags to restore the original.

Try each error separately. Neither command should write a pack.

```sh
blender -b --factory-startup --python-exit-code 1 -P locomotive.py -- build/miss --slip 9
blender -b --factory-startup --python-exit-code 1 -P locomotive.py -- build/foul --edit --sweep --hanger 1710
```

A 9 mm rod slip leaves the markers alone. Four radial probes per eye
require 4 ± 0.3 mm between pin and bore at mid-depth, including allowance
for the faceted bore. An absent surface fails. These 960 measurements
per sweep can all pass with the original hanger in the way. The sliding
shoe needs a separate axial margin of 25 mm. At 180° the old position
overruns by 64.5 mm. Moving the hanger back 100 mm leaves 35.5 mm.

Turning the engine from −52° to 90° changes only [poses](CONSTRUCTION.md#carrying-a-rigid-assembly).
The crank web rotates in place. Its pin moves. The rod, its two brass
bushes and the flute turn together. The bore spacing sets the stock
length even when a distance recomputed from the pins differs by a
rounding error. Enlarging the drivers still reshapes the tyres.

The [test](test_locomotive.py) uses two pins on each side to undo the
pose and compare delivered corners within 0.001 mm. This requires the
same triangulation. Mirroring the stock reverses winding. The drive
turns about Z commute with the reflection across the XY plane. This
shortcut would fail for a tilted axle. The outer wheel trim and hub
remain stationary in these drawings.

This demonstrates selected mechanical relationships. The decorative steam
circuit, suspension and controls are simplified. The samples leave other
contacts and intermediate angles untested. A running vehicle needs a rig,
collision model and travel rules in its host.
