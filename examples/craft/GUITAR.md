# Sundial · Concert archtop

![A carved walnut archtop with two bound sound holes, a pierced tailpiece and six strings](previews/guitar.webp)

Change the outline and depth of the body. Cut away one shoulder, then
both. The two bridge feet must sit on the new arch while the strings,
frets and head stay in place. Turn it over to see a sun set into the
back, between two strips of marquetry.

## Draw and inspect

Start in `examples/craft` with the [Craft setup](README.md#make-one).
The [drawing](guitar.py) uses millimetres. Its origin is under the tail
button. Y points towards the head and Z out of the soundboard. The
preview rotates the camera to fit the long neck.

```sh
blender -b --factory-startup --python-exit-code 1 -P guitar.py -- build/base
via pack check build/base/pack.toml
via pack list build/base/pack.toml
python compare.py build/base/pack.toml nut bridge
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- guitar "$PWD/build/base"
```

Use asset `guitar` from that [pack](../../spec/assets.md). Open
`close.glb` to inspect the peg windings, screw slots and dial marks.
The play copy drops those details. The far copy also simplifies the
rolled edges, curves, metalwork and finishes. Keep both openings,
six strings and the inlays at all three distances.

## Recut the shoulders

```sh
blender -b --factory-startup --python-exit-code 1 -P guitar.py -- build/star --custom
blender -b --factory-startup --python-exit-code 1 -P guitar.py -- build/single --custom --edit --swap
blender -b --factory-startup --python-exit-code 1 -P guitar.py -- build/twin --custom --edit --double
python changes.py build/star build/twin --protect head.inlay --protect neck.fret12
blender -b --factory-startup --python-exit-code 1 -P guitar.py -- build/split --explode
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- guitar-explode "$PWD/build/split"
BLENDER=blender python -m unittest -v test_guitar
```

* `--custom` replaces just the pearl diamond on the head with a star.
* `--edit` changes the waist from 240 to 296 mm, depth at the tail
  datum from 74 to 96 mm and crown rise from 19 to 26 mm. In `draw`,
  try changing the dimensions passed to `Bowl` for the deeper body.
  `Bowl.carve` lifts the stations on the top, back and binding. It also
  sets the underside of each bridge foot. The rail stays level.
* `--swap` cuts away the right shoulder, adds a second pickup and
  notches the guard to fit it. Use `--double` instead for two cutaways.
  Both cuts also work on the narrow bowl. Follow `outline` for the
  change from two to four cubic arcs per recut shoulder.
* `--explode` separates the plates, hardware, neck, head and strings
  for inspection. It deliberately omits the assembly checks and mounts.
  Omit all switches to restore the original. The [test](test_guitar.py)
  requires the original bytes on undo.

## Read the finished joins

Try adding `--edit --misfit` to the first Blender command with a fresh
output folder. The marker stays put but the left foot lifts 2 mm. The
drawing must refuse the export and tell you which foot to reseat.

The [joint checks](CONSTRUCTION.md#sections-and-joint-checks) read back
four points under each shoe and one on each saddle, allowing 0.02 mm
either side of contact. The binding measures 3 mm in plan normal to its
edges within 0.001 mm. Follow the slots through their tightest turns.
If the lip doubles back inside a notch, round the notch or narrow
the lip. A guard that fits the wide waist can cross itself at the
narrow one. Check the second pickup on both. The neck has a separate
facing test. A reversed D section can survive export faithfully.

`skin` asks Blender to triangulate the border and the enclosed curves.
On the top those curves cut through. On the back they divide one skin
between wood and inlaid rays. Each triangle has one owner. Use the
source indices to lift the original points. Reusing the triangulator's
rounded coordinates on one side of a joint left thousands of unmatched
edges even though the copy passed pack inspection. Here every edge of
the wooden shell, including the lining, must meet one reversed edge at
exactly the same exported positions. The test moves one part of the
sun by just 0.02 mm to break this agreement.

That last check belongs to this closed shell. Applying it to every
piece would reject legitimate open meshes. Edge pairing alone cannot
prove absence of folds or internal crossings. Six sight lines sample
the openings. They do not measure the whole passage or prove a
working instrument. The inlays on the neck and guard are raised
decorations. Construction, fits and detail choices stay with the
maker. The engine chooses when to switch copies.
