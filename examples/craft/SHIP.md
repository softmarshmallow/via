# Caldera

![Three-masted packet with a red sun on the main course, two triangular jibs and a copper and blue hull](previews/ship.webp)

Replace the largest sail without moving the yard it hangs from. Follow
the two ropes from its lower corners down to the wooden chocks at the
rails. Those ropes are the sheets. Their upper ends move with the canvas
while the chocks stay fixed.

## Build and inspect

From `examples/craft`, use the [Craft setup](README.md#make-one).
[The drawing](ship.py) produces one static inspection model.

```sh
blender -b --factory-startup --python-exit-code 1 -P ship.py -- build/ship
via pack check build/ship/pack.toml
via pack list build/ship/pack.toml
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- ship "$PWD/build/ship"
```

Open `build/ship/close.glb` to orbit the model or use asset `ship` from
[the pack](../../spec/assets.md). The pivot is on the underside of the
keel. The drawing uses metres, Y up and +X toward the bow. Under the
pack's default axes, the `main` mount is 1 m right and 29 m up from the
pivot. The `bow` mount is 22.2 m left and 8.8 m up. Set the waterline
and heading in your scene.

## Fit the storm sail

```sh
blender -b --factory-startup --python-exit-code 1 -P ship.py -- build/storm --edit
via pack check build/storm/pack.toml
python changes.py build/ship build/storm --protect main.course.lift.1
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- ship "$PWD/build/storm"
BLENDER=blender python -m unittest -v test_gallery.Gallery.test_ship
```

Compare the two `close.webp` views. In `set_sail`, one curved surface
drives the panel seams, hem, sun and sheet ends. The short cut has 34%
of the original 8.45 m drop. The corners rise 5.577 m, the sun shrinks
and the ladder behind the sail comes into view. The test compares the
named parts in `close.json` before grouping by finish, protects the
other sails, yards, hull and mounts, and requires byte equality on
rebuilding the original. The two yard lifts have `main.course` names too.
They stay fixed. The [regression](test_construction.py) moves one by
100 mm to demonstrate why protecting the yard alone would miss a fault.

Try leaving one sheet tied to the old corner. This should fail before
writing any files.

```sh
blender -b --factory-startup --python-exit-code 1 -P ship.py -- build/broken --edit --miss-sheet
```

Remove `--miss-sheet` to retie it. In `inspect`, the two extremes along
the yard direction identify the lower corners on these flared sails.
On the exported triangles the check allows 0.1 mm for corner height and
distance to the sheet, and requires the rope to intersect its chock.
It also checks for crossings between sails, selected stays cutting
other sails, and a mast blocking the stairs.

The hull follows the stations in `STATIONS`. Copper courses, planks,
rigging and appliqués are modeled. The portholes are dark inserts.
The checks cover selected fits in this drawing. Sailing physics,
strength, complete interference checks, collision and animation are
outside the example.
