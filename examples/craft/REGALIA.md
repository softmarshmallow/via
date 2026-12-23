# Imperial Regalia · The Nine Suns

![A court coat with high teal shoulder armour, golden sun clasps, wide sleeves and a red train on a turned wooden stand](previews/regalia.webp)

Count the nine enamel suns on the front. Two catch the necklaces at the
shoulders, one closes the collar, three hold the belt and three weight
the apron. Turn the coat around to see the gold embroidery crossing the
pleats of the mantle.

## Dress the stand

Start in `examples/craft` with the [Craft setup](README.md#make-one).
[The drawing](regalia.py) uses millimetres, Y up and +Z forward.

```sh
blender -b --factory-startup --python-exit-code 1 -P regalia.py -- build/regalia
via pack check build/regalia/pack.toml
via pack list build/regalia/pack.toml
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- regalia "$PWD/build/regalia"
```

Open `build/regalia/close.glb` or use asset `regalia` from
[its pack](../../spec/assets.md). The origin is under the plinth. The
finial stands 1.742 m above it. Left and right mean the viewer's left
and right looking at the clasps. With the default pack axes, the left
cuff centre measures +542 mm right, 180 mm forward and 921 mm up.

## Cut for a parade

```sh
blender -b --factory-startup --python-exit-code 1 -P regalia.py -- build/parade --edit
via pack check build/parade/pack.toml
python changes.py build/regalia build/parade --protect waist.buckle
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- regalia "$PWD/build/parade"
BLENDER=blender python -m unittest -v test_regalia
```

The two cuts at the top of the drawing set the shoulder offset, sleeve
radius and mantle drop. Compare the new view with the original.

| Decision | Court | Parade | Inspect |
| --- | ---: | ---: | --- |
| Shoulder offset | 225 mm | 280 mm | Each guard travels 55 mm. The chains span the new distance. |
| Bell radius | 158 mm | 218 mm | The gold rim, enamel inlays and lining follow the mouth. |
| Mantle drop | 1,440 mm | 960 mm | The lowest point rises 480 mm. The embroidered rings follow the folds. |

The drawing preserves the 1,247 part names. Of these, 486 only move,
386 change shape and 375 stay fixed. The [test](test_regalia.py)
protects the stand, collar, robe and waist fittings, measures the
mounts through Via, then restores and compares every file. Omit
`--edit` to return to the court cut.

## When the wrist marker is right and the sleeve is wrong

Try fitting the original binding to the larger left sleeve.

```sh
blender -b --factory-startup --python-exit-code 1 -P regalia.py -- build/misfit --edit --misbind
```

The wrist marker is still at the correct position. At the first sample,
`left.binding` sits about 61 mm inside the silk. Omit `--misbind` to
refit it before export. A matching marker alone would accept both
versions.

[Readback](fit.py) supplies the grouped triangles. The drawing owns
these tests on the delivered geometry.

- Sample 16 radii per sleeve, 1 mm inside the lip. Allow 1 mm of
  radial error and 1–2.2 mm of insertion into the binding. Check
  the first 35 mm of the opening along the sleeve axis on rays
  40 mm inside the nominal radius.
- Check the skirt against the stand and mantle, and each sleeve
  against the mantle and hip plates. Keep the train at least 10 mm
  above the floor.
- Cast from each vertex of the two embroidered rings toward the
  mantle along +Z. Require 1.5–3.5 mm of relief. A missing hit
  leaves the spacing unknown.

## Where the fit lives

An attachment supplies a point. It cannot describe how a ring crosses
many folds. In `mantle`, the silk, lining, embroidered seal and borders
share one drape function. Remove it and a new cut needs the fold law
repeated for each layer. Copying the old rings to the shortened cut
leaves some samples without backing within 10 mm. The
[construction report](CONSTRUCTION.md) can tell that a part stayed
fixed, but the maker decides when that is a mistake. The seal uses
a projected relief and the binding uses a signed radial fit. A single
nearest-distance threshold would lose that distinction.

The pleats, inlays and threads are geometry. The metal and wood use
[the existing original finishes](../../ASSETS.md#craft). This is one
static inspection model. Decorative strips are thin surfaces, and
several layers deliberately intersect at seams and fasteners. The
checks cover selected fits. There is no proof of complete clearance,
cloth simulation, load bearing, rigging or gameplay performance.
