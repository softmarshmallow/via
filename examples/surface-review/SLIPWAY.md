# Spatial Design III · A slipway and a screen

## Questions before the trial

1. Can subdividing an unchanged path change a measured absence? Hold the
   actual triangles fixed. Reverse the path, insert a point in a void,
   then put real contact at that point. Compare the *interval* with a
   ruler before interpreting a changed first finding.
2. When the middle holds, what else was promised? Demand a continuous
   inclined apron, then change the use to a cradle riding on two runners.
   Try a blank between runners, an interior cut and a false diagonal.
   Try the same reasoning on a vertical projection screen with no route.
3. If an edit hides an obstruction, did the assembly, eligibility, query
   or candidate list change? Compare with all eligible faces in the same
   frame, including findings behind the first. Change one input at a time.
4. What would the author or reviewer lose if we deleted the extra check?
   Compare an edit, removal and undo. Count independent decisions to
   restate. Separate a saved edit from a newly detectable failure.

Require an independent expected answer and a valid counterexample before
changing a contract. Fix a contradiction where the promise is made.
Share a new operation only if a second use needs the same semantics and
the plain version demonstrably costs more under change. Keep the choice
of use, tolerances and eligible stock with whoever can defend them.
An incomplete capture leaves the corresponding question open.

## Reproduce

These are synthetic assemblies from [slipway.py](slipway.py), with no
world files, renderer or external assets. From the checkout root
with the [SDK environment](../../docs/install.md#7-development-and-windows)
on macOS or Linux, run

```sh
out=$(mktemp -d)
py=sdk/python/.venv/bin/python
export VIA_TEST_SOURCE=1 PYTHONPATH=.
"$py" -B -m unittest lib.review.test_geometry
"$py" -B -m unittest discover -s examples/surface-review
"$py" -B examples/surface-review/slipway.py > "$out/slipway.json"
"$py" -IB examples/surface-review/slipway_sheet.py < "$out/slipway.json" > "$out/slipway.html"
```

Open the HTML beside the JSON. Compare **Full apron**, **Slot** and
**Wrong diagonal**. The plan looks down on a 3000 mm run rising 600 mm.
In the elevation of the screen, up is vertical. Each eye view uses the
stock from that record alone, seen from 1.5 m high. Axes are east, north
and up. The lines run east. Expand a record for the actual coordinates.
The sheet covers the twelve patch trials. The other probes are in the
JSON and [tests](test_slipway.py).

For an installed comparison use `libvia==1.0.0a2` or the matching
[development wheel](../../docs/distribution.md#local-wheel-development). In the [disposable copy](README.md#run), run
`env/bin/python -IB slipway.py` and compare stdout with the source JSON.
Use the same interpreter for `-IB -m unittest discover`. The local macOS
arm64 runs agreed byte for byte on Python 3.12. No cross-platform claim.

## What ended the gap

A 1200 mm bed supports 0–350 and 850–1200. Insert a route vertex at
400. With unchanged faces and endpoints the old implementation reported
a 50 mm deficit at 350. Removing just that vertex gave 500 mm. A route
edit could hide 450 mm from a repair estimate.

The [interval tests](../../lib/review/test_geometry.py) insert every subset
of six cuts in both directions. Without the correction, 96 of 128
traversals gave the wrong length. Add a triangle touching the centre
only at 600. The first void must now measure 250 in either direction.
32 of 128 lengths were wrong. All 256 now agree. This is a geometric
point contact. It makes no claim that a load could stand there.

The [review library](../../lib/review/geometry.py) merges the existing
closed intervals in cumulative plan distance. It still sorts one segment
at a time. Round once, after the gap ends. Deleting collinear vertices
would leave the same failure at a bend. Joining all adjacent deficits
would erase the point contact. Keep the earliest finding and the tie
in favour of an obstruction. No new call or author input (R84).

## What needs backing

The yard requires a whole 1400 mm apron for one use. For a cradle it
requires just two 120 mm bands centred at N ±500. Probe the centre and
both offsets separately with [clearance](../../spec/static-review.md#1-clearance)
and no obstacles. Their widths cannot enlarge the support test.

| Edit | Evidence from the lines | Evidence from the requested area |
|---|---|---|
| Trim 400 mm off the north side | Centre holds, north line loses 3000 mm | 1,200,000 mm² missing in plan |
| Cut N 210–225 | All three hold | 45,000 mm² missing |
| Use the wrong diagonal | Centre holds, north gap starts at 429 mm | All four corners and the pair sum survive. 1,050,000 mm² repeats. Inspect the split. |
| Omit N −100 to +100 | Centre absent for 3000 mm in both uses | 600,000 mm² missing for the apron, zero for the cradle |
| Remove all stock, then lose the capture | All lines absent, then unmeasured | 4,200,000 mm² missing, then unknown |

`backing` takes the [exact coplanar patches](../../spec/static-review.md#4-competing-draw-faces)
between two sets of triangles. For these exact mm fixtures, project the
rational patch vertices onto XY and compare areas there. Count each patch
only after checking both sets for internal overlap. The wrong split
repeats one quarter and leaves the opposite quarter empty. Simply adding
the cross pairs gives the whole promised area. This recipe declines a
union total even for an intact panel supplied twice. A verified common
plane, positive projection and complete inputs matter. It cannot recover
pre-rounding faces or certify a rough surface within tolerance.

**Transfer test.** A projectionist needs one continuous picture on two
vertical panels. There is no supporting floor or foot line. Reuse the
same operation in XZ. The 180 mm break loses 270,000 mm² of the panorama.
Change only the brief to two pictures. Nothing is missing. Moving an
otherwise identical panel 1 mm behind its required plane loses all its
backing under the flush requirement. Neither the picture's legibility
nor the desirability of the break follows from these figures.

**Removal.** Change `launch(700)` to `launch(800)`. One number changes
with or without the area check. Old stock leaves two 100 mm strips bare,
even with three continuous lines. Refit and undo restore zero missing
area. Deriving the request from that old stock would erase the failure.
Removing the measurement saves no author edits and loses the slot and
the stale fit. Moving the same calculation into an SDK wrapper would
also save zero edits. Keep this restricted composition in the example.
For verified flat rectangles [Bellport](../bellport/spatial.py) can
already subtract the tops directly. For directional, sampled contact
and root connectivity use [masonry](../../spec/masonry.md#8-measuring-support-before-export).

A different promise needs a different check. In `trestles` three flat
tops each carry a 400 mm interior line. The continuous incline between
the ends has a first gap of 500 mm, including after inserting a vertex
at 200 mm. Checking that incline as a proxy for
the individual tops would reject an intended assembly. Neither result
establishes a transition between them.

## What the filter dropped

A feed table rises 250 mm in 1000. In `comparisons`, cross three frames,
two seam positions, presence of a lip and both travel directions.
Compare each selection with **all eligible parts in that same frame**.
The flag is exempt by choice. On the local forward route without the
lip, including the flag makes it the first hit ahead of the fin.
The lower plate shares the plan but clears in height. Keep the
support input fixed throughout.

| Selection | Part records tested across 24 queries | Equal reports | What it tests |
|---|---:|---:|---|
| Expand XY by 150 mm | 36 | 24 | Closed bounds of both visual and collider faces, from the lowest foot to 200 mm over the highest foot |
| Use endpoints alone in XY | 20 | 8 | The oblique bounds happen to keep the fin. Both axial frames lose this collider-only intrusion. |
| Remove the filter | 60 | Reference | One fewer host operation, same author edits. It tests the lower plate too. |

The first bound is conservative for these straight sweeps because each
horizontal component of a transverse offset is at most its length.
Both selections still scan all bounds. The counts measure the parts
passed to each review operation. They provide no timing estimate.
Keep candidates on the boundary. Four incomplete comparisons still
matched the first finding. Compare the full reservation conflicts too.
These are different questions. A panel exactly at the start obstructs
`clearance` and touches only the open end of `conflicts`. Move it 1 mm
inside and both report it. The lip occupies E 35–45. Starting at 120
misses it, starting at 20 or 0 finds it. Removing the lip clears all
three isolated queries. Choose the intended approach in the brief.
There is no universal inset or demonstrated need for a new index.

**Frame control.** Turn XY by the 3–4–5 rotation and round each point
to mm. The 320 mm seam stays exact. Going forward with the lip removed,
the fin stays first at 550 mm with a 25 mm deficit. Rounding the foot
height there before or after translating up 65 mm gives 203 or 202 mm,
by ties to even. At the 332 mm seam both plates still share vertices,
but their delivered slopes change. Exact support now fails over 1000 mm.
With the lip fitted, both it and the fin remain reservation conflicts.
Allowing 1 mm in the forward line test restores the lip as first.
That changes the question. Keep both results (R85).

With [the ways sampler](../../lib/ways/sections.py), a 1002 mm run at
nominal pitch 167 needs six intervals. The rounded turn spans (601,802),
just over 1002 mm, so it needs seven. Carrying the original stations
preserves correspondence and exceeds the requested pitch on the first
interval. Recompute the count on the placed run. Check the rounded
intervals separately if pitch is firm. Even a freshly divided (200,267)
run has a first step to (100,134), about 167.2 mm. Track original
stations separately for comparisons. This does not decide how generated
lots should be named.

## When no face crosses

The short query and ray in `enclosure` stay inside a box. No boundary
intersects either. Extending the ray meets the skin. With known closed,
outward-wound stock, masonry's `solid_intervals` independently finds
Z −100 to 600 at one point. An open panel cannot supply that evidence.
Keep [boundary tests](../../spec/static-review.md) separate from solid
membership. No generic winding assumption or inference from short rays.

## Decision and limits

[R84 and R85](../../docs/doctrine.md#5-rulings) extend the review practice.
No ruling is superseded. R37 still governs built surfaces, R81 the bound
assembly and R83 draw conflicts. No core vocabulary, step, SDK, loader
or world change follows. Reconsider a shared coverage operation if real
uses require the same union or tolerance semantics beyond these exact
panels. A larger set of rigid turns alone would not establish that need.

The project owner chooses the required regions, admissible stock,
approach, precision and what warrants a stop. The examples take those
decisions locally. A reviewer judges the composition at eye height (R15,
R17). The sheet is a geometric drawing. No human acceptance, native
rendering, controller movement, strength or performance was tested.
