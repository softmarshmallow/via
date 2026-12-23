# Appearance · Offline material authoring

**Ratified · 20 December 2026 · In the `libvia` wheel since 1.0.0a3.**
[R87](../docs/doctrine.md#the-second-edit-in-appearance) set the [scope](../docs/appearance/rfc.md#ratified-scope).
The owner approved this chapter as Draft 2, with its [cases and reference vectors](#8-conformance).
This chapter defines no new world key, pack field, build file, command
or SDK signature. See the [Python host guide](../docs/sdk-workflow.md#measure-a-surface)
for the direct calls and the [roadmap](../docs/appearance/roadmap.md) for what was built and checked.

[Painted rail](#1-one-cut) · [Sources and edits](#2-what-the-maker-declares) ·
[Calculations](#3-geometric-results) · [Transfer](#4-using-the-results) ·
[Export](#5-which-output-is-current) · [Placement](#6-selected-placements)

## 1. One cut

A maker shortens a painted wooden rail from 252 to 210 mm at the right
end. The scratch on the left stays on the timber. The short scratch on
the right goes away with the offcut. The artist supplies a picture for
the fresh end. Cutting alone adds no scratches.

At four pixels per mm, keep the first 840 of 1,008 columns on the long
face. Each 42 mm repeat still occupies 168 columns. By default all
recorded damage stays with the original material. Suppose the maker
had already enabled a rule exposing undercoat within 3 mm of the
current right edge. Only that rule follows the identified new end.
It now acts on the last 12 retained columns. Undo restores the former
end, the lost scratch, the earlier rule setting and the binding.

The trim removes exactly one repeat. Even a shifted grain pattern
could look right. The [3 mm saw loss](../docs/appearance/painted-rail.md#close-a-3-mm-saw-gap)
shows how to check the source positions when two cut faces meet.

Now replace the whole rail with an unrelated one of the same name.
Nothing establishes where the old scratch belongs. A preview can omit
it with a warning. Hold the affected export until the maker resolves
the relationship or permits that omission for that output.

The [illustrated drawing and edit history](../docs/appearance/painted-rail.md)
give the source choices, edit order and recovery. This works without a
world, a Craft drawing or a procedural interior.

## 2. What the maker declares

The **source** is what must remain available to make the edit again.
A **result** is a calculation, mask or finish derived from those inputs.
An **output** is something the maker requests for use elsewhere, such as
a data image, a model and its files, or a world with a particular pack.
A preview is never a final output.

Only require inputs that the requested result uses. A supplied finished
model, image or mask can be used directly. Without Appearance, the
[ordinary asset contract](assets.md#1-the-rule-m1) is unchanged. In
particular, world [paint materials](assets.md#26-materials) retain their
existing meaning.

### 2.1 Source decisions

| Subject | What has to be known |
|---|---|
| Part and surface | Which source revision, which face or region, its extent, units, local axes and mapping to the artwork. Identify any separate detail copies that use it. |
| Recipe | Its version, fixed order of operations, replaceable ingredients, defaults and which channels each operation affects. Include input versions, colour or data interpretation, physical repeat, phase, filtering, exceptions and any named seeds used. |
| Mark or effect | What it follows, which part it affects and the evidence for its location. Keep earlier events separate from present geometry. |
| Delivery | Requested outputs, their dependencies, intended bindings, transfer precision and any explicit fallback permissions. A placement effect also needs §6. |

A source revision must identify the actual input contents. A filename,
timestamp, current build ID or matching part name alone is insufficient.
An unchanged input can be referenced. No copy of an unrelated drawing
or global edit history is required.

### 2.2 Following an edit

**Recorded damage follows the original material by default.** Store
its location when it is authored, even if it runs along an edge.
Following the current edge requires an explicit rule. On a recut,
re-evaluate an active rule from its inputs. Do not save its previous
result as damage or move recorded marks with it. A cut creates no
wear of its own.

| What the effect follows | Meaning on rebuild |
|---|---|
| Original material | Intersect the saved support of the mark with the surviving material. Retain its source coordinates, scale and phase. A partial cut clips it. A proven complete removal is a resolved absence. |
| Current boundary | Follow the named edge or its unique successor established by the edit or the maker. A missing or ambiguous successor leaves the rule unresolved under §5. |
| Earlier event | Map the declared earlier mark onto the surviving part. Moving a fitting today does not move its former seat. Without an earlier event, create no historical mark. |
| Present placement | Recompute the requested effect from the selected receiver and blockers. Preserve the independent history and protected regions. |
| Newly exposed face | Use a declared face image or sample an explicitly supplied interior at the cut. A long-face photograph alone gives no interior. |

A supported edit supplies a unique mapping for each required surviving
point or proves its removal. The mapping may come from the drawing,
a retained rigid frame, registered artwork or an explicit remap. Do
not infer it from vertex order, similar geometry or a reused name.
An unlocated mark and a removed mark have different outcomes under §5.
Replacing a source image changes its consumers only. A rigid turn moves
a part and its attached marks together. Undo re-evaluates the restored
sources, including previous relationships, choices and bindings.

### 2.3 Painted wood

The initial recipe covers opaque colour. Start with the wood image,
cover it with the undercoat, then the top coat. The maker can replace
each ingredient and the selections that expose it. At a sample, a deep
chip exposes wood, a shallow scratch exposes undercoat, and otherwise
the top coat remains visible. Deep removal wins where they overlap.
The optional worn strip removes only the top coat. It cannot put paint
back on bare timber. Keep marks separate from the colour they reveal.

**Recolour an existing coat** by changing its colour wherever that
coat remains visible. Keep its coverage, the saved damage and every
deeper exposure. Changing the top coat leaves exposed undercoat and
wood alone. Changing the undercoat leaves exposed wood alone. Applying
a fresh coat over existing damage is deferred.

A protected selection excludes the specified operations on the named
channels. Preserve the value from before each excluded operation.
No change to relief, gloss or geometry follows from an edit to colour.
Use the cut-end choice separately. An ordinary image crop is sufficient
when it preserves these decisions. Other recipes must make their own
order and overrides explicit. Arbitrary layer rearrangement is outside R87.

## 3. Geometric results

Each result identifies the quantity, its source and revision, the frame
of the query and answer, units, domain, assumptions and precision. It is
usable without evaluating a finish. Use finite quantities. Report absent,
ambiguous, unsupported or invalid inputs to the caller. Never substitute
a plausible number for a missing result.

### 3.1 Original material coordinates

Use a right-handed frame on the original blank. State the origin and
positive axes. Local lengths in this chapter are millimetres. Convert
declared input units once. Retain fractional millimetres at cuts and
sample centres. The world plan lattice does not quantise local artwork.

Let `p` be a point in the current piece frame. Let `R` map the piece's
unit axes into the blank and `t` be its origin in the blank. The result
is the point `R p + t` in the blank. The axes are orthonormal and
right-handed. A correspondence supplied in the other direction must be
inverted. A world point must first be taken back into the piece frame.
Do not treat deformation or an unknown reflection as a rigid turn.

A cut retains the original positions of both surviving sections.
Track which piece owns the query even when two surfaces coincide.
For example, remove the strip between X = 100 and 103 mm and slide
the right piece 3 mm left. At the joint, assembly X = 100 mm maps to
blank X = 100 mm on the left piece and 103 mm on the right. Measure
the loss between the two **cut planes**. The centres of the nearest
surviving image samples lie farther apart in the blank.

Coordinates say where to sample. The maker supplies what is there.
Fixed face coordinates may already provide the answer. A reused
end image alone cannot demonstrate that the original positions survived.

### 3.2 Directional visibility

Use a planar receiver and an explicit list of filled rectangular
blockers in planes parallel to it. Work in one orthonormal receiver
frame. Each rectangle specifies its own orthonormal in-plane axes,
centre, positive half extents and positive height above the receiver.
Each direction points from the receiver towards the covers and has
positive normal component. Its slope `s` is the pair of in-plane
components divided by the normal component.

For each rectangle at height `h`, the direction from receiver point
`p` intersects its plane at `p + h s` in receiver coordinates.
Express the intersection relative to that rectangle's centre and axes.
If both absolute coordinates are at most the corresponding half extents,
the path is blocked. Include sides and corners. Count a path only once.
Weights must be finite, nonnegative and have a finite positive sum.

**Open fraction** is the sum of weights on unblocked paths divided by
the sum of all weights. Its range is zero to one. With weights 1, 2, 1,
blocking only the middle direction leaves one half open. Given valid
directions and weights, an explicitly empty list of covers means fully
open. Missing or unknown cover information leaves the query unresolved.
A roof with an opening cannot be treated as its enclosing rectangle.

The maker supplies the paths, weights and covers. Geometry determines
visibility. A recipe decides how that exposure affects the finish.
Moving a cover can change present visibility. A saved stain follows
its declared history. The game owns live weather.

### 3.3 Distance to a rectangular boundary

The query point and the rectangle are in the same plane. Use the
rectangle's orthonormal axes and positive half extents. Return the
nonnegative Euclidean distance in mm to the nearest point on its
four finite sides, together with **inside**, **on** or **outside**.
Beyond a corner the nearest point can be the corner itself.

For coordinates `x, y` relative to the centre and half extents `a, b`,
let `u = abs(x) − a` and `v = abs(y) − b`. If both are negative, the
point is inside and the distance is `min(−u, −v)`. If their maximum
is zero, the point is on the boundary and the distance is zero.
Otherwise the point is outside and the distance is
`sqrt(max(u, 0)² + max(v, 0)²)`.

A 100 × 60 mm rectangle has 30 mm clearance at its centre.
A selected single edge can locate a strip on a known face. An open
line alone cannot classify an interior. For the same rectangle and
units, Via's [region measure](numbers.md#55-measures-from-a-feature)
`sd` is positive inside. Its magnitude gives the boundary distance.
The region measure `d` is zero throughout the interior. The
[Blender study](../docs/reports/appearance/a8/consumer/README.md)
used a different encoding, negative inside. Negate the region
`sd` for that encoding and represent the boundary as zero.

## 4. Using the results

The programmatic route returns the requested results and diagnostics
directly. The optional offline route supplies a registered frame,
numbers or data images with enough instructions to recover the same
meaning in a material tool without writing integration code. A caller
may take one quantity alone. Neither route requires Via's final shader.
A recipient who wants only the finished model can skip both.

### 4.1 Point queries

The reference is the geometry of the declared inputs after the stated
unit and frame conversions. The conformance targets for
**direct queries only** are maximum absolute errors of **0.001 mm**
per coordinate or distance and **0.000001** for the open fraction.
Report a boundary distance together with its side (§3.3). Use the
same targets for direct answers supplied offline. Sampled grids
follow §4.2 whether delivered as tables or images.

These limits bound reporting error against the supplied geometry.
They cannot improve the precision of the inputs. The length limit
is 1/250 of a rail pixel. The fraction limit is smaller than one step
of a 16-bit map spanning zero to one.

Determine side, path membership and inclusion at an edge before
rounding. A tolerance on a number never widens a rectangle, authorises
a different side or turns a blocked path into an open one. If the
necessary classification cannot be established, report uncertainty.
The discrete result takes precedence over a rounded display value.

### 4.2 Sampled transfer

Include the surface and extent, units, axis directions, origin and row
order, dimensions, sampling positions, channel meanings, data ranges,
decoding rule, error bounds, treatment of ties and unsupported regions.
Identify data channels explicitly so a colour transform cannot alter
them. A replacement image must have the required registration or an
explicit conversion. Do not clamp an out-of-range result into a
seemingly valid value.

The initial image convention uses a rectangular grid. Measure from the
lower left along the declared axes. For width `W`, height `H` and
`N × M` samples, cell sizes are `Δx = W/N` and `Δy = H/M`. All four
inputs are positive and counts are integers. The centre of zero-based
cell `i, j` lies at `((i + ½) Δx, (j + ½) Δy)`. In a top-first file its
row is `M − 1 − j`. Nearest sampling uses the containing cell. At an
internal grid line choose the higher index, at the outer maximum use
the last cell. Do not extrapolate outside the declared domain. Report
a different tie rule in an outside tool before relying on a boundary.

For each channel give a maximum absolute error at the **centres** in
decoded units. Include calculation, conversion, storage and decoding.
For example, a linear unsigned channel with `b` bits over `[lo, hi]`
and rounding to nearest, ties to even, contributes at most
`(hi − lo) / (2 (2ᵇ − 1))` from quantisation alone. A 160 mm span
encoded in 16 bits can therefore lose about 0.00122 mm. This is one
encoding choice. No image format or bit depth is mandatory.

An implementation can evaluate a whole row together. For example,
one projected cover can block a run of centres, including both ends
when they lie on its edges. Overlapping covers on the same path
still count once. For the same encoding, each centre must give the
same code as measuring it individually and applying the declared
rounding rule. A direct probe retains its own position and precision.

State the sampling method and any filtering or resolution changes
used at the destination. An error bound at the centre alone does
not guarantee a nearby point is on the same side. Provide the
distance sign convention or a separate side channel. A decoded value
whose uncertainty spans the boundary cannot establish a side by itself.

**Minimum protection.** Suppose the maker allows protection beyond
a minimum margin `m` around a rectangle. Use nearest sampling of
signed distance, positive outside. Let `E` bound the decoded centre
error in mm, including registration error. The whole cell is safely
beyond the margin if

```text
decoded distance > m + E + ½ sqrt(Δx² + Δy²)
```

The last term is half the cell diagonal. The signed distance anywhere
in the cell differs from its value at the centre by at most that much.
Protect all other cells when using this rule. It may protect extra
area. Filtering and reduced resolution each need a separate bound.

**Place an exact boundary.** If the effect must begin exactly beyond
the specified line, excess protection also fails. Classify against
geometry with the declared inclusion rule, or show that the delivered
method gives the same classification. A rounded number alone cannot
settle equality. If the requested output cannot meet the requirement,
hold it under §5. Offer a direct query when that would resolve it.

The [V2 Blender measurements](../docs/reports/appearance/a8/consumer/README.md#where-a-sampled-answer-changes-the-decision)
show both hazards. Coordinates here are in mm from the centre of
the study face. The two grids have one and two samples per mm.

| Query | Geometry | Nearest samples on the two grids |
|---|---|---|
| Distance at (52.11, 32.11) | 2.984 mm outside the rectangle, within the 3 mm margin | 3.536 and 3.182 mm. A simple threshold would allow gloss too close. |
| Open fraction at (24, 42.125) | 25% open, counting the cover edge as blocked | About 50% on both. Visibility jumps at the edge, so the distance bound cannot be applied to it. |

## 5. Which output is current

A request identifies the intended source revisions, desired outputs
and which outputs have to travel together. Derive each result from
its relevant inputs. A change to artwork, mapping, history, recipe,
seed, selected geometry, export settings or permission makes previous
evidence for the affected result insufficient until checked again.
Keep unrelated work independent. A previously prepared file can be
reused after verifying its inputs, binding and contents.

| Outcome | What the maker receives |
|---|---|
| Resolved | The requested result with its source relationship and verified binding. Known removal of a mark is a resolved edit. |
| Explicit fallback | The approved substitute or omission for this source, relationship, reason and output. Identify it in the report and check the resulting binding. |
| Unresolved | Explain the uncertainty. Label any preview incomplete and identify every omission or provisional choice. Hold the affected output and everything that needs it. |

Check permission against the source revision, relationship, reason
and requested output on every attempt. Permission to omit a missing
mark on a distant copy cannot cover a different source, an ambiguous
match or a close copy. The distant copy can travel alone if requested
separately. Hold the close copy and any pair requiring both. Continue
independent exports. Permission never bypasses an invalid model, pack
or build.

**Keep each revision complete.** Stage the proposed replacement
separately, including external images, buffers and bindings. Confirm
that every required member is resolved or explicitly permitted.
Verify the entire group before selecting it as current.

If interrupted before selection, keep the last complete revision
intact and label it as earlier. On a first export there is none.
After selection, new readers must find the complete new group.
A reader spanning the change must never receive a mixture. On
retry, recheck inputs, permissions and contents before reuse.
Preserve the source for undo. Do not edit disposable build outputs
or change the compiler's [replacement rules](build.md#13-writing-and-replacing-a-build).

The [V3 hatch study](../docs/reports/appearance/a8/recovery/README.md)
found that the pack checker accepted both an old pair and an old close
model paired with the newly permitted distant copy. Structural validity
alone cannot establish the requested revision. V3 ran completed jobs.
The [separate interruption checks](../docs/reports/appearance/19/README.md#1213--replace-the-whole-group)
cover a stopped writer and a reader spanning selection.

Report the requested revision, affected part or placement, mark or
input, reason, affected outputs, earlier revision if present, and an
action the maker can take. Distinguish a missing relationship from
multiple possible matches. Allow explicit remapping, a supplied mask,
deliberate removal or a permitted fallback. An unattended request
reports incomplete whenever a required output is held, even if
independent outputs succeeded. No new compiler diagnostic or numeric
exit code is assigned here.

**Repeatability.** With the same source contents, versions, settings
and named seeds, a rebuild and an undo must recover the same selections,
decoded channels and bindings. Record the versions and conversions
needed to reproduce an external handoff. A recipe change that alters
meaning requires a distinct version and explicit regeneration.
[World build determinism](numbers.md#9-same-text-same-bytes-r26) still
applies. Renderer frames and encoders in third-party tools carry no
new byte equality promise.

## 6. Selected placements

Share compatible deliveries by default. Keep each placement's source
choices, history and permissions independent, even when they lead to
the same file. Recompute placement effects only on a requested offline
rebuild and only for explicitly selected placements. Ordinary copies
keep their existing finish. A standalone asset needs no world.

The authoring host checks the source build and the proposed build
outside the compiler.

1. **Resolve the source.** Build and check the ordinary world and pack.
   Select a hand-authored placement or a producer input that can choose
   an asset for the intended member. Join checked builds by full instance
   name, never row index. The name identifies the row. The author's
   selection and correspondence establish continuity. A generated name
   alone grants no authority to override a producer. See
   [identity §6](identity.md#6-why-no-override-by-id).
2. **Prepare.** Resolve the explicitly paired receivers and blockers.
   Use the [asset frame](assets.md#23-the-asset-frame) and
   [instance transform](build.md#8-instances). Plan columns are mm,
   height is metres after sink, facing is clockwise in millidegrees.
   Apply the model conversion in `to_asset` and the instance scale
   once each. Express the query geometry in a common physical frame.
   Bounds suffice only when they describe the required surfaces.
   Include authored history independently of the world build ID.
3. **Stage the candidate.** Use ordinary model bindings, asset choices
   and pack inputs. Split the assignment when an edit requires a
   different finish for one placement. Share again when undo restores
   compatibility. Equal pixels alone do not establish compatible
   geometry, placement, collision, detail copies or game identity.
4. **Check the candidate.** Build and check it separately. Verify the
   actual assignments and referenced contents. Recheck the inputs used
   to prepare each finish, including placement transforms, receiver and
   cover geometry, asset facts and history. Compare material bindings
   and unaffected placements with the intended result. Report changes.
   If an assignment changes a fact used to derive its own finish, hold
   the affected outputs and their dependants. Do not silently iterate
   or patch a build.

In the [V4 Godot comparison](../docs/reports/appearance/a8/world/README.md),
moving either selected pad's cover changed that pad alone. Undo
restored sharing. Removing a spill changed one finish even though the
source world build ID stayed the same. One candidate lowered the pad
by 20 mm, changing the gap used in preparation from 2,500 to 2,520 mm.
The candidate passed Via's checks. The study detected the change and
excluded it. The offline workflow must hold such an assignment.

An ordinary model with its referenced files, directly or through a
[checked pack](assets.md#81-via-pack-check-pack), is the game handoff.
A structural check cannot certify which revision the artist intended
or how it looks. The [static world export](build.md#153-gltf-export-the-second-reader-enginesgltf)
is a separate reader. The game owns lighting, rendering and live weather.

## 7. Basis and limits

[Fixed UV mapping](../docs/appearance/workflows.md), Houdini's
[Rest Position](https://www.sidefx.com/docs/houdini/nodes/sop/rest.html)
and [Liu et al. on solid wood](https://www.cs.cornell.edu/projects/wood/)
are precedents for retaining a sampling frame. [Wong et al.](https://ttwong12.github.io/papers/imperfct/imperfct.html)
and [Lu et al.](https://graphics.cs.yale.edu/publications/context-aware-textures)
are precedents for separating geometric inputs from appearance choices.
The rectangle calculations use ordinary projection and Euclidean
distance. The limited domains, recipe order, precision,
selection and recovery rules here are Via's design, informed by the
[four local comparisons](../docs/appearance/validation.md).

The workflow does not infer interiors or human use, support arbitrary
material graphs, define a weather simulation or require a new compiler
mechanism. The [division of responsibilities](../docs/appearance/rfc.md#decision-matrix)
stands. The [host SDK](../docs/sdk-workflow.md#measure-a-surface) names
the direct queries and documents its [first offline format](../docs/sdk-workflow.md#hand-off-data-to-a-material-artist)
and [painted wood recipe](../docs/sdk-workflow.md#paint-a-wooden-face).

## 8. Conformance

The [CLI runner](conformance.md#1-what-a-case-is)
can observe an ordinary model, pack and build. The offline authoring
checks also need the maker's request, the state of each source and
what a reader receives. A passing CLI case cannot establish those
facts. The [review record](../docs/appearance/plan.md#conformance-review)
distinguishes the results available today.

### 8.1 CLI cases

Store and run one folder per case under
[`spec/cases/appearance/`](cases/appearance/) with a `case.toml` as
[conformance.md](conformance.md) specifies. The cases share a
[textured triangle](vectors/appearance/scene/panel.gltf) and use the
two existing one-pixel images from the [material file case](cases/assets/material_file/).
They require no Appearance commands or artist inputs.

| Case | Milestone | Observable result |
|---|---|---|
| [`supplied_model`](cases/appearance/supplied_model/case.toml) | M7 | Bind the supplied model unchanged. Removing its image fails with `pack.missing_file` even with a different image beside it. |
| [`mixed_pair`](cases/appearance/mixed_pair/case.toml) | M7 | The old pair and both combinations of old and new copies pass the structural pack check. Bind the new image on both models and build with the distant copy in its own slot. |
| [`interrupted_stage`](cases/appearance/interrupted_stage/case.toml) | M7 | Interrupt a separate candidate build between the two renames in [build §13](build.md#13-writing-and-replacing-a-build). Preserve the earlier build and sources byte for byte. Change the requested binding before retry. Match a cold build and leave neither intermediate directory. |
| [`assignment_drift`](cases/appearance/assignment_drift/case.toml) | M7 | A valid replacement with 20 mm of sink preserves the named plan position but lowers the pivot. Undo recovers the original build ID and files. |

### 8.2 Offline reference vectors

Each named `vector` table supplies an input and expected observations.
Use the file's fixture unless a row specifies a change. Start each
vector afresh. Keep ordered edits in sequence and run alternatives
independently. These are test values. A field such as `reason` names
the distinction a report must convey. No public field name, diagnostic
spelling, encoding or particular way to stage files is required.

| Owner and source | Observations to compare | What must fail |
|---|---|---|
| Recipe · [rail](vectors/appearance/rail.toml) | Compare selected colour, coverage, remaining marks, scale and bindings. Check partial clipping, a recorded seat, a registered replacement mask, an active edge rule and undo. | Replacing every matching colour repaints wood. A cut alone adds no wear. An unregistered mask or an ambiguous edge cannot silently supply a finish. |
| Coordinates · [frame](vectors/appearance/rail.toml) | Invert the declared placement, including the rigid turn. Compare the physical source point at each piece and the independent mask result in §8.3. | An unknown owner at the join, a reflection or a scaled basis cannot supply a unique rigid result. |
| Geometry · [visibility and distance](vectors/appearance/geometry.toml) | Compare path membership, weighted open fraction, nearest finite side or corner, and side before rounding. Exercise overlapping covers and rotated axes. | Empty and missing covers differ. An opening, invalid weights or a line with no interior cannot supply the requested result. |
| Studio handoff · [transfer](vectors/appearance/geometry.toml) | Compare the same physical probes directly and on two grids. Decode the supplied codes as data. The outside finish uses its own gloss choice. | A leaking 3 mm margin, extra protection on an exact edge, an unbounded filter change or a lost registration invalidates the affected transfer. |
| Host · [recovery](vectors/appearance/recovery.toml) | Check a labelled preview, every dependent output, the independent badge, report and earlier revision. Compare remap, supplied mask, removal and undo. | A far-only omission cannot release the close model or pair. Vary the source, mark, reason and output independently. Reject stale and mixed references even when the pack passes. |
| Host · [interruption](vectors/appearance/recovery.toml) | Observe the complete group before and after selection, at restart, on retry and during a read that spans selection (§8.4). | Missing or stale external contents, early selection, a reader seeing mixed revisions or a retry using revoked permission. |
| Host · [placement](vectors/appearance/placement.toml) | Compare the actual assignments, touched placements and unaffected copies. Change one cover, both covers, then undo. Change only history at the same world revision. | Row order, a generated name or equal pixels cannot override the authored choice. Hold a candidate that moves the receiver or invalidates its inputs. |

For coordinates and distances use §4.1 per component. Use the fraction
limit for direct visibility. For a sampled result compare against its
centre reference and the declared bound in decoded units (§4.2).
The example codes use the specified rounding. Calculate ideal decoded
values from the codes and ranges before comparing a consumer's declared
precision. A discrete choice, membership, index, binding or required
file must agree exactly. Compare all required observations. A missing
observation cannot count as a pass. An optional `wrong` entry gives a
specific result that must fail on the named field.

### 8.3 Saw loss

Use the [separate edit on the full rail](../docs/appearance/painted-rail.md#close-a-3-mm-saw-gap).
Check `rail_saw_marks` by crossing out 12 columns. Compare that result
with `frame_saw_planes` and `frame_saw_centres` independently.

| Observation | Left | Right |
|---|---:|---:|
| Joined X at the cut, mm | 100 | 100 |
| Original X at the cut, mm | 100 | 103 |
| Position in the 42 mm repeat, mm | 16 | 19 |
| Nearest surviving column in the blank | 399 | 412 |
| Original X of its centre, mm | 99.875 | 103.125 |

The three cream marks retain 16, 0 and 32 samples. Undo restores
16, 16 and 32. The restored 1,008 columns include the missing strip.
A continuous lookup from joined X alone gives 16 mm on both sides.
That fails even if the end swatches look identical. Require the piece
identity when querying the join.

### 8.4 Interrupted replacement

Exercise the host with actual changed files. In this fixture the
group consists of a pack, two models, both external images and a
referenced buffer. Bind distinguishable bytes for each member in A
and B. Inspect through the selected binding and compare every member
with the requested contents. Observing a revision name alone cannot
prove that all six reads agree.

Use a test barrier to stop the writer at a known event. Observe
immediately and from a fresh reader after restart, before allowing a
retry. Repeat independently at each stop.

| Event | Required observation |
|---|---|
| First export stopped after writing the close image | No final group. A valid retry can select B. |
| Replacing A stops after the close image, mid-buffer or after verification but before selection | All of A remains available as earlier. No B is current. An unchanged successful retry selects all of B. |
| Stopped after selecting B but before returning | New readers find all of B. A retry must preserve a coherent B. |
| A reader has received A's pack and close model when selection changes | It completes using A. A new reader obtains B. Reject any mixture, even if only the buffer differs. |
| Staged bytes, source or permission change before retry | Recheck the changed input. Keep the earlier group identifiable. Hold the affected output until the request can be satisfied. |

The CLI stop switch in §8.1 covers the compiler directory. These
additional observations require the offline host. A deliberately
broken writer can demonstrate the failure without proving recovery.
