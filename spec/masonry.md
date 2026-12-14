# Fixed spans and courses

Fixed-span filling is Via's library application of Linear placement (R67). Courses
are the Grammar that applies it to level lines of masonry. Both use ordinary pack
assets and lower to ordinary instances. This is Via's fitting rule. It does not
change the engine's uniform-spacing run.

## 1. One line

An opt-in worker step takes one or more lines. The smallest example uses an
existing two-point feature, a kit with 0.6, 0.9 and 1.2 m pitches, and a reserved
opening. The two spans are 2100 and 2700 mm.

```toml
include = ["masonry"]

[feature.baseline]
path = [[2, 4], [8, 4]]

[step.fit]
when = "generate"
worker = true
command = ["python", "-m", "viasdk", "lib:masonry/lay.py"]

[step.fit.params]
lines = [
  { id = "wall", path = "baseline", kit = "parts/block", reservations = [
    { id = "opening", from_mm = 2100, to_mm = 3300 },
  ] },
]
```

- `id` is unique to the step. `path` names a feature with exactly two distinct
  vertices visible to the step. Its direction is from first to last. The Euclidean
  length on the coordinate lattice is rounded to the nearest whole millimetre.
- `kit` is a pack taxon. Each candidate is upright, has a measured box, has a bottom
  pivot and no sink, and takes its pitch in local +X. `params.pitch` is a positive
  length in metres, exact to millimetres, and defaults to the measured X width.
  A taxon used for filling should contain only pieces eligible for that line.
- `reservations`, optional, are named intervals in integer millimetres from the
  first vertex. Each has `id`, `from_mm` and `to_mm`. They may touch but must not
  overlap, and their bounds lie within the line. A corner, cap, threshold or opening
  owns its reserved interval. A zero-length unreserved interval needs no pieces.
  No filler is allowed to cross a reserved face, including the line's end faces.
- `support`, optional, is a named kind surface. Use a named support to keep a whole
  level course independent of terrain height at each pivot. Where omitted, ordinary
  terrain grounding applies.
- `course`, optional, is a nonnegative index and requires `support`. Within a span,
  the even course prefers the first safe sequence by the rule below. The odd course
  prefers an equally fitting sequence with the fewest shared nominal joints
  against the even sequence for that span, then minimises piece count.
  A kit with no competing arrangement may repeat joints. A step in the bed is an
  independently named line with its own support. The input order does not assign
  course indices.

Line and reservation ids use lowercase Via ids. They do not contain `__` or
equal `start` or `end`. The final local key must fit the 48-byte step output limit. Result keys join the line id,
the neighbouring reservation ids (or `start` and `end`), and a zero-based ordinal
with `__`. The engine prefixes the producer, as in
`fit#wall__opening__end__0`. An edit that leaves a span's bounds, kit, support, and
course unchanged leaves its keys and transforms unchanged.

## 2. What fits

A sequence begins at the fixed start station. Each pivot is at the centre of its
nominal pitch, with half-millimetres retained until coordinate output. The engine's
bearing aligns the positive asset X axis to the line. A pivot is rounded to the
world lattice once. No piece is scaled, cut, or shifted to consume a remainder.

Candidate sums leave a residual (span length minus pitch sum) from -1.5 to +5 mm.
A physically valid candidate keeps all projected measured box vertices within the
unreserved span after world-lattice pivot rounding and bearing quantization. Adjacent
pieces may touch. An unrounded measured X overlap is refused, and up to 3 mm of
projected overlap caused by rounding is allowed between bodies, as in R80. The
boundary test uses no R80 allowance.

Of the safe sequences, exact sums come first, then the smallest absolute residual
(preferring the smaller pitch sum on a tie), then the fewest pieces and asset ids
bytewise. An odd course applies the repeated-joint penalty before its piece count. A nominal sum which has no safe
physical ordering never wins. If all candidates fail, the step emits an error with
the line, span, signed residual, nearest nominal lengths and, where applicable, a
measured-bound or joint rejection. It does not emit a partial set from that step.

One line is at most 1000 m long. The fitting search holds at most 150,000 states
per candidate sum and emits at most 4096 pieces in one span. Split longer or
finer-grained spans into separately named lines or reservations.

To share authored inputs between steps, set `lines_feature` instead of `lines`.
It names a visible `masonry_layout` feature whose `lines` attribute contains the same records.
A project's lower step can produce that feature, plus the paths it names. Steps
read only from permitted layers, as in `protocol.md` 3.3. The optional worker lint
runs the same script with `when = "lint"` and a `producer` parameter naming the
generate step. It matches the stable producer prefix in the final instance table
and checks ids, assets, transforms,
measured protected faces, and support heights for the fitted lines.

A support is sampled at the planned pivots. A masonry course requires all sampled
positions to lie on its named support at one level. The existing `footing.top`
surface from the building library is one form for this. It supplies the bed's height
and no connector or terrain cut. Via exports the bed alongside other surfaces.
An assembly consumer can load the ordinary instances and author collision from
the physical kit.

## 3. Evidence

- 600/900/1200 and a 6000 mm line with [2100,3300) reserved: two complete spans.
  Change the left boundary to 1800. The right span keeps its instances.
- 2150 mm does not close. The nearest nominal lengths are 2100 and 2400 mm.
- 600/900/1100 requires all three pitches to close 2600 mm.
- A 900 mm piece has measured X [-430,430], and a 1200 mm piece [-580,620].
  Over 2100 mm the order 900 then 1200 overruns by 20. The reverse order meets at
  1220 mm and stays within the ends. If either order violates a bound, report it.
- Reversing pack declaration order leaves the result unchanged. A course can be
  turned off the axes, built with a different taxon, or placed on a fixed support
  over sloping terrain. Reject a tilted support and a path curving within a line.
- The lower-layer path writer and finished-instance lint in the example exercise
  the ordinary protocol. Compare a changed opening on a reused store against a
  fresh build and inspect the held output after a hand edit.

## 4. Cuttable courses along a path

This is a Python authoring helper in `lib/masonry/curve/`. Its input is a common
reference path, measured lateral offsets and explicitly cuttable stock. Its
output is a course schedule with shared planar sections for a client to sweep
into pieces. The ordinary fixed-kit worker keeps the fit in sections 1–3 (R67).
This helper follows the same Linear placement and Grammar archetypes. It uses
the author's cut policy to produce new shapes from stock of a stated size.

Put the checkout's `lib/` on Python's module path, for example
`PYTHONPATH=lib python examples/masonry/curved.py` from the checkout root.

```python
from masonry.curve import ArcPath, CuttableStock, plan_courses

ring = plan_courses(
    ArcPath(center_mm=(0, 0), radius_mm=1900),
    section_offsets_mm=(-160, 0, 160),
    stock=CuttableStock(pitch_mm=800, min_cut_mm=200),
    course_count=2,
)
```

- `ArcPath` takes a centre, a positive radius, a starting angle in degrees from
  +X (default 0), and a signed sweep in degrees (default 360). Positive turns
  toward +Y. A 360-degree sweep closes. `PolylinePath` takes ordered vertices
  with the closing edge implied when `closed=True`. Its length is the sum of
  segment lengths. A polyline can change curvature and turn in either direction.
  Its `vertex_stations_mm` property gives the station of each vertex and, when
  closed, the unwrapped closing station. Use these values to reserve exact faces.
- Stations are lengths along that path, measured from its start. Offsets are
  strictly increasing signed millimetres from the path, positive to its left.
  Each section is perpendicular on an arc. A polyline vertex uses a miter,
  intersecting the two lines at the measured offset from their segments.
  Sections between vertices interpolate their miters along the reference leg.
  This preserves each measured lateral offset through a turn.
- A named `Reservation(id, from_mm, to_mm)` holds both of its end faces across all
  courses. Bounds are nonoverlapping, may touch, and lie on the path. On a closed
  path `from_mm > to_mm` denotes an interval crossing station zero. Unreserved
  spans retain the ids of their neighbouring reservations (or `start` and `end`).
  A curve vertex, course end and opening jamb never require a second path.
- Cuttable stock has a maximum `pitch_mm` and a positive `min_cut_mm`. A piece's
  length is its nominal interval on the reference path. A full interval retains
  the pitch, and a shorter interval is explicitly marked `cut`. The final end
  of each span is exact. If the allowed stock cannot close a span or produce a
  distinct stagger, the solver reports the span and stock dimensions to change.
  The even course prefers whole lengths from the beginning of a span. The odd
  course aims for a half-stock lead, giving way to the cut bounds and even joints.
  If two end cuts cannot stagger a span, the planner considers additional cuts.
  Opening faces and open ends are common boundaries. On a continuous closed ring
  the odd course shifts the entire joint sequence, including the closing joint.
- The result's `courses` are in elevation order supplied by the caller. Each
  piece has `span_id`, `from_mm`, `to_mm`, `cut`, and ordered `sections` with
  `station_mm` and `points_mm` in the order of the input offsets. A wrapped
  piece's stations are unwrapped, so its end may be larger than `length_mm`.
  Section coordinates repeat exactly after one turn; a wrapped piece is returned
  once. Pieces are ordered by their starts in the first turn. The common grid adds all courses' joints, reservation faces,
  polyline vertices, and subdivisions no greater than `max_section_step_mm`
  (250 by default). Adjacent pieces share an identical end section, and one
  course adds no independently fitted geometry. Piece heights, mesh, materials,
  collision and export belong to the consuming authoring tool.
- The geometry is finite and quantised to 0.001 mm. The planner refuses empty
  segments, reversal, self-intersections, and an offset strip that folds or
  intersects itself, with the location and a proposed change. Layout coordinates
  are planar. The helper accepts paths and lateral measurements up to 1000 m,
  spans up to 4096 pieces, 2 to 64 measured offsets, up to 1024 courses and
  grids up to 16,384 shared sections. The existing feature/instance protocol keeps its own millimetre lattice.

The schedule and validations here are Via's design. The focused vectors in
`lib/masonry/test_curve.py` cover a quarter arc, reversing curvature across
an opening, a closed circle and polyline, wrap reservations, exact closure,
shared sections, stagger, and invalid geometry.

### 4.1 Shared chord grids for concentric bands

Via's chord-grid option keeps a polygonal boundary common across concentric
bands that have separate reference lengths and joint schedules. Give companion
arcs the same centre, start, signed sweep, and `chord_count`. Coincident edge
radii then use the same sequence of chord endpoints. The normal arc path
without this option continues to evaluate every section on the circle.

```python
for radius in (4000, 4400):
    band = plan_courses(
        ArcPath((0, 0), radius, 15, 90, chord_count=32),
        section_offsets_mm=(-200, 200),
        stock=CuttableStock(900, 200),
        course_count=2,
    )
```

The outer edge of the first band and the inner edge of the second both use a
4200 mm boundary radius. Adding their different joint sections subdivides that
same polygonal boundary. Wrapped pieces and reverse sweeps follow the same
rule. Reverse the offset signs to identify the corresponding physical edges
when comparing opposite travel directions.

A `chord_count` of 1–4096 is allowed, with at most 90° per chord and distinct
knots on the existing station lattice. The angle increments divide the signed
sweep equally. The station at each knot divides the original arc length by the
same fraction and rounds to the nearest micrometre. Evaluate knot directions
at their exact angles. Interpolate linearly between the two knot directions
for an intervening station and round each offset point to the output lattice
only after interpolation. Thus coincident edge endpoints agree exactly and
additional joint points stay on the shared chords to within lattice rounding.
The chord knots are the subdivision grid when they already meet
`max_section_step_mm` and cover at most 10° per section in the nominal arc
parameter. Subdivide only chords that exceed either bound. Joints and reserved
faces still add their exact stations, and the ordinary limits on the total
section grid and strip validity still apply.

Nominal lengths, reservations and the choice of stock cuts stay measured along
the original arc. The chord grid changes the swept sections, so between knots
the interpolated offset and reference points are separated by slightly less
than their circular offset. The caller chooses chord resolution for its
tolerance. For equal angle increments the maximum chord deviation on a rail
of radius `r` is `r * (1 - cos(abs(sweep) / (2 * chord_count)))`, using radians
for the cosine.

## 5. Courses on grade

The optional Python authoring helper in `masonry.curve` also plans fixed-height,
level masonry courses above a sampled field. It uses the same stock fit, section
grid, signed offsets, and reserved span faces as the planar planner.

```python
from masonry.curve import CuttableStock, PolylinePath, plan_grade_courses, sample_terrain

path = PolylinePath(((0, 0), (6400, 0)))
offsets = (-180, 0, 180)
profile = sample_terrain(
    path,
    section_offsets_mm=offsets,
    sample_heights_mm=lambda points: [0.09 * x + 0.3 * y for x, y in points],
    micro_relief_mm=15,
    max_grade=1.5,
)
plan = plan_grade_courses(
    path,
    profile=profile,
    section_offsets_mm=offsets,
    stock=CuttableStock(800, 200),
    course_height_mm=220,
    wall_height_mm=650,
    mode="raked",
    embedment_mm=70,
)
```

`sample_terrain` calls its source once with an ordered batch of planar points,
in millimetres. Give it a callable over a declared field or offline height grid.
It samples the requested offsets and the centre, includes path vertices, and
queries the closing section only once. Its immutable profile retains both the
raw and filtered heights at each offset, along with the two envelopes. Negative
offsets are on the right of travel; choose the inside and outside offsets for
the given path winding. Choose the sampling resolution for the terrain and
wall width. Interpolation is linear between sample stations. Along each rail,
an isolated centre sample can move toward the three-point median by at most
`micro_relief_mm`, including across a closed seam. A non-finite sample or a
filtered rise/run greater than the optional `max_grade` fails with its station
and offset. The profile measures the supplied points only.

The grade planner works in stock-length bays, fits level footing and crest
steps to a common height datum, and then refits each occupied course as
continuous stock runs. A bay's footing is below its lowest raw terrain sample
by at least `embedment_mm`. Its visible height is measured above the highest
filtered terrain across the section. As a result, a lateral slope exposes
different amounts of masonry on the two faces. Adjacent bays share stations.
Each piece either rests on the terrain-side footing or on another level
course over its entire length. The planner refits a movable bond when two nearby joints collapse onto the
same section lattice, and reports aligned interior joints where run boundaries
or the available bond leave them. Structural dimensions
and soil bearing capacity remain authoring inputs.

- `embedded` holds one level crest and one level footing across the included
  spans. The footing lies below the lowest measured terrain.
- `stepped` uses level crests which step at stock bays. Coping has a constant
  thickness within a step.
- `raked` preserves level body courses while coping has level beds and a
  sloping finished crest. A raked join at a terrace edge shares its finished
  elevation with the neighbouring piece. If set, `max_coping_height_mm`
  rejects a slope or course step too tall for the chosen coping stock.
- `crest_floor_mm` supplies optional ordered station and minimum crest
  control points. The minimum interpolates between them, with the natural
  crest prevailing wherever it is higher. End control points must be within
  the path. An authored floor at a ring seam requires equal start and end values.
  Global crest bounds are optional. Body elevations are measured from the
  optional `datum_mm`, which defaults to zero.

The result contains `courses` ordered from low to high, a separate `coping`
tuple, and `diagnostics`. A grade piece carries the planar `piece` plus
`bottom_mm` and `top_mm` vectors aligned to its sections. A body piece has
`foundation=True` when at least part of it occupies the footing.
`max_burial_mm` optionally reports deep footing relative to the high raw
terrain. Cut failures report the
span, level and allowed stock so the author can adjust the layout.

## 6. Opening profiles and cuts

The optional Python helper in `masonry.curve` lays out circular arch profiles
for opening cuts and voussoir bands in the local elevation plane. Here a point
is `(x, z)`, with both coordinates in millimetres.

```python
from masonry.curve import Arch, cut_opening

arch = Arch(x_mm=800, half_width_mm=400, spring_mm=1500, rise_mm=600)
opening = arch.opening(floor_mm=0, grow_mm=20)
stock = ((0, 1450), (1600, 1450), (1600, 1650), (0, 1650))
pieces = cut_opening(stock, opening)
right_band = arch.band(1, (0, 0.25, 0.5, 0.75, 1), 20, 120, gap=0.004)
```

`rise_mm` is at least the positive `half_width_mm`. Equal values make a
semicircle. For a taller arch, two circular quadrants truncated at the
centreline meet in a pointed crown at `crown_mm = spring_mm + rise_mm`.
`point(side, t, grow_mm=0)` selects the left (`-1`) or right (`1`) branch
by its fraction of angular sweep from spring (`t=0`) to crown (`t=1`).
Growth changes the circle radius while keeping its centre fixed. The
spring elevation and centreline stay fixed. A negative growth must leave a
positive half-width.

`opening(floor_mm, grow_mm=0)` uses vertical jambs from the floor to the
spring and samples both branches at the fractions 0, 0.12, 0.25, 0.37, 0.50,
0.62, 0.74, 0.84, 0.92 and 1. The floor may be at or below the spring.
`band(side, joints, inner_mm, outer_mm, gap=0)` builds one counterclockwise
quadrilateral per interval of strictly increasing fractions starting at 0
and ending at 1. The two offsets use the same growth rule as `point`, with
the outer offset greater than the inner. The optional nonnegative gap
trims that fraction of a sweep from each side of every interior joint.
Spring and crown ends stay fixed.

`cut_opening(polygon_mm, opening_mm)` takes two finite, convex,
counterclockwise polygons with implicit closing edges. Each opening edge,
in supplied order, separates a convex piece from the portion still eligible
for removal. The consecutive half-plane cuts use the
Sutherland–Hodgman clipping algorithm (*Reentrant Polygon Clipping*, 1974). The result is a tuple of convex
counterclockwise pieces outside the opening, in cut order. A disjoint or
touching opening returns the original stock polygon on the output lattice.
An opening covering all stock returns an empty tuple.

The helper rounds input lengths and output coordinates to the nearest
0.001 mm with ties to even. Construction and cut rounding use fixed numeric
rules. The cut partitions the exact
lattice inputs before rounding its intersections. Rounding can move
intersections by up to half a tick in each axis and collapse sub-lattice
fragments. Area is conserved by the partition up to this rounding.
Invalid dimensions, angles outside the sweep, collapsed bands, and invalid
input polygons raise `ValueError`. Offset design, depth, mesh, materials,
and export are supplied by the consuming authoring tool.

The opening sampling and band contract are Via's authoring design.
`lib/masonry/test_profile.py` covers shared spring and crown endpoints,
authored dimension edits, gap trimming, convex stock cuts and invalid input.

### 6.1 Physical outlines and face triangles

A convex partition is a calculation aid. Its internal edges have no joint,
bevel, material change or side wall. To dress a cut stone, pass **one**
stock polygon and all its opening profiles to `cut_outlines`. Never combine
neighbouring stock polygons as they share a real joint.

```python
from masonry.curve import Arch, cut_outlines, triangulate_face

stock = ((1537, 4065.012), (1863, 4065.012),
         (1863, 4238.635), (1537, 4238.635))
profile = Arch(2550, 1040, 2960, 1360).opening(1040, 185)
faces = cut_outlines(stock, (profile,))
assert len(faces) == 1 and len(faces[0]) == 6
assert len(triangulate_face(faces[0])) == 4
```

The inputs follow section 6. The result contains a counterclockwise loop
for each remaining component, ordered from the least vertex and sorted
lexicographically. A cut may leave a concave face. Opposing internal edges
cancel over their shared extent before rounding, even when one side is split
at extra vertices. Two pieces meeting only at a point stay separate. An
enclosed hole requires a different stock layout and raises `ValueError`.
An empty result means the openings consumed the stock.

`triangulate_face(polygon_mm)` accepts a simple polygon in either winding.
It returns counterclockwise triples of points in millimetres, retaining
boundary vertices for matching side faces. The authoring tool supplies
depth, outward winding, material and finish. Use one finish per connected
piece. Only the boundary receives an edge treatment.

### 6.2 Fitting courses around openings

The input to `fit_opening_course` is one course of nominal stock intervals
in station order, its bottom and top elevations, and the same profiles used
for cutting. All lengths are in millimetres. Run it before dressing the
stone. A fixed opening takes priority over the derived joints beside it.
The output is a sequence of nominal intervals. Apply half the authored
joint clearance at each end once, then cut each blank with `cut_outlines`.

```python
from masonry.curve import CuttableStock, fit_opening_course

nominal = tuple((i * 340, (i + 1) * 340) for i in range(15))
fitted = fit_opening_course(
    nominal, 3881.5, 4053, (profile,), stock=CuttableStock(340, 112),
    lower_joints_mm=tuple(range(170, 5100, 340)), joint_mm=14,
)
assert fitted != nominal and fitted[:4] == nominal[:4]
```

The original intervals carry the intended bond. Use the preceding fitted
course's interior joints for the next course. Refit near the profile so
that a cut leaving a narrow strip can instead take material from a neighbour.
Keep the horizontal beds and the opening fixed. Nominal stock bounds apply
before removing the opening. A tapering end can legitimately be narrower
than the nominal minimum. The author still chooses the profile, block
dimensions, clearance, band joints and exposed crest.

Supply the actual elevations of the dressed course, ordered, nonoverlapping
intervals within the stock bounds, and a nonnegative joint width less than
the minimum cut length. A gap between runs stays fixed. The schedule
retains intervals entirely consumed by the opening. Each remaining
component must span at least one third of the course height, with at least
half the face area of the shortest stock after the joint inset. For the
example above the smallest face grows from 1,848 to 8,805 square millimetres.
These are geometric limits for fitting a shape, not a load calculation.

Via's authoring library uses a bounded search over candidate joints near
each shoulder. It prefers staggered visible joints and retains a feasible
alignment when the available stock and sampled stations do not yield a
stagger. Outside the search region the existing bond is unchanged. If no
local fit satisfies the remnant limits, `ValueError` identifies the span,
elevation and an edit to try. A broad thin strip under a sill can require
moving a horizontal bed. Changing only the vertical joints cannot fix it.

## 7. Fitting and checking a meeting

The owner of a meeting supplies both current anchors and the amount a fitted
piece can give. This is Via's application of the Meeting archetype to one
declared line in a project's authoring geometry. The helpers operate on
values supplied by the caller and have no worker or file dependencies.

```python
from masonry.curve import check_contact, fit_between

link = fit_between("landing link", 320, 1040, inset_mm=20, max_span_mm=800)
assert link == (300, 1060)
assert check_contact("lower landing", (0, 320), link, max_overlap_mm=20) == -20
assert check_contact("upper landing", link, (1040, 1400), max_overlap_mm=20) == -20
```

- `fit_between` takes two strictly ordered anchor coordinates on one axis.
  It extends the fitted span into each adjacent side by the same nonnegative
  inset. The minimum and optional maximum bound the final span including insets.
  Refit from the current anchors after each edit. An infeasible span reports
  the meeting name, relevant coordinates or dimensions, and a proposed change.
- `check_contact` takes two positive-length spans measured along the same
  transverse line, in order from the first body toward the second. Their start
  and end coordinates must be nondecreasing between the first and second span.
  It returns the second start minus the first end: positive is a gap, negative
  is an overlap. An out-of-range seam reports its signed distance, the permitted
  distance, and what to adjust. Both allowances default to zero.
- `solid_intervals(triangles, at=(x, y))` measures occupied spans along +Z at
  one world-space position in millimetres. Supply finite triangles with outward
  counterclockwise winding from closed solids. The triangle projections use a
  half-open edge rule so shared diagonals contribute one crossing. Faces
  parallel to the probe do not contribute. A sweep of signed crossings returns
  the union of touching and overlapping solids and retains holes between
  disconnected solids. A negative or unclosed winding along the probe is an
  error with its location. This is a local measurement. Use interior probes
  away from silhouette edges and measure the intended bodies separately when
  another solid could cover the meeting. Repeat at several positions when
  contact must hold across a width. Mesh closure and consistent winding are
  requirements on the input, and a probe only tests the crossings it sees.

Coordinates, dimensions, and returned intersections use a 0.001 mm lattice,
rounding decimal input values to nearest with even ties, as for cuttable
courses. Inputs are finite numbers within ±1,000,000,000 mm. The lattice defines coincident heights for the sweep. This authoring
measurement does not set the feature or instance output lattice.

The authoring helpers are exercised by the library vectors and the
[stone garden edit tests](../examples/masonry/garden/test_garden.py).
The CLI reads the resulting pack and does not infer internal joints from
a baked model.

## 8. Measuring support before export

This optional Python authoring check combines Meeting, Derivation and Measure.
It uses the idea of a support graph with explicit external connections from
[NVIDIA Blast's support model](https://github.com/NVIDIAGameWorks/Blast/blob/master/docs/api/introduction.rst).
The directional regions, thresholds and acceptance rules here are Via's.
The graph records geometric support under the declared assumptions. It
does not model strength, forces, friction, collapse or physical stability.

```python
from masonry.curve import SupportGraph, SupportPolicy, SupportRegion

# Two meshes of outward-facing triangles in millimetres, supplied by the caller.
graph = SupportGraph()
graph.anchor("base", base_mesh)
graph.add("top", top_mesh, regions=(SupportRegion("bed", (0, 0, 300, 160)),),
          policy=SupportPolicy(min_coverage=0.60, max_overhang_mm=100,
                               gap_tolerance_mm=16, max_overlap_mm=5, sample_mm=10))
bed = graph.evaluate()["top"][0]
```

- Each node has a unique stable name and a closed solid or a union of closed
  solids with the orientation in section 7. Register the members before merging
  them. A prepared fixed neighbour may serve as a root with `anchor`. The
  recipe must state the extent of that assumption. An asset's bounds alone
  cannot establish contact. A query cannot recover member names from a merged
  asset.
- Each required region has a name, a rectangle `(u0, v0, u1, v1)` in world
  millimetres, and a direction towards the supporting side. The default is
  `-z`. Use XY for either sign of Z, YZ for X and ZX for Y. Multiple regions
  are separate obligations. For a span with a seat at each end, specify two
  regions and leave the opening between them out.
- By default, require full coverage, a connection to a root and flush
  contact with zero separation and penetration. The edge limit is optional.
  There must be at least one accepted contact even at a coverage threshold
  of zero. The default pitch is 25 mm. Reject pitches below 0.001 mm and
  regions exceeding 250,000 probes. Subdivide large areas explicitly if
  each subdivision needs to pass on its own.
- Partition each dimension into equal cells no wider than `sample_mm` and
  measure at their centres. Use section 7's lattice and edge convention.
  Compare the subject's outward extent in the specified direction with the
  nearest opposing surface. Only contacts within the inclusive gap and
  penetration allowances contribute. A point is counted once even if several
  supports cover it. Missing subject material counts as uncovered. The optional
  `candidates` allowlist restricts which neighbours can support the member.
  A nearer excluded or floating part still occludes a farther one. Self
  support is excluded. Keep the same result under changes of insertion order.
- Coverage is the share of the requested area represented by covered cells.
  For each perimeter cell, take the shortest distance from its centre to a
  covered cell centre using the Chebyshev metric, `max(abs(du), abs(dv))`
  in millimetres. Report the largest of those distances as edge overhang.
  A missing strip 40 mm wide along one edge of a 100 mm square reads 40 mm
  at a 10 mm pitch. A void wholly inside the perimeter affects coverage
  alone. With no covered cell, report the longer side and fail the region.
  These are sampled estimates. Validate the chosen pitch against finer
  sampling at important boundaries. A single centre cannot certify a face.
- Start with explicit roots and admit members whose every region passes
  against the already admitted members. Repeat to a fixed point. A floating
  cycle cannot establish its own foundation. A member opting out with
  `require_anchor=False` may use local contact alone and cannot ground a
  dependent. Removing a root requires a fresh evaluation.
- `evaluate()` returns results per member in name order and per region in
  declaration order. Report coverage, edge overhang, greatest measured gap
  (unknown when an opposing surface is missing), supporter names, connection
  to a root, a verdict and a diagnostic identifying the failed region and
  possible edit. Thresholds belong to the consuming recipe. The check
  neither changes geometry nor adds a protocol step.
- A generator may use the same geometry calculations when choosing between
  derived candidates. A fixed declaration stays put. If the fit is impossible
  it must report the conflict. Check the final emitted geometry independently.
  Declared roots, contact tolerances and deliberate exclusions remain visible
  in the example. No general support inference runs in `via check`.

## 9. Replaceable inserts

The author owns the shape. A replaceable part is an ordinary pack asset
with named mounts (assets.md 2.7). Its host and the part are separate
instances. Matching connectors at the same resolved positions form joints
(surfaces.md 3.3). An edit to a model's `mount_<name>` node therefore
reaches the pack checks and the build's meetings.

A point joint can remain in place after a modeller cuts away the stone
around it. The optional authoring check below is ours. It combines the
contacts of section 7 and the sampled regions of section 8. It uses the
finished triangles of the part and those of its intended neighbours.

```python
from masonry.curve import InsertSeat, SupportPolicy, SupportRegion, check_insert

# Insert and plinth are closed triangle meshes in the same frame, in mm.
seats = (InsertSeat("foot", "pad", SupportRegion("bed", (-50, -30, 50, 30))),)
result = check_insert(
    "panel", insert, seats=seats, hosts={"foot": plinth},
    mounts={"foot": {"at": [0, 0], "rise": 400, "connector": "pad"}},
    envelope_mm=(-250, -100, 400, 250, 100, 950),
    policy=SupportPolicy(sample_mm=5, gap_tolerance_mm=1, max_overlap_mm=1),
)
assert result["foot"].passed
```

The host declares each required seat by name, connector and region. The
insert supplies its own mounts, using the decoded `pack.query` shape
in millimetres (protocol.md 3.3). Transform mounts and triangles into
one frame before the check. Omitted rise is zero. A reference mount
without a connector adds no obligation. Each connector needs one matching
seat and each seat its designated host mesh. At least one seat bears
downwards (`-z`). The recipe may require additional contacts above (`+z`)
or below. One pad cannot make up for another missing pad.

The envelope is the allowed box in `x0, y0, z0, x1, y1, z1` order.
The checker keeps the part rigid. A mount must lie in its seat and on
both meeting faces within the policy's tolerances. Check their separation
as well as the position of the mount. Measure the whole requested seat
against its assigned neighbour. On success return the support results
by seat name. An incompatible part raises `ValueError` before export.
The host controls the opening and how its neighbours are fitted.

This is a local fit check. The host surfaces are assumed fixed. The
measurements do not establish strength, stability, or clearance outside
the requested contacts. A pack swap rechecks the point joints during a
build. Repeat the authoring check on the replacement mesh to measure its
bearing area.

The Stone Garden example uses interchangeable pierced panels. A panel
is 680 mm high with flat beds at its base and cap. Its ornament and
finishing are local to the example. Both alternatives keep the same
fitting, and the host follows edits to the opening.

## Conformance

| Case | Milestone | What holds |
|---|---|---|
| fixed_spans | M7 | The synthetic layered example fills the left and right spans, keeps named placements through edits, measures final output, and refuses an unfillable span or a cleared course. |

## 10. Interference between extruded convex profiles

This opt-in Python check takes named parts in one shared orthonormal frame. A part's
profile is the convex hull of its projected points on two axes. The remaining
axis supplies a strictly increasing extrusion interval. All three coordinates
are integer millimetres. The caller chooses the frame and snaps the input once,
and runs the check after placing or changing the parts.

```python
from masonry.interference import Prism, find_interferences

a = Prism("left", ((0, 0), (40, 0), (0, 40)), (0, 60))
b = Prism("right", ((20, 40), (40, 20), (40, 40)), (0, 60))
assert find_interferences([a, b]) == ()  # Overlapping boxes, clear diagonal faces.
c = Prism("insert", ((10, 10), (25, 10), (10, 25)), (55, 80))
(hit,) = find_interferences([a, c])
assert (hit.first, hit.second, hit.penetration_mm) == ("insert", "left", 5.0)
```

- Part names are nonempty and unique. Profile point order, duplicate points and
  interior points do not change the result. A zero-area hull, a zero or reversed
  extrusion interval, and a coordinate off the integer millimetre lattice are
  errors that name the part.
- The separating-axis test considers the extrusion axis and every hull-edge
  normal from both profiles. See [Ericson, *Real-Time Collision Detection*,
  §5.2.1](https://www.sciencedirect.com/book/9781558607323/real-time-collision-detection).
  For projected intervals A and B on an axis of unit length, signed depth is the
  smaller of A's upper bound minus B's lower bound and B's upper bound minus A's
  lower bound. The minimum over the axes is the reported `penetration_mm`. A
  positive value is the minimum separating translation, including containment.
  A negative value identifies a separation on the tested axes.
- `clearance_mm` is a signed, finite number, interpreted in decimal millimetres.
  Report only if the minimum signed depth is strictly greater than its negation.
  Zero allows touching. Positive clearance requires that separation on at least
  one tested axis, and negative clearance permits penetration up to the specified
  magnitude. Clearance is axis-projected and does not measure Euclidean distance
  between disjoint corners. Equality to the threshold passes.
- Hulls, projections and threshold comparisons use exact integer arithmetic.
  The reported depth is a float rounded to nine decimal places. Results are
  ordered by the name of the first part, then the second, with the smaller name
  first in each pair.
- The contract is exact for straight convex prisms with a common extrusion axis.
  For bevelled or otherwise relieved parts, a hull plus an extrusion interval is
  a conservative envelope: it may include material removed by the finish. The
  check neither repairs parts nor assigns engine collision. Nonconvex profiles
  must be split into convex prisms when the enclosing hull would be too broad.

## 11. Breaches in straight courses

This authoring helper derives one damaged state from an intact course layout.
It follows the Derivation, Meeting and Measure archetypes. The interval and
provenance rules are Via's design. A breach is an authored change in the
stock the wall held. It uses no physics or material-strength model.

```python
from masonry.loss import Breach, CourseStone, plan_damage

base = CourseStone("plinth", "base", (0, 0, -200, 1000, 400, 0), fixed=True)
stone = CourseStone("coping", "crest", (0, 0, 0, 1000, 400, 300))
plan = plan_damage((base, stone), (Breach("east_break", "crest", (735, 1100)),))
assert {item.id for item in plan.survivors} == {"plinth", "coping__left"}
assert plan.losses[0].source_id == "coping"
```

- `CourseStone` is one piece of accepted intact stock. It names its course and
  has integer millimetre bounds `(x0, y0, z0, x1, y1, z1)` in a common
  right-handed frame. X is station, Y is depth and Z is up. The front is the
  low Y face. Within one course, each named `CourseOpening` is a reserved X
  interval. An opening gives neither stock nor rubble and cannot overlap intact
  stock. The caller fits its bond and openings before requesting damage. A
  rejected fit raises an error and produces no damage plan. Fixed pieces are
  declared in the intact inventory and are roots under the recipe's explicit
  bearing assumption.
- A `Breach(id, course, span_mm)` removes the complete depth of each piece it
  intersects in that interval. `facing_depth_mm` instead takes that much depth
  from the front while retaining the full station footprint behind it. The
  facing depth must leave material inside every affected stone. A facing cut
  carries a `facing` record and supplies no through-loss rubble. Through-loss
  records carry `mass`. All intersections are half-open and an endpoint touch
  removes nothing. A breach attempting to cut a fixed piece is an error that
  names the fixed piece. A cut leaving a positive through-remnant smaller than
  `min_remnant_mm` refuses the edit with its source name and span. A blanket
  removal requires the authored interval to cover that stock.
- Each course accepts one breach interval. The two edges can independently move
  by up to `jitter_mm` in integer steps. Their offsets are derived from the
  declared integer seed, breach id, course and edge using SHA-256. With zero
  jitter the given edge is exact. A jitter envelope must have a positive width
  even at the tightest offsets. Reordering inputs, editing another course or
  adding stock elsewhere cannot change the offsets. The plan records the
  effective intervals.
- Uncut pieces keep their source ids and bounds. A through-cut returns up to two
  survivors with `__left` and `__right` suffixes, independent of which survives.
  A shallow cut retains the source id and provides a connected footprint with a
  front recess. Every loss records its source id and breach id. Its id is
  `<source>__<breach>`. Colliding derived ids are errors. Consumers fitting stock
  by pitch assign source ids to stable slots. Changing pitch in one span may
  change the inventory or geometry there, while stock elsewhere keeps its ids.
- A `RubblePlacement` is an optional, authored box at its chosen rest site. It
  names one mass-loss record and a fixed intact root at the rest site. The
  sum of the debris volumes assigned to a loss is bounded by that loss's volume.
  A removed stone with no rubble record may have been carted away. Overlapping
  rubble, an unseated fragment, or debris inside surviving fabric fails the
  same checks as the wall. The result derives no ballistic trajectory.
- `plan_damage` builds the nominal solids, checks interference and rooted beds
  with the section 8 policy, and repeats those checks on the damaged solids and
  optional rubble before returning. A failed bed identifies the affected part
  and rejects the entire plan. The caller may pass an explicit support policy
  for mortar gaps, minimum bearing and overhang. Every non-root part must have
  geometric bearing and a connection to a root. A rubble fragment can bear on
  its named root alone. Apply `check_damage` to the final dressed geometry when
  baking different outlines, chamfers or a sampled site. Pass its closed meshes,
  interference prisms and declared support regions in the same frame and with
  the plan's member ids. The prismatic check conservatively encloses relief and
  section 8's sampling rules still apply.

The [breach example](../examples/masonry/README.md#breaches-in-straight-courses)
exports the intact and damaged models with the corresponding loss records.

## 12. Owned surface of a panel

This is a Via assembly rule for one rectangular exposed skin in a
common local plane. The author assigns the underlay and each covering
rectangle a unique owner and a material. All are opaque, share winding,
transform, lifetime and detail state, and have identical coverage rules.
Each cover is the sole desired finish throughout its footprint. Declare
this ownership by calling `via.library("masonry.boundary").partition`.
Never apply the rule to imported faces by inference, independent parts,
other sides of a joint, perforated materials or removable overlays.
Keep the original body, support, opposite skin and collision intact.

`Panel(owner, material, bounds_um)` uses increasing integer micrometre
bounds (u0, v0, u1, v1). For example on a 120000 × 80000 shelf a
cover from (30000, 0) to (120000, 40000) owns 3600 mm² and the shelf
keeps 6000 mm². `partition(base, covers)` rejects duplicate owners,
outside covers or covers sharing interior area. Adjacent edges are
legal. In owner order, subtract each cover from all remaining base
rectangles by cutting left and right strips and then lower and upper
strips within the common width. Keep only positive rectangles. Emit
residual base panels sorted by bounds then intact covers in owner order.
Their interiors are disjoint and their union is the input base, including
when covers fill it. `triangles_um()` splits a panel along its increasing
diagonal in the local uv plane at w = 0 with +w front. Transform and
check final draw triangles separately (static review sections 4 and 5).

### Meeting at an authored section

Our example application of section 12 and R83. Two adjacent runs can
have a single, permanently assembled front at their meeting. Declare
its plane, extent, common opening and named finish. Split the front
around the opening first. Within each intact rectangle assign only the
common patch to the joint, partition both participants against it and
emit that joint piece once. For two 100 mm high fronts with a 60 mm
overlap and a 20 × 60 mm opening inside it, the joint owns 4800 mm².
Retain the unshared strips and all free ends. An absent connection,
break or incompatible lifetime gives no such authority. Rebuild each
complete state independently when membership changes. In particular,
trimming for a neighbour absent in a coarser state would leave a hole.
This rule does not apply to opposed end caps or to physical contact.
