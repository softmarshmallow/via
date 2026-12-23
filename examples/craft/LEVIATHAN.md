# Vesperjaw

![Teal deep-sea hunter turning beneath a forked amber tail, with a hanging lure and ribbed fins](previews/leviathan.webp)

Slim the body under a dorsal crest, fit four more vertebral arches and
lengthen the fin. Keep the head, jaws and tail intact. Follow one bone
through a change of shape, then find a loose fitting that a point check
would miss.

## Build and inspect

From `examples/craft`, use the [Craft setup](README.md#make-one). This
[original drawing](leviathan.py) makes one static inspection model. The
pivot is the jaw hinge. The hunter measures roughly 28 m along its
bent body from the snout to the tail root, excluding the fan. The mouth
opens towards model −X and +Z. The upper tail turns back over the head.

```sh
blender -b --factory-startup --python-exit-code 1 -P leviathan.py -- build/leviathan
via pack check build/leviathan/pack.toml
via pack list build/leviathan/pack.toml
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- leviathan "$PWD/build/leviathan"
```

Open `close.glb` to orbit the fins or place asset `leviathan` from the
[pack](../../spec/assets.md). The pose extends well below the pivot.
The ribbed membranes have two faces with opposite lighting normals.
The scales return to the skin along three edges. The light organs,
whiskers and pupils are modeled. Colour suggests light in the lure.
An engine would supply actual illumination.

## Refit the crest

```sh
blender -b --factory-startup --python-exit-code 1 -P leviathan.py -- build/lean --edit
via pack check build/lean/pack.toml
python changes.py build/leviathan build/lean --protect head.jaw --protect tail.web
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- leviathan "$PWD/build/lean"
BLENDER=blender python -m unittest -v test_leviathan
```

Compare the amber ribs and the height of the first ray in the two
`close.webp` views. The pack bounds barely tell this story. The extremities
stay fixed. The `crest` marker on the skin moves from (−3317, −1520, 2516)
to (−3369, −1520, 2214) mm in pack right, front and rise. In the
[construction report](CONSTRUCTION.md) +X means left, +Y up and +Z front.

* `SPINE` gives XYZ and section radii in metres. In `skin`, the change
  tapers away from station 3.6. At its strongest the vertical radius
  loses 360 mm and the lateral radius loses 170 mm. Scales, their edges
  and fin roots sample this same surface.
* `vertebrae` distributes 12 or 16 exposed dorsal arches between the
  same two stations. Each arch carries a long ray. Number from the
  shoulder and redistribute the existing slots. There are four new
  arches, four new rays and eight new veins. This convention would need
  explicit names to preserve a particular exception through a middle
  insertion. The drawing omits the internal skeleton.
* `fan` samples the curved web once. The rays, veins and spots follow
  those samples. In `crest` the first ray gains 1.03 m of rise relative
  to its seat. The [test](test_leviathan.py) protects the head and tail,
  checks the new parts, measures the two mounts and verifies byte-for-byte
  restoration when the original drawing runs again.

## Two failures to try

Both commands should stop before writing a model. Omit the last flag
in each to repair the drawing.

```sh
blender -b --factory-startup --python-exit-code 1 -P leviathan.py -- build/gap --edit --miss-root
blender -b --factory-startup --python-exit-code 1 -P leviathan.py -- build/loose --loose-lamp
```

The first retains the new marker but leaves one root on the old section.
[Opposing probes](fit.py) read a **+246 mm gap** on the exported triangles
where the ray should enter the skin by 60 mm, within 10 mm. A missed
sample is unknown. Each ray must also intersect its own bony arch.
Contact with some other bone would be insufficient.

The second slides the lamp, socket and seven cage ribs off the stalk.
Every piece still touches a neighbour. In `connected`, start at the
trunk, discard pairs with disjoint bounds, then follow intersections of
delivered triangles. All nine parts become unreachable together.

## What needed a local rule

The crest check alone passed with eight small facial markings floating
clear of the skull. Tying those positions to the jaw sections repaired
them. Without the chain check the maker would need to inspect each
attachment separately or risk missing the whole loose lamp. Without
`skin` the same section edit would need separate corrections for the
scales, fins, arches and marker.

This animal deliberately overlaps parts. A chain can pass through an
unintended crossing. An enclosed piece with no surface intersection can
fail. Neither result proves strength, full clearance or suitability for
another asset. The ring frame assumes the tangent stays away from the
Z axis. Texture mapping, thin silhouettes, fin folds and the pose still
need visual review. Skinning, swimming, collision and runtime detail
choices remain outside this drawing.
