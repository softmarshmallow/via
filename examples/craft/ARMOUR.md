# The Thorn Guard · A fluted field harness

![A dark steel cuirass with gilded wing relief, silver shoulder plates and a pierced visor on a walnut stand](previews/armour.webp)

Give the right shoulder a red rosette. Now widen the shoulders by 90 mm
and take 50 mm out of the waist. The wings on the breast spread with the
steel, while the rosette travels 45 mm without stretching. Exchange the
pierced visor for an open grille and a high comb. Keep the badge through
both changes.

## Try the redesign

Start in `examples/craft` with the [Craft setup](README.md#make-one).
The [drawing](armour.py) uses millimetres, Y up, +Z towards the viewer.
Left and right are as seen from the front. Via measures right from the
opposite side, so the right shoulder's +215 mm X reports as −215 mm
in the pack. The origin lies under the centre of the stand.

```sh
blender -b --factory-startup --python-exit-code 1 -P armour.py -- build/field
blender -b --factory-startup --python-exit-code 1 -P armour.py -- build/award --custom
blender -b --factory-startup --python-exit-code 1 -P armour.py -- build/broad --custom --edit
blender -b --factory-startup --python-exit-code 1 -P armour.py -- build/lists --custom --edit --swap
python changes.py build/award build/broad --protect helm.bowl.outer
via pack check build/lists/pack.toml
via pack list build/lists/pack.toml
python compare.py build/lists/pack.toml left right jewel pivot
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- armour "$PWD/build/field" armour "$PWD/build/lists"
```

Open `build/lists/close.glb` or use asset `armour` in its
[ordinary pack](../../spec/assets.md). To look behind the plates,
generate a separate inspection copy with `--explode`. It omits the
mounts and skips the fit tests. Use the `armour-explode` camera.
Omit the switches to restore the field harness.

## Fit the ornament

The two measurements live together in `Cut`. Try editing `BROAD`
in the drawing. The shoulder coordinate controls the bells and the
swell of the chest. The waist radius also sets the flared skirt and
the leather belt. The medallion and stand stay fixed.

* `Cut.breast` takes an angle from the breastbone, a fraction of the
  height from belt to neck and a radial lift. Use the same function
  for both skins of the shell, for the chased feathers and for the rear
  straps. Their widths follow the drawing's curved coordinates. Rivets
  and the small shoulder plates keep their own physical dimensions.
* `mask` sets the projecting prow of both face coverings. On one,
  remove cells for twelve slots and return the steel at the cut edges.
  On the other, draw thirteen bars between the rolled rims. The pivot
  bosses, eye slit and bowl stay put.
* `RIBS` locates the three applied ribs on each cheek in radians.
  Sample the underlying sheet at these angles as well. Otherwise the
  chord of a coarser cheek can pull away from a rib even though both
  are drawn from the same surface. Play reduces angular sampling and
  uses smaller maps. Far drops most small studs, crown and shoulder
  ribs and upper thorn details. The visor ribs and openings remain.

## Find two false passes

Run each command separately. The drawing rejects both before writing
a pack.

```sh
blender -b --factory-startup --python-exit-code 1 -P armour.py -- build/raised --misfit
blender -b --factory-startup --python-exit-code 1 -P armour.py -- build/coarse --coarse
```

A marker alone misses an 8 mm lift of the breast jewel. Even a single
centre reading passed on the original convex keel, where the foot
stood about 0.85 mm off the close shell just 7 mm to either side.
A flared pad now takes the flat foot. Check the centre and four points
7 mm away against zero gap, plus the 3 mm radial wall at the centre.
Each test allows 0.03 mm.

Dropping the extra rib stations passes close and detaches the second
rib on play. Restore the samples by omitting `--coarse`. Adding one
midpoint per cheek also worked for the original relief, but lost
contact after the tapered ribs were thinned. Keeping their angles
costs a few more triangles and keeps the decision in one place.

The [tests](test_armour.py) compare all three copies and require
byte-identical restoration. The drawing measures exported faces.
It checks two rays through the eye slit and two through the central
vents. The ribs must enter the face sheet, or the grille bars must
enter both rims. Both coverings must meet the pivot bosses at the
straps. Missing members leave the fit unknown. These are selected
contacts on a static display piece. Hidden insertions, overlaps at
the shoulders and neck, and open-backed relief are intentional.
The tests establish neither continuous support nor articulation.
See the [construction contract](CONSTRUCTION.md).
