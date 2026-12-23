# The hillside exchange

A drawing can record what was built, suggest an edit or show a promise.
Only the author can choose which. This worked example uses ordinary Via
worlds, changes, an export step and a small host. The assembly and checks
are local to these shops. All dimensions are project choices in integer
millimetres, east, north, up. No building standard is implied.

## Read the brief

The stair enters a public gallery from the south. Its mouth occupies
1,000..2,000 of the 6,000 mm rim. Keep that interval open. On the rest,
the market wants a visible top, a continuous handhold and a body that
stops a player. A solid wall can take over the barrier. To end the
handhold there the owner must also change the brief. A neighbouring
deck at the same height can remove the drop. A lower path cannot.

Keep the front approach clear even at a shuttered shop. A vendor may
hang a sign there without a physics body. A blank between stair and
wall may be a court. Ask what it serves. Keep the tower's south pane
clear of the cooper's roof unless the panel is deliberately blind.
Cut or move the roof, or revise the promise explicitly.

Before fitting stock try a stair at 1,500 with the opening still at
1,000. Check the eastern 500 mm of the arrival. If the opening rules,
move the stair back. If the stair rules, move the opening and refit
both sides. With both fixed, reject the mismatch. Test the last tread and
the full 6,000 × 2,400 plate at the promised level in mesh and collision.
Leave the first 1,200 mm of the landing free for arrival.

These are Via example decisions under R15, R17, R18, R36, R71 and R81.
No new kind, map layer, lint, default coverage or SDK API is involved.

## Draw before building

Copy this entire folder. Use Python 3.12. The first two commands need
only the standard library. Use a fresh output directory outside the copy.

```sh
out=$(mktemp -d)
python3 draw.py "$out/layout.html"
python3 draw.py "$out/shift.html" --change shift
```

Read the arrival on both levels, the elevation and the section. The
dotted stair is above the lower cut. Read the rim's required or advisory label. The
dashed path, projected hillside and shop outlines describe intent.
No part of this sketch satisfies a check. Change `mouth` under
`change.shift.step.market.params` in [world.toml](world.toml) to 1500
to try the repair. Keep the original for the fixed comparison below.

### Start with an existing world

Use the build instructions in [Station](../station/README.md) and
[Village](../village/README.md). Supply their build paths as STATION
and VILLAGE. The script reads the two examples' specific feature IDs,
meetings and terrain grid. It requires NumPy for the grid. It adds no
input to either world.

```sh
python3 draw.py "$out/tower.html" --build "$STATION"
python3 draw.py "$out/hill.html" --build "$VILLAGE"
```

Compare `stair_1` with `stair_3`. Read the named destination from
`meets.json` and the rise from `z0` and `z1` in `features.json`.
The route section omits the walks across the landings. The player map
groups nearby heights for display. Group membership gives no new link.
In Village the section shows the nearest grid column to E 18 m and
projects floor spans. Use Village's own measures for the exact wall
foot and its sampling limits. Compare the eye views in each world's
Godot sheet. For a built turn use [Clock Market](../bellport/SPATIAL.md).

## Build, break and restore

Use the checkout and `libvia==1.0.0a3`. To test a
[development wheel](../../docs/distribution.md#local-wheel-development),
set `WHEEL` to its full path. Read the [exporter](steps/market.py), the two imports,
[host](trial.py) and [binding](walk.gd) before trusting the copy.

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python "${WHEEL:-libvia==1.0.0a3}"
py="$PWD/.venv/bin/python"
"$py" -IB -m unittest discover
"$py" -IB trial.py "$out/study" --trust --display
```

Open `study/index.html`. Run without `--display` for static checks only,
or use `--walk` for headless probes. The two native modes need Godot
4.7.2 on PATH. The host uses a fresh trust profile inside the requested
directory and respects VIA_DEV_STORE. The full trial expects the supplied
faults. A successful run means each expected outcome was observed.

For your own edit use `--change` with one or more named changes. The
following first command **should exit 1** after writing its report.
Inspect `broken/candidate.html` and `results.json`. Both required spans
are missing in all three channels. Run the other commands separately.

```sh
"$py" -IB trial.py "$out/broken" --trust --change empty
"$py" -IB trial.py "$out/fixed" --trust --change handover
"$py" -IB trial.py "$out/moved" --trust --change buried --change away
```

### A landing that looks clear

Compare `join` with `shift_join` and `shift_quayside` in the edit log.
The flight now extends to E 2,500. Removing a rail or adding a level
quay lets the capsule through. Neither changes the fixed opening.
Moving the opening solves `refit_quayside`. In `refit_join` the quay
still intersects two steps by 500 × 300 mm in plan, 12 and 200 mm deep.
Slide the quay east 500 mm. Check the new join and the preserved west rail.

```sh
"$py" -IB trial.py "$out/start" --trust --change join --select "$out/current.json"
# Expect exit 1 and the same selected kit.
"$py" -IB trial.py "$out/clash" --trust --change refit --change join --select "$out/current.json"
"$py" -IB trial.py "$out/repaired" --trust --change refit --change join --change slide --select "$out/current.json"
```

Each trial rebuilds the unmodified world and compares its identity and
export. Optional selection replaces a kit file only on acceptance. These
three commands test stock only. Add `--walk` for binding and probe records.
The [focused views](../README.md#follow-one-question) read the full study.
[Bellport](../bellport/SAFFRON.md) also keeps a playable selection.

| Change | Inspect | Where to edit |
|---|---|---|
| direct, base, open, upper, lost | Direct facade and shell have the same stock. Opening a shop trades a shutter for one floor. Removing the selected floor fails. | Shopkeeper sets scope, door and level. There is no player map or interior reach graph for these boxes. |
| shift, refit, service, court, flush | Shift leaves 500 mm of the arrival obstructed. Decide what to do with the strip. A label documents a choice and certifies no route. | Market owns stair and mouth separately. |
| sign | The vendor obstructs the closed shop's 1200 × 2100 mm outside approach. | Move feature.vendor. The sign has no collider. |
| buried, rake, dormer, blind, unspecified | Compare a stepped roof against the 1000 × 1200 mm pane, a cut, an exemption and a review question. | Cooper owns eaves in [cooper.toml](cooper.toml). District owns import offset, roof height and rise per course. Tower owner chooses pane role. |
| broken, empty, quayside | Remove one side, then all. The last case makes the same exposure advisory. | Market chooses protection. No citywide rule. |
| ghost, hidden, wall, handover | Separate the visible top, collision and grip. The east wall ends a handhold only with explicit consent. | Set edge and hand_end. |
| join, lower, separate | Remove the drop with the [quay](quay.toml), lower it or slide the import east. The last leaves 2000..3000 exposed. | District owns the import and height. |

## What the measurements cover

[The checker](inspect_market.py) sweeps the named gallery's south side
between every box endpoint, even with zero rails. Half-open intervals
use integer mm. Joined here means an abutting visible, colliding top
at exactly the same level. A top must cross the line at +960. Hand
stock also needs the kit's grip flag. One blocker must span +100 to
+900. These are the market's tests. They say nothing about ergonomics,
unsupported sides or what ought to happen in another game.

The tower check projects mesh boxes occupying the 160 mm band just
in front of its south pane. It counts the union once. The physical
test excludes distant occluders. See each page's pane view for the
camera result. The approach test uses positive volume. Mere contact
has zero overlap. Both checks require the complete axial box inventory.
Use [static review](../../spec/static-review.md) for final triangles
or [surface review](../surface-review/README.md) for coincident skins.

Read `clear` as no failed applicable check. Review prompts, exemptions
and untested movement remain separate. Without native mode there is no
binding or movement evidence. With it, `native.json` records instantiated
mesh and shape bounds rounded to mm for full and coarse display. Coarse
omits the upright trim. A capsule of radius 280 and height 1760 walks
the two thresholds and from the top tread onto the landing with gravity.
A fresh body starts each probe so a previous floor contact cannot snap
the next probe to the deck. The rim probes move horizontally from both
sides at E 500 and 3200 without gravity to isolate blocking. Compare
outcomes separately from trajectories. Gravity traces can differ by a
few millimetres on the same kit. Those probes cannot prove stair traversal, fall behaviour,
all possible paths or visual quality. Eye views are for human review.
