# Reviewing a construction edit

These [Craft drawings](README.md) exercise the [offline Python API](../../spec/craft.md)
and the ordinary [asset contract](../../spec/assets.md). A maker supplies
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
  Preserve a declared pose separately from construction. Rotations
  baked into a drawing's vertices remain local geometry. Never infer a
  frame from a bounding box or a nearly equal set of vertices.
* Compare the parts before static grouping. Report additions, removals,
  translations, rotations, changes of geometry and changes of finish independently.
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

## Carrying a rigid assembly

Write the part in its own axes. Place it in the leaf, then carry the
leaf on its hinge. For example, in millimetres and right-handed degrees,

```python
lever = Frame.turn("x", 90, at=(4, 0, 0))
leaf = Frame.turn("z", 90, at=(10, 0, 0))
parts = leaf.carry(lever.carry([handle]))
tip = leaf.point(lever.point((0, 2, 0)))  # (10, 4, 2)
```

The child acts first. A frame maps a point to R times the point plus
the origin, and a direction to R times the direction. Use the drawing's
own units until converting to millimetres. Only finite proper rotations
are accepted (orthonormal within 1e-12 per entry). Draw a mirrored
part with its own winding. Never sneak a reflection, stretch or shear
into a pose.

In a part record, `rotation` is the composed three-by-three matrix in
row order. Absence means identity. `moved_mm` measures the origin delta.
`rotated` can occur alone or alongside a move, local bend, shading edit
or finish change. Compare authored values directly, without fitting
triangles or discarding small edits. Use the same local axes for both
exports. Re-export both sides when migrating a previously baked turn.
A round part can turn in place without moving its centre.

Bake the pose once into the grouped positions and normals. Preserve UVs,
winding and independent local fingerprints. Mounts remain positions.
Check the delivered copy separately. Neither a hierarchy for animation
nor a new pack property follows from this record.

Try the [double doors](DOOR.md). A swing carries the glass and lever
together. Press the lever in the open leaf and the glass stays still.
The [small control](test_rigid.py) reads a tilted triangle and its normals
back from the model, rejects a reflection and protects a part rotating
in place. To restore an assembly regenerate the original inputs. Two
opposite floating-point turns need not multiply to the exact identity.

## Sections and joint checks

These are conventions of the offline drawings. They use the existing
[pack detail list](../../spec/assets.md#33-lower-detail-copies).

* For an open run, give the first cross section a direction. Project
  it into the plane perpendicular to the first tangent and carry that
  unit direction into each successive plane by the same projection.
  A run along X turning towards Y can carry Z throughout. A fixed Y
  guide crossed with the last tangent would collapse instead. Reject
  an unusable direction, repeated station or reversal by name and
  station. Change the guide, split the run or sample the bend more
  closely. The drawing owns the path, section, winding, seam and any
  deliberate twist. This operation does not close a loop.
* At a declared joint call `require_gap` on the two named members along
  the chosen segment. Give the signed target and inclusive tolerance in
  millimetres and the remedy. For a 3 mm pin gap with 0.15 mm tolerance,
  3.1 passes and 11 fails. Negative targets can describe insertion.
  Both numbers must be finite and the tolerance nonnegative. A missing
  member or missed face leaves the gap unknown. A failure identifies the
  members and sample and distinguishes an unknown from a discrepancy.
  The maker still checks obstructions and any absolute seat positions.
* Give `write_pack` a `close` copy and whichever of `play` and `far`
  were drawn. Require matching models and records under those names
  before writing anything. A close copy and a play copy bind only
  `play.glb` as detail, even in a folder containing an older far copy.
  List both lower copies finest first regardless of input order.
  Reject unknown levels and a missing main model. Regenerate the
  requested set together. Unselected files are left alone. The separate
  [mount comparison](compare.py) expects all three levels.

Try the failing bend from the [section tests](test_sweep.py) with NumPy.
Omit `start` to see the fixed guide fail at station 2. Supplying the
first seam lets the rail keep its centreline.

```python
from shapes import spar

rail = spar("rail", "iron", [(0, 0, 0), (2, -1, 3), (2, 6, 3)], 0.1, start=(1, 0, 0))
```

The default keeps the rigging's original fixed guide, the coordinate
axis least parallel to the first tangent. It rejects a collapsed cross
product or successive seam directions a quarter turn or more apart.
That automatic choice can change when the first tangent changes. For
a moving frame, rotate an explicit `start` with the path. The projected
direction also has limits. [section_sides](../../sdk/python/via/craft/shapes.py) needs unit tangents
(squared length within 1e−12 of one). A remaining direction of length
at most the square root of double precision epsilon is unusable. The
same bound on the sum of adjacent unit directions detects a reversal.
Stations count from zero. Resampling a curve can change the seam.
Even a steady seam can run through a kink. A round spar that doubles
back far enough to turn a side triangle inward needs another bend
sample or a different section. This local check cannot detect crossings
between distant spans or guarantee clearance around the run.

For joint checks in Blender, construct one [Joints](../../sdk/python/via/craft/fit.py) per delivered
copy. The checker reuses a member's triangle tree within that copy.
Here is one sample from the [excavator](excavator.py) in drawing axes.

```python
from fit import Joints, geometry

joints = Joints(dict(geometry(model, record)), record["level"])
x, y, _ = record["mounts"]["wrist"]["at_mm"]
gap = joints.require_gap(
    "stick.pin", "bucket.eye1", (x, y, 228), (x + 88, y, 228),
    target=3, tolerance=0.15, remedy="Centre the bore on the pin.",
)
```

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
uses Python and NumPy. Use two directories to keep both exports.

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
| `rotated` | The declared local axes changed in the drawing. |
| `reshaped` | The local vertex positions or indexed triangles changed. |
| `reshaded` | The local normals or UVs changed. |
| `refinished` | A finish name, resolved material value or bound map content changed. |

These are exact construction comparisons. Even reordering vertices inside
one part can change its record. They do not infer geometric equivalence,
rotation or intent from a finished mesh. When an entire fitting moves,
use `part.translated(offset)` or [carry it in a frame](#carrying-a-rigid-assembly). Bake vertices only for changes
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
the test applies (R18, R81). The [grid](../../sdk/python/via/craft/shapes.py) shares indexing across
two surfaces. Seam treatment, back faces, stock dimensions, motion and
runtime display stay with the maker or engine.

[Challenge 147](../../docs/challenges.md) concerns the **second pose**.
With translations alone, a roll looked like 503 changes of shape and
shading on the dock. A crank turn gave 116 on the locomotive. Recovering
the pose from two pins checked one rod, but could not tell whether its
bushes turned with it. On the [sight](MERIDIAN.md), moving the slotted
fastener by its centre alone left its slot behind. The door needs two
turns about different axes. Without the shared frame, every drawing
would have to compose these turns for origins, points and normals, and
a protected fitting turning in place would still lack its own signal.
Keep the arithmetic in [Craft](../../spec/craft.md#2-parts-and-frames). The ordinary asset
already crosses the compiler boundary. The author still specifies the
pivot, the rigid members, any deformation and the acceptable clearances.
No inference about a supplied mesh or continuous motion follows.

## Refit at three distances

[Challenge 148](../../docs/challenges.md) asks what survives a second
construction edit and a change of detail. Start with the
[four drawings](../README.md#refit-a-model-at-three-detail-levels).
In each guide, `--edit` changes a dimension or layout and `--swap`
replaces a component or tenant. Use a fresh folder for each export.
Compare like levels with `changes.py --level play`. To check attachment
positions across levels, run `compare.py` with the required names.
It measures each GLB independently. Neither comparison proves contact.

| Drawing | Change and protect | Failure to reproduce | Evidence after repair |
| --- | --- | --- | --- |
| [Kestrel](test_excavator.py) | Extend the arm. Keep both track banks and cab. | An early close shoe dipped 3.14 mm below zero while play passed. A displaced bucket still has its marker. | The floor minimum of each bank and eight pin samples are checked in every copy. |
| [Copper Hour](test_storefront.py) | Insert a bay while protecting the opposite frontage. | A low shelf entered the aisle by 70 mm between 27 empty rays. | Keep triangle bounds out of the reserved box. Check the floor separately. This conservative test can reject a slanted surface that actually clears. |
| [Kiln](test_powerkit.py) | Increase battery depth without moving the slide. Exchange the head separately. | With the old pocket the lowered bumper has −18 mm of clearance. A paddle can intersect the side even at the correct depth. | Measure depths and check wall crossings. Compare the same battery's named records in standalone hammer and driver packs. |
| [Tideway](test_pump.py) | Shift one bank by 500 mm and change the drive. Keep the opposite bank and headers. | Flange gaps pass with a bypass too close to the cabinet. | Check the cabinet margin and pipe label independently of sampled flange and support distances. |

### What the next maker still has to supply

1. **A route and its frame.** The [excavator](EXCAVATOR.md) supplies
   a starting direction on the mirror arm and guard. The [pump](PUMP.md)
   uses a declared plane, bend radius and tangents for its elbows.
   Neither method determines how to close a spatial loop.
2. **Part ownership and negative space.** Removing the battery drawing
   would repeat the key and slide across both tools and the charger.
   Removing the shop's bay layout would split the positions of glass,
   support and sign. Yet neither a battery shell nor a window determines
   hand access, packing foam or a customer's aisle. Specify those
   allowances directly. A tight fit and a deliberate gap need different tests.
3. **What can disappear.** Shared grouping and mount measurement avoid
   four copies of the pack writer and comparison code. The drawings still
   choose which bars, studs and mouldings to drop. A missing required
   surface stops the relevant measurement. Cosmetic omission alone
   should not invalidate a distant copy.

Apply [doctrine §4](../../docs/doctrine.md#4-how-a-challenge-is-ruled).
The second edit needs repeatable placement, comparison and a way to
reject bad fits. The existing [asset contract](../../spec/assets.md)
already carries the models. Keep these decisions beside their drawings.
Challenge 149 narrows the shared work to [three conventions](#sections-and-joint-checks).
Removing the projection repeats the same calculation in the fig and
sea hunter. A fixed guide pinched the excavator guard to a line and
twisted the locomotive hose even though the faces had area. The
[strip test](test_sweep.py) reads corresponding radials back from both
exports. Removing the [gap check](test_fit.py) restores five independent
decisions about misses and tolerances across four drawings. A missing
hammer collar once skipped its own test. The recipe now requires it
by tool choice. Correct seal readings still cannot establish cabinet
clearance. Removing the [copy check](test_construction.py) leaves callers
to prevent a play-only detail list binding a missing or stale far file.

All views show static copies. A pack check, a measured drawing, a
rendered impression and a playable installation answer different
questions. Switching distance, actual draw calls, controls, collision
and movement through the assembled scene remain with the engine.

## Can it get there?

[Challenge 150](../../docs/challenges.md) starts with an edit that
leaves every required mount in place. The answer depends on the
question the maker asks of the delivered geometry. Try the
[four drawings](../README.md#check-access-through-an-assembly).

| Drawing | Protect during the second edit | What still goes wrong |
| --- | --- | --- |
| [Sol 35](CAMERA.md) | Keep the coupling and body when enlarging or exchanging the lens. | Seven seat and tab readings pass. Raise the release and the lever crosses it at −35° on the way to lock. |
| [Relay 12](ESCAPE.md) | Keep the first flight, turn and ladder when inserting a rest. | A service lip between two tread readings obstructs the climb. A separate fault removes a support strip. |
| [The Cartographer’s Room](INTERIOR.md) | Fit a passage or tear two walls. Preserve the sash, desk and supply lines. | A distant lath can block the passage. Play alone can fill one side of the breach. |
| [Marlin 28](FORKLIFT.md) | Move the shoes or swap the head. Leave the load fixed through entry and after deposit. | A standalone pallet can pass pack check and leave 6 mm under the seated fork while blocking entry. |

### What transferred

Before trying the truck, keep the test from the [camera](test_camera.py)
fixed. Name the moving and protected parts, define required contact
and check the delivered faces in a common frame at ordered poses.
Include a blockage away from the final fit, a legitimate gap, a missing
member and a repair. Run the checks separately on every detail copy.

The [truck](test_forklift.py) needs no camera dimensions or turning
rule. The input can even be two exports made separately. The fork
top is at 110 mm during entry and at 128 mm when bearing. The first
crossing in the jammed example is 750 mm short of full insertion.
The camera uses an axial approach and a twist. Its starting and ending
poses both clear the button. Removing the intermediate tests accepts
both bad edits. Checking every pair indiscriminately would also reject
deliberate contact. A missing lug or brace leaves the answer unknown.

**What is still manual?** Each maker chooses the member pairs, the
pose sequence and the repair. Only the maker can distinguish a channel
from a bearing, a seated gap from travel clearance and an absent part
from an empty passage. The original two searches agreed for a single
obstruction. A [second stop](#which-part-hits-first) exposed the cost
of writing them separately.

The [stair](test_escape.py) already has another answer. Use
`review.geometry` for a prescribed strip and support line through static
geometry. The [room](test_interior.py) needs two explicit wall cuts
and checks on what remains. A path cannot identify the missing half
of a stud. Neither case needs the moving pair search.

### Inspect the right copy

Check geometry before placing a rigid group, then check the placed
copy against its surroundings. The truck's upright rack pose exposed
coincident strap and lid faces that a tilted copy missed after rounding
to micrometres. End the straps at the lid and support the next chest on
the bands. On the camera, intersect the strokes of each letter before
turning it around the bezel. Triangulating a complete curved inscription
had left a sliver that reversed after widening the lens. Check the
exported triangle directions too. See the [surface review](../surface-review/README.md)
for the limits of exact tests on rounded coordinates.

By [doctrine §4](../../docs/doctrine.md#4-how-a-challenge-is-ruled),
these second edits warrant reproducible examples. Ordinary
[assets](../../spec/assets.md) already carry the result. Construction
records belong to offline editing. The game chooses interaction, collision
geometry, simulation, visibility and when to change detail. No pack
reader needs to reproduce an author's fitting test.

## Ordered access and export checks

[Challenge 151](../../docs/challenges.md) concerns this example's own
drawings and writer. The [asset format](../../spec/assets.md) stays
independent of these checks.

### Which part hits first?

In [fit.py](fit.py), give `crossings` one copy's named triangles in
mm, its level, moving and fixed name pairs, and a nonempty ordered
sequence of [frames](shapes.py). Each frame moves the same rigid group
from its supplied pose. These are absolute poses, never accumulated
deltas. Frame zero means the first pose in the sequence.

For example, let a right blade meet its brace at −750 mm and a left
blade meet a stop at −350 mm. Approach from −1,100 mm in 50 mm steps.
Report the right blade first at index 7, even with the left blade
listed first. Yield each crossing pair once per pose, in pose order
then by moving and fixed name. A repeated pose is a separate sample.
The caller may stop on the first result or retain later evidence.

Require the poses, pairs and every named surface before reporting a
result. An empty selection or missing evidence leaves access unknown.
Keep intentional contact out of the crossing pairs and check it with
separate samples. A result describes triangle intersections at the
supplied poses only. A clear sample can miss containment or a collision
between samples.

The [camera](camera.py) keeps later results to check whether the
endpoints also fail. The [forklift](forklift.py) needs only the first
pair. Both use the same order. Without it, testing one whole blade
before the next put the second obstruction first. One index per fixed
part and one per moving part at each sample serve all its pairs.

On the [double doors](DOOR.md#a-stand-in-the-swing), the same search
turns the leaf about an off-centre pin. A sign catches either handle
at 16° with clear endpoints. The drawing supplies the extra translation
that keeps the pin still, the angle spacing, and which leaf is fixed.
Neither the search nor the pack needs to know what a hinge is.
See the [order controls](test_fit.py), [two stops](test_forklift.py)
and [mirrored signs](test_door.py).

### Preserve a face through export

The [writer](export.py) must preserve a drawing's face direction after
placing and grouping its parts. Compare geometric area vectors in the
same axes. Rotate the local triangle before adding its origin and
compare with the actual float32 positions in the GLB. Keep the
zero-area check. A negative dot product signals reversal. Zero or
nonfinite evidence leaves the direction unknown. Reject either with
the owner, local triangle and a repair. Preserve deliberate backs.
Shading normals and a camera view cannot decide winding.

Try (0, 0, 0), (5, 0, 0), (2, 0.001, 0) mm in a part turned 55° about Z
at (55000, 20000, 0) mm. Its signed double area changes from +0.005
to about −0.00203 mm². Move it nearer the origin or give the last point
a 0.01 mm rise. Both repairs retain the orientation.

An area check alone missed this. Without the [writer check](test_construction.py)
each maker would have to retain a reference direction until readback.
Keep the [lens inscription test](test_camera.py) too. It knows which
way the lettering must face even if the source itself is wrong.

### What a surface count means

Run [surfaces.py](surfaces.py) on one exported drawing. It uses the
installed [surface review library](../../spec/static-review.md#4-competing-draw-faces).
From this directory, after [making the mill](README.md#make-one), try

```sh
python surfaces.py build/mill
python surfaces.py build/mill --level play --limit 2
```

Use the GLB with its [paired records](changes.py). The report identifies
the file by SHA-256 and level. The command keeps all delivered triangles
in one frame, including triangles within a single part or batch. It
separates `same` and `opposed` by geometric winding. Each `pairs` total
counts triangle pairs. For each direction the report shows the first
five distinct pairs of owners in library traversal order and counts
all matches for each retained pair.
`omitted_pairs` counts triangle pairs outside those groups. Set `--limit`
to another nonnegative group count, or zero for totals alone. The limit
bounds the examples in the report. The search still indexes all faces.

Each group has one witness. Read `first` and `second` as the owner and
zero-based triangle number **within that owner in this build**. The
point is a vertex of the overlap patch on the first triangle in µm.
The area in mm² and separation in µm apply to this triangle pair only.
Never sum areas as if they were disjoint. For example, stack two
identical right triangles with 10 mm legs and one reversed copy in the same
part. Expect one same-facing pair and two opposed pairs. Each witness
has area 50 mm². Change the part name and reuse the old JSON. Expect
an unknown result and a request to regenerate the pair.

Rounding from the delivered positions directly to integer micrometres
introduces up to half a micrometre per axis. Allow 1 µm per face for
that rounding alone. Check that conversion preserves area and direction.
The step between adjacent float32 values already reaches about 122 µm
near the far end of the shipyard. A finer reporting grid cannot recover
lost detail.

The search checks parallel triangles with positive common area and no
extra proximity allowance. The rounding bounds sum to 2 µm, so every
retained candidate is `unresolved`. Rounding can change slope or coverage.
A zero count cannot establish clearance, contact or freedom from flicker.
Where appropriate, [inspect the original shared frame](../surface-review/README.md)
separately. Never discard distinct placements. A missing or stale copy,
lost area, reversed triangle or unsupported numeric range stops this
inspection with an error. Findings alone leave the command successful.

On the original mill, look for `hearth` and `neck` under `same.groups`.
The close copy gave 240 triangle pairs for that one joint. One witness
points to a patch at Y = 115000 µm. Coordinates are exact fractions
on the rounded model. Examine the joint in the drawing before deciding
whether either part should yield. Compare the names across edits.
Changing the tessellation can change both counts and triangle numbers.

The [controls](test_surfaces.py) exercise the Craft inspection. Without
it each drawing would need to bind owners to grouped geometry, guard
the unit conversion and collect results. A screw on the [guitar](GUITAR.md)
shared space with a pearl ray. Inspecting the named pair led the maker
to move the screw. On the [forklift](FORKLIFT.md), a rack fault gave
108 same-facing triangle pairs before refitting and zero after. By
contrast, one close export per gallery drawing gave 25,584 same-facing
candidates across ten of the 24 drawings. The cathedral alone accounted
for 20,125. No count supplies a target for the maker.

Keep this inspection optional. The [review library](../../lib/review/surfaces.py)
already measures the patches. A mandatory pass would need to infer
exposure and ownership from geometry alone. The maker decides which
boundaries are shared and the host supplies rendering evidence
([R81 and R83](../../docs/doctrine.md)).

This is the shared responsibility in [challenge 153](../../docs/challenges.md).
Craft reads its own static copies and explains the results. The existing
library computes the intersections. The maker chooses the repair, if any.
Revisit the boundary when another drawing needs the same decision and
removing the shared code would force the author to repeat it. Supplied
models need no Craft records to work in a pack.

## Redesign a finished object

Start with a fitted drawing. Give one part a special treatment with
`--custom`. Keep it for a change of proportions with `--custom --edit`.
Then add `--swap` to rebuild a major assembly. Omit all switches to
restore the original. Follow each drawing's guide for commands.

| Drawing | Local choice | Resize | Rebuild | Changed names at each step |
| --- | --- | --- | --- | ---: |
| [Oriole 62](RACER.md) | One side wallet | Longer tank, shorter seat | Raised pipes, fork, front wheel and light | 12 → 51 → 362 |
| [Thorn Guard](ARMOUR.md) | Shoulder rosette | Broader chest, narrower waist | Grille and comb | 10 → 310 → 104 |
| [Sundial](GUITAR.md) | Pearl star | Deeper arch, wider waist | One cutaway, then two with `--double` in place of `--swap` | 1 → 67 → 32 → 17 |
| [Folio 42](TYPEWRITER.md) | Raised red Q | Wider carriage | Recast body, fifth row and reordered letters | 2 → 121 → 262 |

Each number counts distinct entries in the close [part comparison](changes.py)
against the preceding build, including additions and removals. For
example, in the typewriter guide compare `build/proof` with `build/wide`,
then `build/wide` with `build/ledger`. A large count can be intended.
Protect the basket through both changes and inspect Q separately.
Compare each detail level with its own predecessor.

### What the switches cost

The switches replay designs already drawn. The four recipes take 437
to 977 lines apiece including profiles, checks, export choices and CLI.
Making the second design took new drawings and repairs. In particular,
the guard and lamp needed a second clearance test, the breast jewel
needed a seat, the guitar inlay needed a shared edge and the paper
rollers needed to follow the sheet.

* Keep a local description of the surface that carries a fitting.
  On the [visor](test_armour.py), adding a midpoint to the cheek worked
  for three and five ribs at three levels. Thinning the ribs from
  2–3 mm radii to 1.4–1.7 mm left just one of those six cases attached.
  Sampling at each rib angle passed all six. It cost 40 or 120 more
  triangles on the outer sheet for the two layouts. Try `--coarse`
  to see what happens without the extra stations.
* Ask which boundaries must actually coincide. A cut sound hole and
  an inset sun share a carving method. One stays open. The other gets
  a second material inside the same edge loop. The [guitar test](test_guitar.py)
  moves the inlay by 0.02 mm to break the join. Directly passing a
  bowl and an inlay choice to the drawing reproduced four packs exactly.
  The command line makes those designs easy to find and repeat.
* Ask what a passing measurement leaves out. Removing the
  [motorcycle](test_racer.py) crossing check lets a low lamp through
  all three copies with 48 mm between guard and tyre. The existing
  triangle queries suffice once the maker names both parts.

### Try another maker's problem

Carry the same rules to the [keyboard](test_typewriter.py). Q keeps its
identity when it moves two row pitches forward. A row number would
refer to the wrong cup. A repeated legend would also be ambiguous.
In that case give the keys separate names before choosing an insert.

For a regular bank, use a pitch. For six unequal keys, centre the row
from the six cup widths and the gap. Widening TOTAL from 33 to 50 mm
changes five other centres. An ordinary running sum handles this in
one width edit. The calculation belongs with this keyboard. The
[pen strokes](lettering.py) also serve the camera dial, so the two
drawings share the stroke data and triangulation.

Keep these decisions with the drawings. The [pack](../../spec/assets.md)
can carry any independently supplied model. Its mounts cannot tell the
maker how a rib should enter a sheet, which inlay to retain or where
to allow contact. These checks cover selected joints of static copies.
Motion, detail switching and visual acceptance remain with the host
and artist.
