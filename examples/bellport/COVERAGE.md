# Where to look in Bellport

[Play and edit](README.md) · [Site plan](PLAN.md) · [Build](world.toml) ·
[Source checks](review.py) · [Walk script](game/routes.gd)

The palace is now a customs house. Trade fills its court, the cloth
shops back onto a wet trade and electricity comes down the hill to the
quay. The design borrows the change of level through a palace undercroft,
the trading hall above shops and the continuous shaded frontage on narrow
plots. All dimensions, parts and arrangements here are invented.

## Architecture pass

The counts below describe the earlier kit checkpoint. The
[architecture exercise](ARCHITECTURE.md) keeps its 73 Via anchors and
adds a freestanding exchange and salt house to the assembled town.
The base now has 76 structures by the same counting convention. Tea
splits a lease inside a plot during one trial. The abbey precinct still
counts once. See the new verifier for eight additional edit comparisons
and ten new walks, five with finishing work hidden.

## Scale and ownership

The Via extent is 480 × 360 m at 1 m spacing. Ground ranges from the
submerged bed at −4 m to 36.026 m above the sea. The apron stands at 2 m,
the high road at 10 m and the north gate at 20 m. The southern view carries
the sea to the horizon beyond the playable area. The outer circuit measures
989.5 m at the capsule. The core concentrates the shops and civic buildings.
Garden walls, tree rows, vineyard plots and cliffs space out the outskirts.

Count 67 named tenancies on 15 fronts plus seven individual structures
(exchange with clock, court house, stair house, inn, abbey with bell tower,
open shed and light). This gives **74**. Exclude gateways, stalls, bridges,
service tanks and orchard frames. The 73 Via placements are a different
count of 67 plots, four utility posts and two landings. Named frames build
the other structures. Most dwellings have closed leaves and no furnished
rooms. The through rooms and gallery are public.

The table follows [the built ledger](../../docs/ledger/built.md). Each
location is a **B** bookmark or a named route. The edit column gives a
handle and expected effect. Observations refer to the base unless a change
is named. Other source variations in that column are exercises.

| Family | Location | Source and edit | Observed here and limit |
|---|---|---|---|
| §6 hierarchy, fork, curve, junction, alley | map, quay, dyers, span | `world.toml` sets widths with distance to named paths. Move a garden control point to change the smooth bend. | The outer road closes at customs. A street runs under the high crossing. Path widths shade the final ground. No traffic solver or computed right of way. |
| §6 footway, kerb, drain, paving, repair | dock, vault, market, court | `street.py` interrupts channels for turns. Change a skip index to move a crossing. `pigment.gdshader` separates flagstones, brick, tile and soil. | Kerbs flank the cart way. Grates, patches and a patterned court are visible. Drainage is modelled detail without hydraulic simulation. |
| §6 hills, stair, retaining walls, foundations | returns, steps, span | `upland.py` seats the vineyard against an inset stair. `kit.py` pairs treads with inclined collision. Change the tread count for a different step height. | Steps reach 10 m. All frontage origins agree with the field within 1 mm. Full foundation perimeters remain unchecked. |
| §6 stone arch bridge | span, high-road, under-arch | `upland.crossing` sets the spring, arch stones, bearing blocks and guards. Raise the spring to lift the soffit within the fill. | A capsule crossed at 10 m and passed below at 2 m. A continuous surface represents the road. Voussoirs have no individual collision. |
| §6 timber footbridge | timber, towpath | `harbour.bridge` refits boards, shoes, bents, rails and stairs to two named seats. Apply `bridge`. | The 19 m deck became 22 m. The route above grew about 3 m and the towpath stayed open. This kit requires level aligned ends. |
| §6 iron link | link, upper | `palace.court` seats beams on the house and gallery. Adjust the link and its turn together to change the landing. | The player crossed at 6.2 m and walked beneath. Top joints meet. Braces and rails are separate. No load calculation. |
| §6 utilities, line, corner, end, fence, drop, flags | poles, market | `pack.toml`, `world.toml`, `upland.poles`, `palace.square`. Move `corner` with `pole`. | Two wires and one fitted stock changed. The opening stayed walkable. The displayed curve uses the exported ends and sag sample. The house drop and flag cords are authored separately. |
| §7 transit | whole site | No rail or transit network in the brief. | Iron rails here are guards or launch ways. No transit claim. |
| §8 row, corner, detached, L and court | shops, inn, light, court | `plots.py` sequences frontage widths. `fronts.house` wraps end returns. `trade.inn` joins a cross wing below the long eave. | End houses have windows on the side street. The light stands alone. The plan shows the two inn wings. Polygon and road art on the chart is schematic. |
| §9 colonnade, traceried hall, covered market | vault, market, shops | `palace.hall` joins piers, voussoirs, lancets, foil trim, sales bays and the clock. Change one bay's trade and sign. | The square reveals the tower through the dark gate. Six ground bays carry the hall. The upper exchange is exterior detail. |
| §9 shared frontage, party walls, threshold, reveals | passage, balcony, shops | `fronts.py` gives each tenancy its starting wall and the row its end wall. Apply `open` or `balcony`. | Bread, lamps, cloth, citrus, books and pots share the arcade. The third bay opens independently. Doors on closed houses sit inside deep returns. Window reveals use projecting trim. |
| §9 timber rooms, roofs, eaves, gutters, pipes | dyers, inn, roof | `fronts.py` sets the upper projection, corbels, braces, eaves and downpipes. Change the timber projection to alter the shade. | Projecting rooms face the vats. Rear shelves and shutters face the service lane. Roof intersections are specific to these plans. |
| §9 water and dry vaults, public interior, upper loop | channel, vault, court, upper, terrace, roof | `palace.py` builds two openings, a separate east passage, landings and return stair. `trade.py` dresses the meal and drying frame. | The 275.9 m walk goes from customs through a room and court to the roof at 18.8 m and exits by a different stair. The boat channel is scenic. |
| §9 stone wall, stepped and iron guards, open gates | returns, north, poles | `upland.py` rotates each leaf at a jamb. Change the angle to narrow the approach. | The northern route passes between the fixed open leaves. Stepped guards sit beside the vineyard. No animated hinge or latch. |
| §9 stalls, signs, furniture, fountain, planting, light | market, dyers, shops, terrace | `kit.py`, `street.py`, `trade.py`. Reposition a bench or edit a crate of produce. | Lanterns light the passage. Tree pits, cloth spans, a loaded handcart and a fountain break up the paving. Jets are static. Decorative foliage and fruit have no collision. |
| §9 brick and iron repair works, crane, harbour fittings | yard, gantry, service, crane, quay | `harbour.py` repeats shed trusses around a hull. Adjust ribs, pipes, slings and bollards locally. | The walk runs between the piers. Tanks, launch ways, gantry, mooring lines and tackle are visible. Machinery and boats do not operate. |
| §10 origin, asset, material, binding, collision | poles, balcony, I on counter | `rail.gltf` uses named seats. `assembler.gd` batches by mesh and 32 m cell. Change `paint_overrides` by full ID. | The rust shutter survived insertion and reload. The headless test inspects the assigned value. The displayed test reads the MultiMesh value. Collision uses boxes and stair ramps. Small trim is visual only. |

For close work see [the construction study](STUDY.md), including the
quay fitting, folding grilles, cut roof runs, bridge plates, fruit trees,
cloth bindings, shaft supports, cart and balance.

## What the edits proved

The checked macOS arm64 run used the development wheel and Godot 4.7.2
Compatibility. A base of 48,353 member rows includes 266 collision-only
proxies. Of the 48,087 visible rows, 965 batches share 443 mesh stocks.
The game also creates signs, lights, the loader's ground and span nodes.
GPU draw calls were not measured.

| Change | Added | Removed | Updated | Identical rows | Result |
|---|---:|---:|---:|---:|---|
| fairlead | 33 | 1 | 0 | 48,352 | The uncut lid gives way to a flush plate, four cut edges and a roller assembly. The bed and seat retain their IDs, dimensions and placement. |
| open | 3 | 3 | 5 | 48,345 | Replace counter, lip and rear panel with a suspended board and its pins. Lift five fabrics. Keep both neighbours and all upper pieces. |
| balcony | 51 | 0 | 0 | 48,353 | Citrus gains brackets, a slab, rails, cloth and a pot. Its named shutter keeps the game override. |
| pole | 0 | 0 | 20 | 48,333 | Move the post from (−14,77) to (−12.5,78). The lower rail and palings refit. Only lower, feed and across change in the span export. |
| bridge | 16 | 0 | 235 | 48,118 | The east seat shifts from x=22 to 25. The west stair retains its place. Plank count grows from 59 to 69. |

Counts compare full member IDs and row values in `town.json`. Signs, paths,
span members and anchors are separate records. The height array was unchanged
in all five edits. Each undo reselected the same checked build ID. The last
reload exercised the R key handler. Five matched undo PNGs were byte-identical
on this host. No cross-device image equality or temporal flicker claim.

## What failed and how to reproduce it

- `bad_span` stretches the lower stock to 21.18 m outside its 2–11 m
  range. The existing town library emits `step.spans.fit` and selection
  stays on base. `blocked` builds legally but the first walk hits
  `gate/fallen`. The verifier expects both failures.
- A barrel once obstructed the lengthened stair. Put the fourth cargo
  group back at (33,−17), apply `bridge` and run the footbridge walk.
  The player stops at `cargo3/cask2/staves`. Moving it clear fixes the
  authoring. Keeping the inner west bent at x=8 also left its edge over
  the bank. Testing all four corners moved the bearing to x=7.65.
- The gallery used to reach 30 mm into the landing. Set its centre to
  23.1 and width to 8.24 to reproduce. `review.surfaces` checks only
  the square-cut top triangles of the five adjoining platforms, deck
  planks and selected cap (130 on base, 150 after the bridge move, 138
  with the fairlead). Each assembly is checked separately. It measures in
  integer micrometres. The corrected skins meet or leave the designed
  8 mm plank joint. This says nothing about other faces or rounded,
  rotated planes.
- `review.geometry` checks a 620 × 1,780 mm passage envelope behind the
  counter, against square-cut members and the flat shop support. Base
  hits the silk even without its own collider. The opened cloth clears.
  Godot separately tests the counter ray, rear wall, actual threshold
  and player support. The walking script starts each independent test
  at its first point. The full survey reaches all eight seals continuously.
- Run `verify.py` and compare `balcony-via.json` with `summary.json`.
  The placement change list is empty while 51 member IDs appear. The
  compiler tracks the Via entities. The custom export owns these smaller
  identities. Keep the comparison with the example until a second consumer
  shows a common contract. The same distinction applies to material overrides
  and which group of pieces constitutes one building.

## Other Via examples

[Market](../market/README.md) follows streets with repeated modules.
[Townland](../townland/README.md) derives streets and lots. Bellport instead
authors the plot sequence around the public passage and the two-level
crossings. [Kit](../kit/README.md) isolates fitting and storey failures.
[Linear spans](../linear-spans/README.md) supplies the actual bearing stock
and fitting step used here. [Alder Crossing](../engines/godot/README.md)
demonstrates the installed reader, capsule tests, streaming and export.
Bellport uses one resident site. Only its kit, game and local comparisons
live in this directory. There is no new Via language form.
