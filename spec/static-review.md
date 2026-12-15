# Review of an assembled scene

Our design for host-side measurements (R15, R17, R81). A footprint describes
where a piece stands. A final arm on that piece may overhang a route, including
when its collision shape is absent. Reachability over posts remains the job of
`lib/review/reach.py`. This review measures one *specific* route. The engine
still decides how a body moves. These inputs never enter a compiler key.

## Inputs

Sections 1–3 use `review.geometry`. Positions are integer millimetres
in world east, north, up order after applying all placement and scene transforms.
A triangle is three such points. A Part has a unique nonempty string ID, final
visual triangles, optional collider triangles and a category. Both sets of faces
are tested independently, double sided. Provide boundary faces, including
faces inside an envelope. This operation does not infer a volume from a skin
or discover a solid that encloses the entire query with no crossing face.
A Support is a named set of delivered floor triangles. Triangles must have area.

## 1. Clearance

`clearance(route, envelope, parts, supports)` accepts an ordered foot polyline,
one or more nonvertical segments, and an explicit Envelope of half width, height,
head threshold and support tolerance in mm. Only provide eligible support surfaces.
For example, on a deck from (54000,28000,3500) to (74000,28000,3500) the envelope
`Envelope(350,1800,1200,0)` strikes a horizontal arm at x=63800, z=4800.
The result names the part, headroom, 9800 mm along the line and a 500 mm deficit.

Each segment sweeps a transverse upright rectangle with square ends. Test the
union at turns. Use the segment's horizontal distance, signed left offset and
height above the linearly interpolated feet. Clip triangles against these six
planes with successive polygon clipping (Sutherland and Hodgman, 1974).
Touch at the sides, feet or crown alone passes. The first obstruction on each
face uses the minimum distance of the clipped polygon. A face reaching across
the centre plane is body or, if its lowest point is at or above the threshold,
headroom. Its deficit is the height needed to raise that point to clear the
crown. A face confined to one side reports width and how far it enters the
required half width. At a shared distance prefer the centre crossing, then
order by part ID and source (collider before visual for one part). For faces
of the same part and source at that station, report the largest deficit.

Project each support face within the vertical tolerance onto the centre plane.
The union of the resulting intervals must cover the entire centre line,
including across seams. Report the first missing interval's start and length
as a support deficit. Measure in cumulative horizontal distance along
the route. A vertex inside a gap, even at a turn, does not end the gap.
The next supported point ends it, including isolated contact. Round the
length once. For example, with support at 0–350 and 850–1200 mm, inserting
a vertex at 400 mm still gives a 500 mm deficit at 350 mm. An absent
support has no part ID. No promise of support under an entire foot or
of clearance along an alternate walk is made.

Return the earliest finding with the route position, distance and deficit in mm,
or None. Ties with missing support favour the obstruction. Report nearest integer
mm with ties to even and positive deficits rounded up. Projection uses rational
arithmetic with horizontal lengths evaluated to 40 decimal significant digits.
This is an offline library measure.

## 2. Layered reservations

Our design. A Reservation names its own ID, support ID, two world points on
the foot line, half width, vertical limits relative to the line and excluded
categories. For a diagonal deck from (0,0,3000) to (3000,4000,3000) with
half width 500 and limits [0,2000], a crate at z=3200 obstructs an excluded
category. The same crate at z=200 does not. Nothing is written to a keep-out
field. A supplied entry direction is a horizontal vector pointing into the
start end, with a positive dot product along the line. Side entry fails.

`conflicts(reservation, parts, supports, entry)` checks centre-line coverage
on the named support, then clips each excluded part to the open rectangular
prism, using section 1's projection and contact policy. Contact with only
an end face also passes. Return one conflict per part ordered by ID, after
any entry or support issue. Use the existing `land.contact` bearing or
clearance probes for the actual ground heights at chosen contact points.
The host composes the two measures so the review library imports no other
library. This is a static inspection of a supplied assembly. It does not
assign space, displace parts or infer accessibility of an entire floor.

## 3. Sightlines

Our sampling contract, using double-sided ray/triangle intersection from
Möller and Trumbore (1997) with exact integer determinants. Supply the
bookmark eye, a nonempty ordered list of distinct-from-eye sample positions
and visual triangles. Only intersections strictly between eye and target
count, edges included. Parallel and coplanar faces are skipped. Ignore
colliders and the categories `foliage` and `transparent` by default. A caller
may supply a different ignored set. Geometry never infers opacity.

`sightlines(eye, samples, parts)` returns the exact visible fraction and one
nearest occluder ID or None per ray, in input order. Equal distances break
by part ID. Two samples through an arch, one above the opening behind its
lintel, give 1/2. A panel closing the opening gives 0. This says nothing
about fog, colour contrast, apparent importance or lighting.

## 4. Competing draw faces

Our host contract (R15, R17, R81). Inspect the final, transformed visual
triangles, including triangles in the same mesh, material or batch. A
plan overlap, a collider, a contact between solids and a visible depth
conflict answer different questions. The host decides which passes can
draw together. The compiler never rewrites an import on this evidence.

Use `s = via.library("review.surfaces")`. A `Face(source, face, vertices_um,
*, material=None, batch=None, uncertainty_um=0)` has a unique pair of
nonempty string IDs (`ref`), three ordered world points in **integer
micrometres** and optional labels. Wind so the cross product points out
of the front. Preserve instance and surface identity in the IDs. This
finer input is separate from the millimetre lattice of sections 1–3.
Do not round a model to whole millimetres for this check. Reject
fractional input to this constructor. State any earlier uncertainty
as a nonnegative integer bound on displacement along the normal per
face. Unknown lost precision cannot be recovered from rounded vertices.

```python
t = ((0, 0, 0), (120000, 0, 0), (0, 80000, 0))
shelf = s.Face("shelf", "top/0", t, batch="panel")
cap = s.Face("cap", "top/0", tuple((x + 60000, y, z) for x, y, z in t), batch="panel")
hit, = s.overlaps([shelf, cap])
assert hit.reason == "coplanar" and hit.area_mm2 == 1200
```

`overlaps(faces, *, near_um=0, stats=None)` iterates unordered pairs once
in deterministic order, independent of input order. It tests **parallel**
triangles with strictly positive common area after perpendicular projection.
Shared edges, points and transverse crossings have no such area. The first
two may be legitimate joints. This operation makes no claim about a solid's
interior, a tilted near miss or nonplanar displacement in a shader.

For the smaller reference A with unnormalised normal N, let d be the signed
plane difference dotted with N. Compare d² against the squared limit times
N·N. Project B by subtracting N d/(N·N), clip against A's three directed
edges by the method in section 1 and reject zero area. Work in integers and
rational fractions for every decision. Return `first` and `second` references,
`opposed` winding, the convex `patch_um` on A (rational triples starting at
the least vertex), unsigned perpendicular `separation_um`, true plane
`area_mm2` and summed `uncertainty_um`. Use 40 significant decimal digits
for reported area and separation. Areas are per pair, never union totals.

For distance h and summed uncertainty u, discard h > near_um + u.
Return `coplanar` for h = u = 0 and `near_parallel` for h > u with
h + u ≤ near_um. All other retained pairs are `unresolved`. These are
measurements of the supplied planes, conditional on their orientation
and projected coverage. A normal-distance bound cannot certify a change
in slope or recover lost lateral area. A 250 µm offset at a 300 µm limit
is near. Two 500 µm error bounds on a nominal coincidence leave it
unresolved. Keep a spatial index of the faces and stream findings without
building a matrix or retaining all matches. Dense duplicate input can
still have quadratically many results.

## 5. Draw compatibility and exposure

These Via review conventions consume a section 4 measurement without
changing it. `compatibility(hit, draws)` looks up both reference pairs in
a mapping to `Draw(cull="unknown", states=None)`. States are nonempty
sets of names in **one common enumeration of complete render states**.
An absent set gives no exclusion. Two specified disjoint sets give
`exclusive_states`. Only on certain coincidence can disjoint permitted
eye sides give `exclusive_sides`. Back culling permits the front of
the supplied winding, front culling its reverse, none permits both.
For example, two opposed faces with back culling cannot both face the
same eye. Disabling culling on one makes that combination possible.
Return `unknown` for missing culling evidence unless states exclude
the pair, otherwise `possible` when neither exclusion holds. These tests
assume a common camera and ordinary planar rasterization. They never
infer a draw rule from a material, shared batch, solid contact or normals
alone. Keep geometry findings even when a declared state excludes them.

`exposure(hit, eye_um, opaque)` takes an integer eye and caller-selected
opaque triangle stream in the same frame. Trace the open segment to the
arithmetic mean of the patch vertices on the first plane with section 3's
two-sided ray test. Exclude both measured references. Return `sample_um`
and the nearest `blocker` reference, breaking ties by reference. A null
blocker means only that this sample ray is clear. An occluded ray from
one eye does not settle another eye, a whole patch, shader coverage,
depth precision or temporal flicker. For example an opaque screen half
way to the sample may block the central eye and miss a displaced eye.

`visual_faces(part, *, uncertainty_um)` lifts a section 1 Part's visual
triangles to micrometres using decimal index strings for faces. Supply
a prior error bound explicitly, including zero for exact millimetres.
Do not use this adapter to recover precision after lossy capture.

## 6. Tracing a finding across builds

Our host recipe for section 4 (R18, R81, R83). The two strings in
`Face.ref` identify one triangle in one review. The host also knows
which *authored surface* produced it. Keep a separate record for each
emitted triangle, keyed by the full reference, with a stable instance,
member and surface. An authored surface may have many children. A
triangle has one origin here. Reject ambiguous names before filtering,
duplicate keys and missing origins. Keep this record with its build.
Carry the origin with its triangle through selection, reordering and
batching. Construct the lookup from those same records during review.
Two builds can have identical key sets yet exchange the leaf and lip
number ranges. Even identical coordinates cannot identify an owner
after a rename. Reject detached tables. In this example a member rename
creates a new identity. No correspondence is guessed.

For example, three hatches share a rectangular leaf. Only the middle
hatch has a permanent plate on the leaf's face. Splitting that leaf in
two changes the plate's triangle numbers. Both versions must point to
the same two owners on the middle hatch. Refitting its finish by
[masonry section 12](masonry.md#12-owned-surface-of-a-panel) removes
the overlap. Undo restores it. This is an author convention outside the
compiler. A draw slot, position hash or `visual_faces` index cannot
establish a persistent authored identity.

## 7. Retaining a common frame

For an exact check before quantization, keep the original faces after
all member-specific operations in a *known common frame*. Only a single
shared rigid map from there to the scene may be omitted. Its rotation
preserves dot products and area and its translation cancels in differences.
Keep the references. Label each patch and sample with its coordinate
frame. Still run section 4 on placed geometry, including across groups.

Example in µm. On z = 3x/4 take triangles
`((0,0,0),(320000,0,240000),(0,180000,0))` and
`((40000,20000,30000),(240000,20000,180000),(40000,76000,30000))`.
The smaller triangle contributes 7000 mm² of common area. Turn both by
`(x,y) -> ((12x−5y)/13,(5x+12y)/13)` and round each result to the
nearest µm. The rounded planes cease to be parallel. Even a 9000 µm
distance limit gives no section 4 pair. Retain the model finding and
flag the loss of resolution in the placement separately. The model result
alone cannot establish coincidence in the delivered scene.

Matching asset names, axes or rounded poses are insufficient. Different
maps require retaining their relative placement. Use a higher precision
shared representation if available. With unknown provenance or lost
orientation, report the limitation even on an empty result. Neither a
normal error bound nor a larger distance limit admits a tilt. A real
fold also lies outside the parallel test. See the [host vectors](../examples/surface-review/test_study.py).
