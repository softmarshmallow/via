# The gate fig

![A wide banyan canopy spans a path between a fluted trunk and a column of aerial roots](previews/banyan.webp)

An old banyan grows across a path. Make room for a wider gate while
keeping the trunk and the western crown fixed. This is a single
landmark, 10.94 m tall. For a stand of related trees, see the
[reference broadleaf](../vegetation/README.md#reference-broadleaf).

## Build and inspect

Start in `examples/craft` with the [Craft setup](README.md#make-one).

```sh
blender -b --factory-startup --python-exit-code 1 -P banyan.py -- build/banyan
via pack check build/banyan/pack.toml
via pack list build/banyan/pack.toml
```

Open `build/banyan/close.glb` or use asset `banyan` from that pack.
Its origin is on the ground beside the path. The drawing uses metres
and +Y up. East is model +X, so the `prop` mount at the foot of the
eastern column has a **negative** right coordinate in Via's pack frame.

## Widen the passage

In [banyan.py](banyan.py), follow `span` from `draw` into `arch` and
`canopy`. Move the east prop from 3.7 to 5.7 m along X. The bough
stretches, the suspended roots spread out and the eastern crown follows.
Watch the small fern at the trunk end of the arch stay in place.

Read `prop` from its local X origin. The column and its attached growth
move together by 2,000 mm. The fruit cluster at 53% of the span moves
1,060 mm. Each root in the inner curtain follows its own point on the
bough. These 167 parts keep their local geometry. The arch, its wrapping
roots and two crown branches account for 27 actual shape changes.

```sh
blender -b --factory-startup --python-exit-code 1 -P banyan.py -- build/banyan-wide --edit
via pack check build/banyan-wide/pack.toml
python changes.py build/banyan build/banyan-wide --protect trunk
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- banyan "$PWD/build/banyan" banyan "$PWD/build/banyan-wide"
BLENDER=blender python -m unittest -v test_gallery.Gallery.test_banyan
```

Compare the two `close.webp` files. Omit `--edit` to restore the original.
The test checks the measured mounts and the exact set of changed parts
(194 of 491), then compares the restored files byte for byte. Try
`--obstruct` alone to grow the inner curtain too long. The drawing names
the first root blocking the opening and stops before writing. Shorten
the drop in `east.inner` or move its attachment outside the path.

## Follow a branch

Each station in `wood` gives X, Y, Z and radius. Flutes and thin lips
follow each bend. `crown` seeds a spray from its branch name so changes
on one branch leave the others alone. Leaves have cupped fronts and
separate backs. The wood reuses the original [Craft finish](../../ASSETS.md#craft)
called `turned`, tinted and nonmetallic. The foliage and fruit use solid
colours. [Export](export.py) groups the static pieces by finish into
15 meshes. `close.json` keeps part names, hashes and triangle ranges.

`inspect` checks the exported triangles. The arch must intersect the
trunk and prop. At 4.44 m high both arch and prop must reach at least
120 mm forward and back from the neck centre. The prop must meet the
ground plane within 0.01 mm. A box 2.2 m high and 3.6 m deep must stay
clear as its width grows from 2 to 4 m. The check rejects even an
overlapping triangle bounding box, so it can flag a near miss.

This inspection model has 409,866 triangles. The joints intentionally
interpenetrate. The checks cover this drawing on flat ground. Physical
strength, terrain fit, collision shapes, navigation, wind and distant
detail remain outside the example. A measured pack footprint encloses
the crown and cannot describe the walk-through opening.

[All drawings and preview instructions](README.md#reproduce-the-gallery)
