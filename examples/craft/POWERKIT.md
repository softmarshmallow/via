# Kiln 24 · fitted service case

![Orange rotary hammer and impact driver in fitted recesses beside sockets, a charger and a spare battery](previews/powerkit.webp)

Exchange the hammer head, give it a deeper battery and recut the foam.
The driver next to it still uses the original battery. Export each tool
on its own to try the same fitting in two different models.

## Open the case

Use the [Craft setup](README.md#make-one) in this directory.

```sh
blender -b --factory-startup --python-exit-code 1 -P powerkit.py -- build/powerkit
via pack check build/powerkit/pack.toml
via pack list build/powerkit/pack.toml
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- powerkit "$PWD/build/powerkit"
```

Open `build/powerkit/close.glb` or use asset `powerkit` from the
[pack](../../spec/assets.md). The drawing uses millimetres. Its origin
is in the middle of the tray at the front lip, +Y up and +Z towards
the viewer. The case stands upright with its lid off. Both tools point
along +X. The closed case and its folding motion are outside this study.

## Refit the upper bay

```sh
blender -b --factory-startup --python-exit-code 1 -P powerkit.py -- build/deep --edit
blender -b --factory-startup --python-exit-code 1 -P powerkit.py -- build/paddle --swap
python changes.py build/powerkit build/deep --protect impact.cell.body
python changes.py build/powerkit build/paddle --protect hammer.collar
python compare.py build/paddle/pack.toml hammer_cell hammer_tip impact_cell impact_tip charger_cell
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- powerkit "$PWD/build/deep" powerkit "$PWD/build/paddle"
```

Follow these decisions in [the drawing](powerkit.py).

- **Deeper pack.** `cell` grows the battery below its slide from 48 to
  72 mm. Its bumper drops by 24 mm. The keyed top, runners, supports
  and tip stay fixed. `well` follows the new depth with 6 mm to spare.
- **Longer nose.** `nose` exchanges the ribbed sleeve and spiral bit
  for a jaw chuck and pierced paddle. The shoulder stays at 157 mm.
  The tip moves from 281 to 328 mm along the tool. The longer pocket
  clears the rack and the flared blade.
- Combine both flags or omit them to restore. At inspection detail
  the battery edit changes 16 named records and the chuck exchange
  changes 72, counting added and removed parts. Each affects just its
  own family and `case.tray`. The [test](test_powerkit.py) protects the
  other members at each level and compares restored files byte for byte.

## Share a fitting across independent packs

```sh
blender -b --factory-startup --python-exit-code 1 -P powerkit.py -- build/hammer --tool hammer
blender -b --factory-startup --python-exit-code 1 -P powerkit.py -- build/impact --tool impact
via pack check build/hammer/pack.toml
via pack check build/impact/pack.toml
BLENDER=blender python -m unittest -v test_powerkit
```

These separate assets, `hammer` and `impact`, have the same slide
origin and expose `cell` and `tip` mounts. In each matching copy,
the test compares the complete [construction records](CONSTRUCTION.md)
for the stock battery. All 19 inspection members agree, including
local geometry, shading, pose and finish. Mesh ranges may differ.

| Copy | Triangles in the case | What to inspect |
| --- | ---: | --- |
| Close | 62,264 | Punched vents, dial marks, fasteners and a double spiral |
| Play | 38,960 | Fewer ribs, simpler rolls and half-resolution metal maps |
| Far | 23,048 | Main profiles, coloured badges and fitted seats. The vents close and the small ribs and spirals disappear. |

These authored reductions preserve the sampled fits. The engine decides
how far away to draw each copy. No switching or frame budget is assumed.

## Catch three bad fits

Try each failure separately in an unused folder. Remove the last flag
in each command to repair the drawing.

```sh
blender -b --factory-startup --python-exit-code 1 -P powerkit.py -- build/key --jam
blender -b --factory-startup --python-exit-code 1 -P powerkit.py -- build/pinch --edit --pinch
blender -b --factory-startup --python-exit-code 1 -P powerkit.py -- build/snag --swap --pinch
```

1. A 2 mm sideways key error leaves the marker alone. The first
   rail measures 2.50 mm instead of 0.50 mm. Centre the key.
2. The old pocket under the deep battery gives −18 mm at the bumper.
   Recut the floor of the opening.
3. The longer chuck clears its shoulder, yet the rack crosses the old
   foam. Widen the pocket around the new head.

Before writing a pack, each complete copy checks 32 distances on the
delivered triangles within 0.01 mm. Each slide contributes four side
clearances and four deck contacts. Two more samples check the chuck
seat, two check the bumper and four check the tool supports. A missed
surface stops export. A separate crossing test compares the two tools
and charger with the cut lining. Samples and triangle crossings leave
containment, continuous insertion, loose accessory retention, electrical
function and strength unproved.

Without `cell` and `socket`, the hammer, driver and charger would each
repeat the slide design. The shaped pocket is still hand drawn. One
depth follows the battery, while the alternate opening needs a second
outline. A bounding box would lose the foam between the grips. Inferring
a cut from every visible triangle would also copy the small ribs and the
spiral into the lining. The maker chooses the insertion direction, what
the foam supports and where fingers need room. The existing pack carries
the finished models independently of those choices.
