# Five working frontages

This is an original construction exercise in the Bellport kit. Keep the
authored names with the work. A change in joint position must not rename
a tenant or move an unrelated shutter. A lot, a draw member and a triangle
are three different addresses. Compare Via placements and the exported
member rows separately. See the [identity chapter](../../spec/identity.md),
[assembled review](../../spec/static-review.md) and [shared boundaries](../../spec/masonry.md#meeting-at-an-authored-section).

## Acceptance cases

* At Spice Row keep two end shops fixed. Split the middle seven metres into
  two real shop fronts with new reveals, each fitted to the available width.
  Keep the upper lease intact. Reject a counter that cannot fit.
* On Copper Street fit a projecting timber parlour and a cross gable cut
  into a pitched roof. Add a loft and remove a storey independently. A
  balcony replaces one light. A damaged leaf retains its hinge and frame.
* At the abbey preserve the belfry, build a tall nave with a recessed
  portal and a rose with individual replaceable lights. Change the rose
  pattern without disturbing its outer stone seat.
* At the cloth exchange hold the central pedestrian bay at 3.6 m between
  pier axes. Fit a 20 m or 26 m run of unequal stalls to the same crossing.
  Each pier has one owner. Keep full pedestrian headroom under the crown.
  A dropped closing bar must fail both clearance and the capsule test.
* At the salt house the quay cap remains continuous. Seat the outer frame
  on independently fitted piles. Change the underwater grade locally.
  The sill must stay level, the feet must follow the bed and the near
  walk must remain clear.

Review actual output and undo every edit. Check named walking strips, real
support and collision, declared finish ownership and final draw triangles.
Inspect the assembled fronts at walking height, detail and wider views.
Separate measured intersections, visible effects and aesthetic judgement.

## Visit and edit

Follow the [launch instructions](README.md#play) with an installed local
development wheel. Each trial starts from the same authored world.

```sh
.venv/bin/python -IB prepare.py --change wider
.venv/bin/python -IB architecture_review.py
godot --path game
.venv/bin/python -IB prepare.py
```

Use **B** to inspect the named views and **Esc** to resume walking.
Use **I** for a member address and **K** to hide the finishing layer.
For the other trials replace `wider` with one of the names below.
After changing step source, review it and grant trust again.

| Place and bookmark | How to find it on foot | Edit and expected result |
|---|---|---|
| Spice Row · spice, counter, silk | Go east from the court to the lane between the two rows. The shop doors face south at northing 16 m. | `insert` puts Tea in 3.3 m before Ink & Paper in 3.7 m. Ribbons, Olive Oil and the existing upper storeys stay. |
| Weaver's house · copper, shutters, valley, loge | North of the court, face the upper windows at (29, 50). | `add_floor` or `lose_floor` moves the compound roof. `loge` trades the loom room window for doors and an iron balcony. `storm` breaks three slats and twists a fourth. |
| Abbey · minster, screen, needle, precinct | From the upper bridge at northing 98 m, turn north at the bell garden. | `glass` replaces the fourteen-light rose with a ten-light pattern in the same circular seat. |
| Linen Court · linen, pier, pass | Behind Spice Row, walk north through the sign at (51, 32.3). | `wider` spreads the end piers from 20 m to 26 m. The inner jambs remain at 49.2 and 52.8 m. |
| Salt house · salt, work, joint, piles, bed | West of the customs vault, walk south across the loading bridge at easting −46.15 m. | `slope` raises the submerged bank. Inspect the change under the floor at **bed**, a survey camera below the water sheet. The public approach stays level at the door. |

All five constructions use the existing frames in [kit.py](steps/kit.py).
[Architecture](steps/architecture.py) includes the counter cut list,
hinged leaves and the exchange. The front pitch rises 0.55 m per metre.
A cross pitch rises one metre per metre from each side to 1.65 m at the
ridge. Both meet at 3 m back from the eave. The front roof polygons end
on those two diagonals. The test reconstructs both ends of each flashing.
[Precinct](steps/precinct.py) cuts the two-centred mouldings to meet on
the centre line. Each circular seat surrounds a separate set of lights.
The door and lights have depth against a closed backing. The study is an
exterior with opaque glass and posed hardware. There is no cathedral
interior, articulated shutter motion or structural simulation.

[Salt](steps/salt.py) samples the centre and eight surrounding grid
vertices at each pad in one batch. All eight seats are centred on grid
vertices. A pad is less than a metre wide. Its base extends 102 mm
below the lowest incident sample, so either triangulation of each cell
keeps the pad embedded. The top stays 266 mm above the centre sample.
A flat collision deck and a ramp approximate the timber and three treads.
The path remains available with either finish state.

## Reproduce the checks

Choose new output folders outside the example. The first verifier copies
the sources into a temporary directory and exercises the installed SDK.
The second command compares direct, local and experimental layouts.

```sh
.venv/bin/python -IB verify_architecture.py --trust --display --out ../port-trials
.venv/bin/python -IB layout_study.py
.venv/bin/python -IB test_architecture.py
out="$(cd .. && pwd)/port-faces"
godot --path game -- --views "$out" --shots counter,shutters,rose,pier,work --surface-dump --motion
.venv/bin/python -IB draw_review.py "$out"
```

* [Trial verifier](verify_architecture.py) records build identities, timing,
  changed member addresses, Via reports and capsule walks. The negative
  `narrow` trial must fail before selection. `shut` legally builds a closing
  bar. Both the static strip and the character must encounter the bar.
  A duplicate wearing surface must also fail. The display option uses
  matching startup views for each original, edit and restoration. Image
  equality is a local regression check. Review differences on other devices.
* [Static review](architecture_review.py) measures the shop shade, jetty,
  portal and crossing strips against square-cut axial boxes and sampled flat
  ground, plus the named bearings and finish rectangles. Sloped, oblique
  and curved obstacles need their own geometry or physical check. The
  deck-edge protection, height samples and physics world are separate.
* [Native review](game/facades.gd) reads the displayed MultiMesh transforms
  and stock triangles of the listed groups. One binary record binds the
  owner, batch, slot and vertices. [Draw review](draw_review.py) checks
  the captured soup, including same-batch pairs, on a micrometre grid.
  Triangle ordinals and slots are local to that capture. The 1 µm bound
  covers conversion from the readback only. Unknown prior loss and normal
  changes remain. Inspect nominal zeros, opposed pairs and collapsed faces
  separately. The largest three distinct co-oriented member pairs per
  subject get two sample rays each, treating the selected stock as opaque
  and two-sided. Omitted neighbours, terrain and text can change exposure.
  Keep the exact construction check when the authored frame survives.
* The movement option saves 49 frames per subject. Each camera travels
  1.38 m sideways and back. These are inspection frames with still water.
  They establish neither real-time performance nor universal flicker safety.

## Which layer earned the work?

The [layout comparison](layout_study.py) runs the real stall and shop
emitters on explicit stations, two short local functions and a trial
interval allocator. It checks the same parts, signs, lamps, profiles
and reversal at four widths and one insertion. The allocator stays in
the comparison. Each new exchange width already costs one input with
the local function. A second allocation rule adds validation and a new
contract without removing an edit here. Keep direct cuts for the gable,
loading deck and ornamental work. The installed host and libraries already
provide placement, terrain, errors, clearance and triangle checks.

The verifier compares the exporter-owned full member paths and row
contents. A new upper lease or shutter does not add a Via placement.
Member identity and comparisons belong with this export. Do not persist
draw slots or use a placement report as a list of affected mesh pieces.
The example's palette, tenants, wear, camera, capsule and policy for
selecting complete states are author choices.

