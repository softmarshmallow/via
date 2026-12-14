# Bellport · low-poly construction study

[Play](README.md) · [Locations and edit results](COVERAGE.md) · [Public SDK](../../docs/sdk-workflow.md)

Can an author fit one small component into a town, check its joins and
find it in the running game? Start at the water gate. Zooming in should
reveal how a thing is held up, what it serves and where it can be repaired.
Read the town through work in progress. There are no character meshes.

The figures in this study refer to the figure-free kit checkpoint.
For the subsequent five-subject pass and the new architectural edits
see [Five working frontages](ARCHITECTURE.md).

## Inspect at three distances

1. In **vault**, follow the clock through the shadow. The heavy arch is
   repeated in depth. A thinner ring, projecting key and the port's
   compass mark finish its mouth. In **stonework** look for the same mark
   on a pier, alongside a caged light. Toggle **K** in either view.
2. Enter the shaded **fivefoot** walk. Locate Cloth by the third brass
   badge. Follow the continuous border past the party walls and compare
   the folding grilles with the open counter. In **weigh**, point **I**
   at a brass stem. The triangle has a name and colour even where the
   physics ray passes through. Hide trim and check that the hit goes away.
3. Look down from **roof**. Trace a run of red tiles up to the ridge.
   Beneath the eaves find the hopper, pipe collars and turned foot.
   In **terrace** the pot ledge and drying canopy share the occupied half.
   The other half gives a clear view along the return.

**K** changes only the visible prefix of each MultiMesh. The example
packs `/finish/` members last, keeps their index bindings and rejects
collision in that layer. It is a selective comparison. A hull, a handcart
and a fountain are substantial assemblies even without trim. This switch
neither unloads meshes nor substitutes for distance-based levels of detail.

**I** first tests batch and member bounds, then triangles in stock space.
The separate solid query uses physics. The kit result is a two-sided
debug ray up to 12 m. It can pass through other renderers' surfaces,
ignores alpha and cannot prove which pixel won a depth test. Use the
labels as addresses. For `market/stall1_2/finish/scales/stem`, start at
`square` in [palace.py](steps/palace.py), then follow `goods` and
`balance` in [workshops.py](steps/workshops.py). Runtime batch and
instance numbers may change on rebuild.

## A cap as a small assembly

1. At **capstone**, start with `quay/cap0_-6`, centred at (−6, −23.9) m.
   [stone.py](steps/stone.py) separates its bevelled bed, collision seat,
   lid and cramps. A deliberate joint separates adjacent caps. The level
   wearing surface is 1,984 × 900 mm, 60 mm thick, 2.225 m above the sea.
2. Run `.venv/bin/python -IB prepare.py --change fairlead` and reload
   with **R**. [prepare.py](prepare.py) declares one 1,170 × 602 mm
   permanent cover in the cap's local frame. The installed
   [masonry library](../../spec/masonry.md#12-owned-surface-of-a-panel)
   splits the face in integer micrometres. Four remaining pieces and a
   flush plate replace the lid. Two rollers, a lower sleeve, hold-downs
   and a separate collision proxy sit above it.
3. [review.py](review.py) reads the actual delivered rectangles. It
   checks bounds, level, material, insert size, total area and positive
   area competition between their top triangles. Retaining the old lid,
   lifting the plate 1 mm and taking 2 mm out of one cut fail separately.
   The player passes along the quay. A vertical physics ray hits the
   seat at 2.225 m or the fitting proxy at 2.725 m. The kit ray hits the
   lid or sleeve. Run preparation without a change and press **R** to undo.

Only the declared finish is partitioned. Keep the bed and the cramp
attachments. A removable cover with a visible underside, different
states or a second transform needs its own decision. The check covers
parallel faces in this common frame. Rounding after arbitrary rotations
can break parallelism. Silence on another pair does not establish a gap.

## Follow the construction

| View | Kit and author exercise | Observed in the running town | Boundary |
|---|---|---|---|
| customs, guild, belfry | `stone.archivolt`, `exchange`, `upland`. Change a ring's joint or tooth count. | Repeated cut stones turn about the spring. Brass marks recur on the hall, gate and tower. | Fit the spandrel and bearing to the chosen opening. |
| fivefoot, balcony, dyers | `workshops.arcade`, `blind`, `street`. Change a badge, slat spacing or drying length. | Tessellated walk, scissor grilles, pegs, hoops and paddles frame the narrow shops. | Folded hardware has a fixed pose. |
| cart, weigh, fountain | `workshops.barrow`, `goods`, `water`. Change a wheel sector or the stock on a counter. | Tyres and spokes share an axle. Chains end at the pans. Eight arcs enter the pool. | Pans, cart and water jets are static. |
| upper, joinery, timber | `iron_link`, `harbour.bridge`. Move the east seat with `bridge`. | Ties and rivet plates under the gallery. Straps follow the two moving timber bents per side. | Named timber bearings checked separately from decorative iron. |
| roof, terrace, light | `roof_tiles`, `terrace`, `beacon`. Change a pitch or hanging runner. | Roll tiles meet the ridge. A trellis shades the table. Brackets support the lamp walk. | Dense tile runs are concentrated around the close route. |
| yard, quay, capstone | `harbour.shipyard`, `boat`, `workshops.cradle`. Change a rib station. | Part planking exposes the hull on chocks. Afloat, floorboards and strakes follow the same rib table. | Overlapping plank ends and approximate bilges. No buoyancy or structural model. |

## Where Via helped and where work remained

- **Placement and terrain.** The export reads 73 named placements, path
  data and batched ground samples from the SDK. The existing town step
  refits real stock and rejects a span outside its range. [Coverage](COVERAGE.md)
  records the separate checks needed at bearings and doors.
- **Host and step.** Calling `via.library("masonry.boundary")` from
  `steps/dress.py` in the project worker raised `protocol.raised` with
  `FileNotFoundError` for the wheel runtime. The SDK worker receives a
  snapshot. Keep the host-only call in `prepare.fairlead`. Feed its cut
  list through a change to `step.buildings.params`, so it is an explicit
  build input. The runtime error alone can be misleading when the host
  has the wheel. A more useful diagnostic would name the worker boundary.
- **Identity.** Compare `fairlead-via.json` to `summary.json` from
  [verification](README.md#verify). The Via change list is empty. The
  example-owned export loses one row and gains 33. The same happens for
  a 51-piece balcony. A stock name derived from insertion order also
  renumbered unrelated profiles. The kit now keys each cut by its
  translation-normalized section. Stable member names and an explicit
  diff stay with the export. A second independent exporter would help
  establish which provenance fields are worth sharing.
- **Placement bugs.** An elevated roof run ended 6.613 m too high after
  adding the eave height twice. The ridge test reconstructs the endpoint.
  A horizontal section pitched the wrong way mirrored the fountain rim
  and boat soles. The rendered check reads the actual instance transform
  and checks all eight rim corners. Headless checks use the transform
  before upload because the dummy renderer has no buffer readback.
  A legal build can still be assembled incorrectly in the game.

## Measured cost

Godot 4.7.2 Compatibility on macOS arm64, one resident town. Counts in
`summary.json` are for kit geometry only. The terrain, water, separate
span nodes, lights, labels and additional render passes are excluded.

| Checkpoint | Drawn members | Mesh stocks | Cell batches |
|---|---:|---:|---:|
| First figure-free pass | 27,960 | 475 | 854 |
| Cut arches, one section per orientation | 35,041 | 764 | 1,498 |
| Same arches, one radial cut turned in place | 35,041 | 406 | 905 |
| Finished town | 48,087 | 443 | 965 |

A 17-piece test checks all four corners of each rotated wedge within
0.02 mm. With all detail present, dropping the redundant horizontal
subdivision on straight-sided rotational stock reduced the count from
1,630,784 to 1,398,548 triangles. Compare by setting `mesh.rings` to 1
in the cylinder branch of [assembler.gd](game/assembler.gd) and running
the same checks into a second directory. Of the final total, 17,371 trim
members contribute 586,688 triangles. Rounded foliage, fruit and fittings
deserve profiling before more carving. These are whole-scene counts before
culling. Actual GPU calls, frame pacing, streaming, export performance
and production texture budgets remain unmeasured.
