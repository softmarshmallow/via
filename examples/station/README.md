# station

A lighthouse and its keeper's cottage, inside (docs/plan.md M5: "indoors reachable through a door";
challenges 14, 15). The spike's station written again in the v1 vocabulary on lib/building's kinds:
every floor is a kind surface of a `storey`, and every way between floors is a meeting
(spec/surfaces.md 4.4, 6.4). Four round tower storeys joined by three spiral `flight`s, each upper
storey leaving out its stairwell; a cottage storey of four rooms 0.15 m above the store, joined by
the `tower_step`; two `doorway`s in from the ground. Written by hand: lib/building's `lay` lays
rectangular buildings with straight flights. Beside them, the net loft is one `building` feature
that `lay` lays: two storeys of a primitive kit, a door, a straight flight, three rooms.

| File | What |
|---|---|
| `world.toml` | Storeys, rooms, flights, doorways, footpaths; wall runs ending 1.1 m clear of each door and the step; dressing as sets, runs and hand instances with `surface`; the net loft, one `building` laid by `lib:building/lay.py`; the building check (`lib:building/check.py`, measuring each door's clear width). |
| `pack.toml` (kit) | `kit_wall` (1 m), `kit_half` (0.5 m), `kit_corner`, `kit_lintel` (over the door) under `structure/kit`, with `role:` tags and `params.pitch`, for `lay`. The loft is sized to it: until K2 of `docs/plan-kits.md` a 0.1 m slip closed sides that were not, 46 of them. |
| `pack.toml` | Primitives for the furniture and walls (the shipped packs have none); `*_top` ids lowered onto table tops. |
| `layers/views.toml` | Bookmarks at each door and inside every room; one out of the front door, one down the step, two up the loft's flight. |
| `changes/move_stair.toml` | `stair_2` and its stairwell 30 degrees on: both meetings hold, every room reached. |
| `changes/close_passage.toml` | `tower_step` no longer ends at the passage: the tower's 4 storeys and 4 rooms reported unreached. |
| `stair_points.json` | Points for `via query surfaces_at`. |
| `expect.toml`, `measure.py` | Measures, bands and protocol. |

## Build

[Install Via](../../docs/install.md) and activate its `env.sh`. Run from the
checkout root with Python 3.11+ for measurements. Review the Python
steps listed by `via trust` before granting permission.

```sh
via pack check examples/station/pack.toml
via trust examples/station/world.toml
via build examples/station/world.toml --out build/station --store build/station.store
via check build/station
via query examples/station/world.toml surfaces_at \
    --in examples/station/stair_points.json --out build/station.sat.json
python3 examples/station/measure.py build/station --surfaces build/station.sat.json --check base

via build examples/station/world.toml --change examples/station/changes/close_passage.toml \
    --against build/station --out build/station+close_passage --store build/station.store
via check build/station+close_passage
python3 examples/station/measure.py build/station+close_passage --check close_passage
```

The base query finds five surfaces at the stair probe. Removing
one connection leaves eight tower spaces unreachable. Expect eight
warnings for those rooms and storeys. The cottage remains accessible.

To render a comparison, use Godot 4.7.2 with a display. Set `GODOT` if the
executable is outside PATH.

```sh
GODOT="${GODOT:-godot}" engines/godot/sheet.sh \
    --before build/station --after build/station+close_passage \
    --out build/station-sheet
```

## Known faults (M5 slice 2 tree)

Measured with `measure.py` and read on the sheet (`engines/godot/sheet.sh`, both changes):

- (Fixed at the M5 close.) Every view's `toward` target on a floor got the terrain's z in
  `features.json` (`lens` 0.01, `telescope` 0.01, `stair_2.end` 0.01, `kitchen_table` -0.01), so
  each camera in the tower looked down through its floor. An instance named as a target now takes
  the floor it stands on and a path's end the floor its `ends_at` names (`lens` 9.85, `telescope`
  6.7, `stair_2.end` 6.7, `kitchen_table` 0.45; surfaces.md 4.1, case `target_on_floor`).
- (M5 close) `move_stair` laid stair_2's foot at the living table (`up_stair_2` blocked after
  1.6 m): the change moves the table too, and `measure.py`'s `in_flight` counts dressing on a
  flight's line below its tread (0 in every build).
- (Slice 3) The spirals are climbed on foot: `up_stair_1..3` follow each flight's points (`along`,
  build.md 15.1) to the floor above. `up_stair_3` and `in_lantern` end `blocked` against the lens,
  their own target, because its body loads unnamed. The watch room's desk and the living room's
  bench stood on the flights' feet; they moved. No wall member gives way (`wall_gave_way` 0, was 8)
  and the tower's doorway is the ground storey's height, a closed upper ring over it
  (`open_above_door_mm` 0, was 9350). `at_back_door` walks in through the door.
- With the passage closed the walker still crosses the step (`down_step` arrives in the store):
  a closed door is the meeting taken away (the lint reports the tower unreached), not a leaf.
- Stacked flights crossed in plan: 16 `geom.unowned_crossing` warnings, each false, until K6 of
  `docs/plan-kits.md` (R71, 2026-11-23: two paths that each own a surface meet only where those
  surfaces are at one height). Now none.
- lib/building's `lay` leaves no gap in a wall between rooms for a flight: with the loft's cut at
  x = 49.3 the walk up its flight stopped at 2.89 m against it. The cut is now west of the flight.
