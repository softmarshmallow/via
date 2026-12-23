# Kestrel 24 · tracked excavator

![Amber excavator with twin crawlers, a glazed cab, exposed hydraulic lines and a toothed scoop](previews/excavator.webp)

Keep the wrist and change what it carries. Fit a grading bucket to a
longer boom, raise it, then measure the pin and the ground line again.
The [drawing](excavator.py) uses millimetres. The origin is on the
ground below the turntable, +X forward, +Y up and +Z on the cab side.

## Make the machine

Use the [Craft setup](README.md#make-one) from this directory.

```sh
blender -b --factory-startup --python-exit-code 1 -P excavator.py -- build/excavator
via pack check build/excavator/pack.toml
via pack list build/excavator/pack.toml
python compare.py build/excavator/pack.toml ring root wrist
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- excavator "$PWD/build/excavator"
```

Open `close.glb` directly or place `excavator` from the generated
[pack](../../spec/assets.md). All three copies share the same pivot.
The ring is 1,100 mm above it. The wrist is 5,670 mm forward along
model +X, 1,300 mm above the ground. In this pack's coordinates that
gives −5,670 mm right, 0 front and 1,300 rise.

## Refit and inspect

```sh
blender -b --factory-startup --python-exit-code 1 -P excavator.py -- build/reach --edit
blender -b --factory-startup --python-exit-code 1 -P excavator.py -- build/grade --swap
blender -b --factory-startup --python-exit-code 1 -P excavator.py -- build/lift --edit --swap --wide --lift 10
python changes.py build/excavator build/reach --protect cab.roof
python changes.py build/excavator build/grade --protect stick.pin
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- excavator-wide "$PWD/build/excavator" excavator-wide "$PWD/build/lift"
BLENDER=blender python -m unittest -v test_excavator
```

- **Reach.** Extend the forward box section by 780 mm. The stick,
  bucket and both eyes travel with the new end. The wrist reaches
  6,450 mm. In the close copy 190 names change, including 160 that
  move. The cab, engine house and tracks stay fixed.
- **Grade.** Exchange the five-tooth scoop for a shallower blade.
  The shell half-width grows from 620 to 1,010 mm. Both ears keep
  their centres at ±228 mm from the centre plane. Only `bucket.`
  parts change. Follow the width through the cheeks and cutting edge.
- **Gauge.** Move each bank out 200 mm and widen its supports. The
  whole carriage still stands on the same plane.
- **Lift.** Give the working assembly a posture from 0° to 10°.
  The lift barrels stay the same length. Their direction and exposed
  piston length follow the clevis. The stick and bucket are fixed
  relative to the raised boom. Omit all switches to restore.

A [frame](CONSTRUCTION.md#carrying-a-rigid-assembly) carries each shoe
from its own axes. Twenty pitches cover each flat and eight cover each
half circle. Deriving the straight length from the pitch makes both
returns close without a short last shoe. An earlier layout put the
outer tread bars 3.14 mm below ground at one bend while the play copy
still passed. Check the lowest delivered point of **both** tracks
against zero within 0.01 mm at every level.

| Copy | Parts | Triangles | Construction |
| --- | ---: | ---: | --- |
| Close | 1,619 | 137,192 | Individual shoes with three bars, fixings, hoses, wear runners and controls |
| Play | 721 | 58,656 | Keep each shoe with one bar, simplify wheels, fittings and service lines |
| Far | 132 | 18,228 | Continuous belts with real openings, simpler castings and no trim maps |

## Two different failures

Run each command separately. Each should stop before writing the pack.

```sh
blender -b --factory-startup --python-exit-code 1 -P excavator.py -- build/short --edit --short
blender -b --factory-startup --python-exit-code 1 -P excavator.py -- build/miss --swap --misfit
```

The first retains the 2,290 mm reach limit on the longer stick cylinder.
Restore the long-stroke fit by omitting `--short`. This is a dimension
check between authored pins. The second displaces the attachment 8 mm
while retaining its wrist marker. Centre both eyes on the pin by
omitting `--misfit`. The [test](test_excavator.py) expects a measured
failure. At mid-depth in each bush the drawing probes the delivered
pin and bore along four radial directions, requiring 3 ± 0.15 mm per
sample. A missing surface leaves the clearance unknown.

The guard starts its seam towards −Z so it stays on the outside face
through both bends. The mirror arm starts with +Y projected onto its
first section. Try the [bend and wrist samples](CONSTRUCTION.md#sections-and-joint-checks)
before adjusting either route.

Removing the shared pose would require recomputing each attachment and
marker through the lift. The drawing still chooses the linkage, hose
runs, stroke limits and track pitch. The shell, lines and tread links
are static representations. Selected fits and a ground line cannot
establish load capacity, full interference clearance, hydraulic motion,
terrain following or a running undercarriage.
