# Saffron Passage

## A second way into Linen Court

The spice and dye trades share a problem. On the old plan, a shopper on
Salt Road must go around a full block to reach the cloth stalls. Open the
eastern end of Spice Row. Retain the three western leases and the public
crossing under the bourse. The two eastern owners agree to take different
roles. A high arch announces the through lane. Beside it the perfumer
keeps a closed ground floor and opens the blending room above. Across the
lane a tea house takes deliveries at its open upper porch.

The tower should be recognizable from the street. Frame a glimpse of the
stair from the shaded passage. Give the three addresses different
silhouettes with shared warm stone, copper, indigo and saffron. The
perfumery is intimate. The tea house opens to the town.

## Local brief before cutting stock

Use the two eastern plot placements, the lower street at +2 m, the shop
at +6.2 m and tea at +6.8 m. Keep a 1.2 m by 2.1 m lower passage under
the flight. Keep a 2 m square free at its upper turn. The gallery starts
at the back of the perfume lease. Its north side needs visible enclosure,
a blocker and a handhold except for the rising bridge. A masonry return
can take over blocking. Only a change of brief retires its handhold.

Shorten the lease by 1 m without moving the arch, the tea house or the
crossing through the bourse. The stair, upper arrival and low end of the
bridge must follow. A stale low end, a column in the turn, a raised
canopy over the perfumer's light and lost edge stock must be found even
when one can still walk. A sheltered recess can be a drying yard.
Ask about the use of an unexplained recess. Impose no rule on another
quay, unopened rooms or a deliberately blank panel.

All distances are local design choices. The town owns the routes and the
leases own their depths. The six-metre plot comes from Via. Edit the
lease in world.toml. The independent stock builders receive the derived
bearings. Review drawings and Godot measurements are disposable.

## Walk the change

Follow [Play](README.md#play) through the first trusted preparation in an
empty copy. Use `libvia==1.0.0a3`, Python 3.12 and Godot 4.7.
From the copy, draw the proposal over the unmodified port before building it.

```sh
out=$(mktemp -d)
py="$PWD/.venv/bin/python"
town="game/builds/$(cat game/builds/current.txt)"
"$py" -IB passage_plan.py "$town" "$out/long.html"
"$py" -IB passage_plan.py "$town" "$out/short.html" --depth 9000
"$py" -IB prepare.py --change saffron --review-dir "$out/inspection"
godot --path game
```

Walk east along Spice Row to E 61 m, N 16 m. Pass under the cupola and
through the stair. Turn west to the foot at E 54 m. Upstairs, turn right
into the workshop or left onto the rising bridge. Look down through the
porch to the diagonal fork below. Return via the same stair. On the
street the west crossing remains open at E 51 m.

The [site plan](PLAN.md) and [plots](steps/plots.py) precede this change.
The [build step](steps/dress.py) selects the recipe only when requested.
[One layout function](steps/saffron.py) takes the actual placements and a
lease depth from [world.toml](world.toml). The public deck is 4.5 m deep.
The shop rear, axis of the 23-step flight and southern bridge seat move
from N 26, 28.25 and 30.5 to 25, 27.25 and 29.5 m. The porch stays at
N 35 m. The crossing still climbs 600 mm over its longer run.
A drawing has no write path into a build.

## Verify a district

Run this comparison in the disposable copy. It selects several valid
worlds, rechecks the first passage and ends on the original port.

```sh
"$py" -IB -m unittest discover
"$py" -IB verify_passage.py --trust --display --out "$out/district"
```

Open `district/base/plan.html` beside `short.html`. Compare the same
`finished/street.png` and `finished/arch.png` under `base` and `saffron`.
In `saffron`, compare `plain/atelier.png` with `finished/atelier.png`.
Plain hides the kit's finish members. Geometry can still obscure a joint.
Change [the camera list](passage_eyes.json) for another sight line.
Use [the focused views](../README.md#follow-one-question) to place marks
beside clean pictures. Omit `--display` to skip pictures and display
readback. Headless measurements and walks still run.

| Edit | Look for |
|---|---|
| courtyard, stranded | Shorten the lease. A frozen bridge misses its seat by 1 m. The tea walk loses ground. |
| queue | A post occupies the turn even though the route goes around it. |
| nick, void | A 1 mm interruption is too narrow for the probe. Removing the whole north side allows passage. Check the corner returns. |
| brick, handoff | The parapet blocks passage in both. Only the second retires the eastern grip. |
| canopy, panel | A vendor raises a roof in front of the light. Compare the blank panel exception at the same height. |
| recess | Removing the drying use leaves a question for the perfumer. |

To test a single rejection, first select `saffron`, then try
`prepare.py --change stranded`. Expect a nonzero exit. Inspect the
reported `review.json`. The previous selection remains playable.
Use `--change courtyard` to repair or run without a change to undo.

[Inspection](passage.py) reads the bound members in the district and
the existing market bands. It compares the reserved square and lane with
triangle surfaces, the landing with top faces, the slope with paired end
corners and the named perimeter with axial blocks. A solid entirely
surrounding a volume can escape the surface test. Terrain, arbitrary
solids, free-form rails, grip ergonomics, distant occlusion and other
unselected edges have no such verdict. Missing required inputs block
selection. An explicit exception or a question has its own entry.

[The trial](verify_passage.py) records member changes, contact sweeps and
walks separately. Routes start once and use the game controller. A sweep
isolates blocking at two stations. No walk proves the entire square.
The unmodified town, [Clock Market](SPATIAL.md) and the original hands-on
kit workflow remain available without the passage.
