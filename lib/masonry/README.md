# Fixed spans

Use this library when named parts of a straight line must stay clear while the
rest closes on whole kit pieces. The same fitter lays rails and masonry courses.
The pack uses `params.pitch` in metres, or the measured X width. Course lines can
name existing supports, such as `footing.top` from the building library.

Include `masonry` and add a worker generate step running
`["python", "-m", "viasdk", "lib:masonry/lay.py"]`. See the
[contract](../../spec/masonry.md) for line records and the optional finished-build
lint, and the [layered example](../../examples/masonry) for a shared authored
opening. A loader that needs collision from the physical kit should use the
ordinary instances for it. Named supports also appear in Via's surface export.

## Cuttable courses on a curve

For generated shapes, import `masonry.curve` from Via's `lib/` directory.
Give it a circular arc or a polyline, measured offsets, and an explicit
stock-cut policy. The planner reserves named spans, staggers courses and
returns the same section geometry to every course. Sweep those sections in
your authoring tool using the course's height and material. See the
[course contract](../../spec/masonry.md#4-cuttable-courses-along-a-path) and
[example](../../examples/masonry/curved.py).


## Courses on grade

For walls on variable ground, batch-sample an offline height source across the
same section used for stock fitting. Use `sample_terrain` to inspect raw
and filtered terrain along the centre and both sides. Use
`plan_grade_courses` to fit level body courses with embedded, stepped or raked
coping. The returned heights can be swept with the planar sections, with an
authored grade floor available to meet a neighbouring structure. See the
[grade contract](../../spec/masonry.md#5-courses-on-grade) and
[schedule example](../../examples/masonry/graded.py). The
[visual fixture](../../examples/masonry/README.md#visual-grade-wall-fixture)
sweeps the planned sections into GLB pack assets for a Via build.

## Openings and fitted joints

Use [opening profiles and cuts](../../spec/masonry.md#6-opening-profiles-and-cuts)
to derive a cut and its trim from the same elevation. For a wall, use
[`fit_opening_course`](../../spec/masonry.md#62-fitting-courses-around-openings)
to adjust the bond beside an opening. Pass each blank to
[`cut_outlines`](../../spec/masonry.md#61-physical-outlines-and-face-triangles)
and bevel each connected outline once. Use `triangulate_face` for a concave
cap. The lower-level `cut_opening` returns convex partitions whose shared
edges have no physical joint. Use
[meeting checks](../../spec/masonry.md#7-fitting-and-checking-a-meeting)
to fit the piece between two moving anchors, then measure contact on the
geometry the authoring tool produced. These helpers run before pack export.
The recipe declares which parts must meet and where to measure them. A
decorative gap elsewhere is allowed.

The [stone garden](../../examples/masonry/garden/README.md) exercises both
contracts. Run the library vectors and the example's edit regressions from
the checkout root with Python 3.11 or later.

```sh
PYTHONPATH=lib python3 -m unittest discover -s lib/masonry
PYTHONPATH=lib python3 -m unittest discover -s examples/masonry/garden
```

## Fitting a custom part

Keep the part in its own asset with named [model mounts](../../spec/assets.md#27-mounts-on-an-asset).
Give both sides matching pack connectors. The engine checks their meetings
when either model changes. For a part that must bear on a surface, supply
the triangles before export and declare the regions that must meet.
[`check_insert`](../../spec/masonry.md#9-replaceable-inserts) checks the
allowed bounds and each named seat in one frame. The [stone garden](../../examples/masonry/garden/README.md#swap-the-window-insert)
includes two alternative parts and accepts a replacement GLB.

## Checking support

Use [support regions](../../spec/masonry.md#8-measuring-support-before-export)
when a point joint can survive an edit that leaves a part hanging over air.
Register the finished parts in `masonry.curve.SupportGraph` before combining
their meshes. Give each part a stable name. Mark fixed bases as anchors and
declare where each remaining part needs a seat. Evaluate again after an edit.

The [stone garden](../../examples/masonry/garden/README.md) uses a bed along
an exposed course. The [timber trestle](../../examples/masonry/trestle/README.md)
uses separate seats. The same graph can therefore accept an open span and
reject a projecting edge. The caller owns the dimensions, material choices
and repair rules. A result is a sampled geometric check under those assumptions.

```sh
PYTHONPATH=lib python3 -m unittest discover -s examples/masonry/trestle
```

## Check interference between placed prisms

Use [prismatic interference](../../spec/masonry.md#10-interference-between-extruded-convex-profiles)
when a box test would flag two correctly fitted wedges. Pass named projected
points and extrusion intervals to `masonry.interference.find_interferences`.
The optional check uses both convex profiles. It reports interfering names
and the minimum signed depth in millimetres. Bevels and material removed
from the hull still require checking the finished mesh when the envelope
reports a hit.

## Breaches in straight courses

Start with the intact stock and any authored opening intervals. Pass the
accepted pieces to `masonry.loss.plan_damage` with fixed roots and named breach
intervals per course. The plan returns surviving pieces, full-depth and facing
loss records, and optional placed debris keyed to the relevant full-depth loss.
`check_damage` measures the actual closed solids and interference prisms of a
host's dressed geometry before export. See the
[contract](../../spec/masonry.md#11-breaches-in-straight-courses) and
[exportable example](../../examples/masonry/README.md#breaches-in-straight-courses).
