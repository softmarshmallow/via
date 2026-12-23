# quay

A small harbour town on a 256 m slope down to water (docs/plan.md, M3). The land rises north from a
harbour; a waterfront (`quay`, lib/town's `waterfront`) owns the bank and the streets end on it
(R18); one main way (`high_street`) comes down from the gate to a named point on the quay, written
by its ends and routed over the land (R16); lib/town's streets step lays contour streets, cross
streets and streets down to the quay; the core nodes them into the network `town` (blocks) and cuts
the lots (`lots`); the houses step fills each lot's frontage with a row of town houses wall to wall, on one level
terrace per row. Eight views stand at the
meetings (R17): way and water, street and waterfront, street and street, lot and street, way and
street, the town from the gate, and two at the quay wall (along its top, and at its face from the
water).

| File | What |
|---|---|
| `world.toml` | Layer `world`: the land, the harbour, the quay, the main way, the district, the streets step, `[network.town]`, `[cells.lots]`, the lint. |
| `layers/town.toml` | Layer `dwellings` (rank 1): the houses step, the ground paint, the views. |
| `changes/` | `move_hill` (the crest moves 80 m west), `clear_one`, `pin_one` (a shed on a lot), `unrelated` (the district's east edge comes in 6 m). |
| `expect.toml`, `measure.py` | R13's four obligations and the counts, measured. |

## Build

Use `--change grade` to [compare the junction](../grading/README.md)
where the gate road crosses the first contour street. Re-survey it after
moving the hill.

[Install Via](../../docs/install.md) and activate its `env.sh`. Run from the
checkout root with Python 3.11+ for measurements. Review the Python
steps listed by `via trust` before granting permission.

```sh
via trust examples/quay/world.toml
via build examples/quay/world.toml --out build/quay --store build/quay.store
via check build/quay
python3 examples/quay/measure.py build/quay --check base

via build examples/quay/world.toml --change examples/quay/changes/move_hill.toml \
    --against build/quay --out build/quay+move_hill --store build/quay.store \
    --diagnostics build/quay+move_hill.diagnostics.json
via check build/quay+move_hill
python3 examples/quay/measure.py build/quay+move_hill --base build/quay \
    --run build/quay+move_hill.diagnostics.json
```

Move the hill 80 m west and look at the streets and houses on the new
contours. Here `--run` reads the build's **diagnostics** file. It contains
the view reselection records that the build directory leaves out. Append `--check move_hill`
to the last command to compare with the recorded [bands](expect.toml).

To render a comparison, use Godot 4.7.2 with a display. Set `GODOT` if the
executable is outside PATH.

```sh
GODOT="${GODOT:-godot}" engines/godot/sheet.sh \
    --before build/quay --after build/quay+move_hill \
    --out build/quay-sheet --option water=tag:water_level
```

Quay paints its own streets and shore. A path overlay would hide
the gravel on the deck.

## Town-lib pass (2026-11-15)

Rows of `house_row` (7 m, stone) and `house_narrow` (5 m, render) stand wall to wall along each
lot's frontage, fronts on the footway's back edge (the street's own `keep_out`), doors on the
street; gaps fall at lot edges (0.5 m) and junctions. Each run stands on one `terrace`. Streets are
setts kerb to kerb (4.5 m, main way 6.5 m) with flagged footways (1.5 m, 2 m); the deck and 3 m of
quayside are flagged, the wall face stone. Base: 123 houses on 74 of 135 lots (was 52 on 52),
`place.keep_out` 0 (was 7), `place.relief` 9. The 61 empty lots are corner triangles and wedges no
8.6 m deep house fits, and corner houses inside a cross street's keep_out.

## Corners, wedges and the town wall (M5 slice 3, 2026-11-17)

The town kit's owed change 3. Where two lots meet at a block's corner (the two triangles the
corner's bisector cuts), one `house_corner` stands across both: a square house under a hipped
roof, its front to one street and its side door to the other (houses.py rule 2c). Where no 8 m
deep row stands clear of a street's footway, a row of `house_shallow` (6 m front, 4.5 m deep) is
tried at every half metre along the frontage (rule 2b). A stone wall (`town_wall`, lib/town
kit.py and the starter pack's wall kit) runs a metre outside the old town's west, north and east
sides: end piers at its two ends and either side of each gap the land's `keep_out` opens (the
ways out, the quay), corner piers at the two top corners, bays and fillers between, each piece
level on its own footing. Base: 127 houses on 90 of 136 lots (was 110 on 64): 9 corner houses on
18 lots, 8 lots of shallow houses; 46 lots empty (was 72); the wall 240 pieces in 8 stretches, 7
gaps, none open, none off its footing. Views `corner_houses` and `wedge_house` show them; the wall
shows in `from_gate`. Left empty: lots between two streets 10 m apart (no house clears both
footways), 7 corner pairs too small once both streets' keep_out is cleared (most beside the main
street, 5.25 m), and the steep lots of rule 7.

## Known faults (M3 slice 2 walk, 2026-11-15)

- (Fixed, M3 slice 5 ways) The main way fell 2.38 m in its last 3 m onto the quay (`way_water`'s
  walker stopped there) and `d35`, `d175` ended at 0.47 m a metre: the quay's `ends` hold (lib/town
  `waterfront`) brings a way's bed to the deck at `end_grade` (1:5). The steepest metre of the last
  20 m of a way on the quay is now 0.34 (`way_end_grade`; the first 2 m of `d35`, `d175`, where the
  deck's 3 m `bank` fade is concave), the main way's 0.20. The wall no longer runs round the quay's
  ends (80.8 to 35.6 degrees past them). The hold changes the ground the streets step reads by the
  quay: base 138 lots, 128 houses, 9 `place.relief`, 14 `doors_off` (were 135, 125, 8, 12).
  On the combined slice 5 tree (ways, streets and houses together): 136 lots, 110 houses, 9
  `place.relief`, 0 `doors_off` (expect.toml, "M3 slice 5 (fix)").

- (s4 town pass) 8 `place.relief` in base: on a down street each house of a row is its own floor,
  and the step under the party wall falls within one 0.5 m post cell of the footprint, so the
  exact relief reads part of the neighbour's floor. A raised floor (`doors_off`) has no steps.
- (s4 town pass) 60 of 135 lots still empty in base: by the frontage frame, 16 triangles, 4
  quads and 36 polygons whose frontage and depth would hold a house but no rectangle stands inside
  the outline (or the corner house falls in a cross street's keep_out), and 5 too shallow. A
  shallower `fallback` asset (houses.py rule 2b, `house_low`) filled none: it is 8 m wide. A
  corner house facing both streets is owed. (M5 slice 3: done, above; 46 lots empty.)
- (s4 town pass) `move_hill`: `d105` now runs down from `s0` and ends on the main way where it
  crosses it (streets.py step 6), a street of 23 m between the way's hairpin and s0.
- Dead ends are lib/review/form.py's (`dead_end_count` 0, `edge_ends` 5 in base: ends on the
  district's edge and at the gate are counted apart, form.py "Dead end and edge end").

- (Fixed) Lots facing the quay beside a cross street were 12.4 m deep: the cross street's first
  station cut ran square across the quay's band (geometry.md 3.6 step 5 now stops a cut at the
  corner's bisector, case `cells_corner`). Base now has 52 houses, 9 of them fronting the quay.
- 9 houses still show `place.relief` on their terraces; the houses step leaves a run out where
  its terrace would move the land past `max_cut` (houses.py rule 7), a prediction, not the core's
  own check.
- The paint's edge to the grass blends over about a metre at 0.5 m posts: crisper than the earth
  smudge, not a kerb line.
- The deck read as earth on the slice-2 walk because the sheet command drew the paths overlay
  over it, and because the shore row sorted before the street row by id (fixed: `order = 1`).
- The wall face shows from the water (`wall_face`) only as a low grey band; there is no face.
- The main way's foot cuts a 1:2 cone into the harbour floor (`field.effect_cut`, lib/town: a
  path's length has no name in a kind's formula).
- The route cost is convex in the land's slope but not in the course's grade: on an even fall the
  way still runs straight down; with the hill moved it winds round the hill's east side with
  small zigzags `smooth` leaves.
- `move_hill`: `s0` ends on the main way where the way runs along the contour, so the east half of
  the town has no streets, only lots along the way.
- (Fixed, s4 town pass) Doors do not meet the footway: each terrace now stands at the footway's
  height read 2.5 m out from its doors (houses.py rule 8), cut into steps where the footway climbs
  more than 0.6 m, and carries a metre of flagged apron out to it; base 103 of 125 doors within
  0.3 m of the ground 3 m out (`doors_level`, measure.py), 12 more than 1 m off: rows whose floor
  rule 7 raised (up to 1.5 m) to keep the terrace's cut within `max_cut`, which have no front
  steps yet. Was: each row's terrace is level at its own
  ground, not at the footway's, so 1 m out from the door the land already falls or rises 0.5 m and
  on the footway (3 m out) it is more than 1 m off the floor for 91 of 123 doors in base (59 above
  the street, 32 below; 10 within 0.3 m). On foot the doors stand over grass banks.
- (quay-walk) `street_quay` is written at a point, so in `move_hill`, where no street reaches the
  quay at x = 198, it looks into the quay row's back walls; it does not follow a street end.
- (quay-walk) Rows wall to wall close their blocks: the reach lint's walker finds 12 separate
  pieces of open ground in base (back gardens no one can walk into), though all 132 stated pairs hold.
