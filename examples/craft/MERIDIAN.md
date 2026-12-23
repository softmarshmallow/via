# Meridian Arc 17

![The telescope and fluted grip stay fixed behind eleven cutouts in the graduated brass frame](previews/meridian.webp)

A hand-held slope sight. Open [the drawing](meridian.py) at `Drawing`.
Lengths are millimetres. The pointer turns around the spindle, with angles
measured to the right from the plumb line. The red lip picks out the
middle cut. The glass and scale are decorative.

## Build and inspect

Use the [Craft setup](README.md#make-one) in `examples/craft`. Start with
the inspection model. This example has one authored level.

```sh
blender -b --factory-startup --python-exit-code 1 -P meridian.py -- build/meridian
via pack check build/meridian/pack.toml
via pack list build/meridian/pack.toml
```

Open `build/meridian/close.glb` or use the Godot command below.
[Export](export.py) groups 252 static parts into 16 meshes by finish.
The adjacent JSON retains their names and triangle ranges. In a Via pack
use asset `meridian`. Its pivot is the spindle. The front marker is 18 mm
forward, the eye is 180 mm below the spindle. For a ground display use
`pivot = "base_centre"` in a **separate** pack and measure it again.
The original pivot is for holding the instrument.

## Turn the pointer

The pointer and clamp are made together at 17°. Try a second reading
at −23°. The 40° clockwise turn about +Z carries all 36 `index.`
parts, including the screw slots. The spindle, scale and mounts stay put.

```sh
blender -b --factory-startup --python-exit-code 1 -P meridian.py -- build/left --pointer -23
python changes.py build/meridian build/left --protect pivot.lock.east
BLENDER=blender python -m unittest -v test_meridian
```

Look for `rotated` on every index part. Only origins away from the
spindle also report `moved_mm`. The tip turns with the arm, preserving
its painted surface. Try the same switch with `--radius 172 --land`
below. The regression checks the exported triangles at both sizes and
redraws the original byte for byte. These are static readings. The test
does not check clearance through a sweep.

## Widen the scale

Change the radius from 148 to 172 mm. The sector, pierced ribs, pointer
and clamp follow the larger scale. Hold the telescope, grip and both
grip anchors fixed. Run this first command on its own. It should fail.

```sh
blender -b --factory-startup --python-exit-code 1 -P meridian.py -- build/wide --radius 172
```

The lower washer now spans a cutout. The drawing stops before writing
over any prior output. In `ribs`, follow the outline for −30°. Add the
wider bearing face with `--land`, leaving its long opening in place.

```sh
blender -b --factory-startup --python-exit-code 1 -P meridian.py -- build/wide --radius 172 --land
via pack check build/wide/pack.toml
python changes.py build/meridian build/wide
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- meridian "$PWD/build/meridian" meridian "$PWD/build/wide"
BLENDER=blender python -m unittest -v test_gallery.Gallery.test_meridian
```

Compare the two `close.webp` images. Watch the clearance between the
telescope and outer arc grow while the red lip remains on the centre
opening. The regression checks the changed members, protected parts,
measured mounts and exact restoration. Omit both flags to redraw the
original. In the change report, `index.arm` changes shape. The clamp,
shoe, yokes, forks and coloured tip travel in the pointer's direction.
Their local metal and enamel coordinates stay with them.

`check_fit` samples the finished triangles. At 0.5 mm pitch all 400
points in a 10 mm square on the lower washer must meet the web or the
rib. Allow insertion up to 0.51 mm and no positive gap. Separate rays
check the centre of every opening in the web alone. These are local
drawing requirements. The samples leave intervening space and physical
strength untested. Via measures the pack independently.

[All drawings and preview instructions](README.md#reproduce-the-gallery)
