# Reviewing a construction edit

This is the contract of the eleven offline [Craft drawings](README.md). It
uses the ordinary [asset contract](../../spec/assets.md). A maker supplies
the part names, frames, attachments and permitted changes. A world still
sees an asset and its measured facts. Other assets need no Craft records.

## A fitting and its seat

Draw a foot at a socket. Move the socket 22 mm. The foot keeps its local
vertices and moves with the socket. A taller foot at the new socket both
moves and changes shape. A different colour under the same finish name
changes the finish. Raising a required bearing 6 mm off its seat fails even
when the two markers agree. The maker chooses the samples and the allowed
separation. A missing surface cannot supply a distance.

* Use unique stable part names. A rename removes one owner and adds
  another. Local coordinates and translations are in millimetres, Y up.
  Preserve a declared translation separately from construction. Rotations
  baked into a drawing's vertices remain local geometry. Never infer a
  frame from a bounding box or a nearly equal set of vertices.
* Compare the parts before static grouping. Report additions, removals,
  translations, changes of geometry and changes of finish independently.
  Keep normals and UVs observable. A finish includes its effective values
  and the contents of the maps used. A new mesh index or triangle offset
  alone is no edit. Compare named mount positions in the same frame.
* Bind the ordered triangle ranges and ownership to the actual export.
  An old owner table for identical triangles must fail even after a pure
  rename. A missing or mismatched record is unknown. Ask for a fresh
  export. A build's triangle numbers never identify parts across builds.
* Inspect the delivered vertices before making fit claims. Keep the
  original precision. A conversion that collapses a face must name the
  part and stop that conversion. A signed separation at chosen samples
  cannot prove a whole solid, continuous support or strength.
* A shared grid may index the same quads for a car panel and a sail.
  The drawing chooses winding, closure, UV scale and the back of the
  canvas. Keep bespoke profiles and branch and weave construction local.

## Regressions

The longer crank carries the grip. The sight keeps the washer supported.
Rush moves the binding cords with the bow. New cathedral bays leave the
west unchanged. A hardtop preserves the car underneath, even if its
triangle offsets change. Widening the gate fig carries its prop and
attached growth but stretches the bough. A shorter sail moves its sheets
and decoration. Moving a protected yard lift by 100 mm must fail with
the part and the discrepancy. Undo regenerates the original files.

## Try the comparison

Run from `examples/craft` with Blender on PATH. The [comparison](changes.py)
itself needs only Python. Use two directories to keep both exports.

```sh
blender -b --factory-startup --python-exit-code 1 -P author.py -- build/run --verify
python changes.py build/run/base build/run/long --protect case
python changes.py build/run/long build/run/barrel --level play --protect arm
python changes.py build/run/base build/run/undo
```

The last comparison has empty `parts` and `mounts`. Try protecting
`grip.knob` instead of `case` in the first comparison. The command fails
and names the 22 mm movement. Repeat `--protect` for additional parts.
An absent protected name is an error even when absent from both builds.

Read the report in the **drawing's** XYZ axes. The mill's socket moves
+22 mm along X. Under the default pack axes this is −22 mm right.
[compare.py](compare.py) and Via measure the exported copies in pack
coordinates independently. Use those measurements for placement.

| Report field | Meaning |
| --- | --- |
| `added`, `removed` | A name entered or left the selected copy. |
| `moved_mm` | Difference of declared offsets, in XYZ order. |
| `reshaped` | The local vertex positions or indexed triangles changed. |
| `reshaded` | The local normals or UVs changed. |
| `refinished` | A finish name, resolved material value or bound map content changed. |

These are exact construction comparisons. Even reordering vertices inside
one part can change its record. They do not infer geometric equivalence,
rotation or intent from a finished mesh. When an entire fitting moves,
use `part.translated(offset)` to carry it. Bake vertices only for changes
that belong in the local mesh. See [the mill](mill.py) and the hanging
roots in [the gate fig](banyan.py).

## Check the delivery

[Export](export.py) writes a digest of the records into the GLB's optional
`extras.craft` field. The accompanying JSON includes the digest of the
finished GLB. [Readback](fit.py) checks both directions before using
triangle ranges. This detects mixed files, including a renamed part with
identical vertex data. Use the original pair for inspection. A tool that
rewrites the GLB or strips extras breaks the association.

**Migration.** Regenerate both sides of a comparison from editable sources.
Older GLBs remain usable as ordinary models. The metadata changes file
hashes even if every mesh buffer matches. Review changes against accepted
pack facts before accepting a replacement. No new pack field is required.

A probe casts inward from the ends of the segment chosen by the maker.
Positive distance means separation, zero means contact, negative means
insertion. If either surface is absent within the segment, the result
is unknown. The [mill](author.py) demonstrates all three failure cases.
The [ship](ship.py) still needs its own closest-point and crossing tests.

A fine branch can survive GLB export and collapse on an integer grid.
After [drawing the banyan](BANYAN.md), try the optional conversion with
NumPy. Expect a failure naming a part and triangle. Keep the original
triangles for close inspection.

```python
from pathlib import Path
from changes import load
from fit import geometry, integer_mm

folder = Path("build/banyan")
model = (folder / "close.glb").read_bytes()
for name, faces in geometry(model, load(folder)):
    integer_mm(name, faces)
```

This local conversion rounds to nearest millimetres, ties to even. It
rejects zero-area triangles and coordinates outside the safe range for
its integer cross product. Passing it cannot establish that submillimetre
gaps or parallel faces survived rounding. No automatic rounding is used
for the drawings' fit checks.

## What the drawings cannot infer

[Challenge 146](../../docs/challenges.md) asks which conclusions transfer
across unrelated constructions. Try the deliberate errors in the four
guides. The drawing checks the delivered coordinates before it writes the
pack. Each error should leave a fresh destination absent.

| Drawing | Evidence that looked sufficient | Counterexample and decision |
| --- | --- | --- |
| [Vesperjaw](LEVIATHAN.md) | Every piece touches a neighbour. | A nine-piece lamp floats free as a unit. Follow a chain to the trunk for this animal. |
| [Imperial Regalia](REGALIA.md) | The binding and sleeve have the same centre. | The old binding cuts about 61 mm into the enlarged bell. Probe the intended radial fit and the opening separately. |
| [Orris](SHIPYARD.md) | A dock foot has the right mount. | Raise the foot 430 mm and the mount still agrees. Test both shoes in the rolled frame. A tiny positive gap can be within the maker's allowance. |
| [Copper Kite](LOCOMOTIVE.md) | Both ends of the rod fit their pins. | A hanger clears the resting pose but blocks the return stroke. Measure the sliding shoe against that particular stop across the sampled poses. |

**What is missing from the report?** There is no independent record of
a rigid turn. All 503 parts carried by the dock appear to change shape.
The locomotive rod also appears to change shape when the crank turns.
[One test](test_shipyard.py) removes a known roll and extension.
[The other](test_locomotive.py) reconstructs a local frame from two
declared pins and a known plane. Both compare the same ordered triangle
corners. Neither can identify a part after remeshing. Keep original
frames when available. Inferring them from a symmetric wheel could
silently choose the wrong spoke.

These examples give a reason to study **declared orientation** in a part
record. A change would have to preserve the translation-only drawings,
distinguish a real bend from a turn and explain how a mirrored bank is
handled. Compare that cost with the two short checks first. No automatic
pose recovery, rig or new pack property follows from these tests.

**Why keep the other checks local?** Requiring an intersection chain for
the engine would reject rods with designed pin clearance. Requiring a
gap everywhere would reject the sea hunter's inserted fin roots. Removing
the shared [probe](fit.py) would repeat the distance sign and missing-hit
rules. Removing the maker's section, fold or linkage would duplicate the
position decisions at every dependent fitting. Share the measurement and
the [edit and restore runner](test_gallery.py). Keep the permitted fit,
protected names and directions with the author. The engine owns
interpolation, animation, collision response and display.

## Why here

[Challenge 145](../../docs/challenges.md) applies [doctrine §4](../../docs/doctrine.md#4-how-a-challenge-is-ruled).
A second edit exposed lost ownership and a moving support. The existing
asset and pack already express the handoff. Remove the local record and
a static batch loses its members. Remove the protected set and an
unrelated rope can move under the sail's name. A shared probe keeps the
sign and missing-hit rules consistent, while the drawing decides where
the test applies (R18, R81). The [grid](shapes.py) shares indexing across
two surfaces. Seam treatment, back faces, stock dimensions, motion and
runtime display stay with the maker or engine.
