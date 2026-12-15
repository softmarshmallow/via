# A descent into Clock Market

## Before construction

Design an itinerary from the gallery to the roof and back down to the stalls.
Keep the upper house, court gallery and public return connected. Give the
two returning flights a common landing. The court owns its floor. A dyer
owns a hanging plaque. Moving the plaque may break a promise that the dyer
never mentions. Test the arrival and departure as well as the straight runs.

This is an optional design exercise for this port. Once chosen, a declared
use is checked even when a prop has no collision. A service passage for one
porter needs 1.0 m here. A public run reserves 1.6 m. Both need 2.1 m
overhead. Keep the change of width explicit at the market entrance. At the
stepped house reserve the whole turn between the flights and the head wall.
A walking line cannot prove there is floor under a waiting party.

A tenant promises a front approach to the Ribbons door. The leaf is posed.
There is no simulated shop interior. Boarding the door for repairs retires
only the front approach. A fallen arch closes one lane by the north garden.
Keep its adjacent bypass. The square owns three arrivals and makes no
promise between every pair of tenants. Use the supplied dimensions as local
design choices. They carry no regulatory meaning.

Check authored constraints first, then check assembled stock, collision,
bearing and movement independently. Retain the last good site when a
required check fails. Keep visual judgement with the reviewer.

## Draw first

Use the [clean copy and installed wheel](README.md#play) with Godot 4.7
and Python 3.12. Work inside that copy. Use a fresh directory outside it.
Review the local steps, pack and Godot scripts before granting trust.

```sh
py="$PWD/.venv/bin/python"
out=$(mktemp -d)
"$py" -IB spatial_views.py "$out/design" --plan
"$py" -IB spatial_views.py "$out/deeper" --plan --change widen
"$py" -IB test_spatial.py
"$py" -IB corner.py > "$out/corner.json"
```

Open both `plan.html` files. No site is needed. Read the plan from the roof
at +18.8 m down to the market at +2 m. The unfolded section follows the
flight gates and the approaches between them. Its first and third flights
share a plan axis. Service begins at the stoop, +6.2 m. The porter strip
opens into the public square at easting 2.2 m. The gallery offers another
approach from the tile court.

Edit the named bands and walks in [steps/descent.py](steps/descent.py).
Each band gives a floor, two endpoints, clear width and height, profile and
directions in world east, north, up. Lengths in the plan are millimetres.
The kit uses metres. The flight axes stay 3 m apart. At +10.4 m the two
gates open onto one reserved rectangle 4.8 m by 2.2 m. The walking strip
remains 1.6 m. The 2.75 m flight and 2 m service stair include space for
trim and rails. Reserve a whole rectangle only where the use requires it.

The worker reads the same plan before placing stock. The court cuts five
pieces between the stair and wall. The dyer, lamplighter and street crew
can change their fittings independently. Keep hand-placed kit parts, use
the existing frames, or change a stock shape. Keep the member name when
it still has the same job. Give a new merchant its own group. A new fixture
does not need to know the name of a route to obstruct it.

## Try one edit

```sh
"$py" -IB spatial.py --trust --out "$out/start"
"$py" -IB spatial.py --change widen --out "$out/wider"
godot --headless --path game --fixed-fps 60 --quit-after 10000 -- --walk --itinerary ascent,descent,link
"$py" -IB spatial.py --out "$out/restored"
```

Then run this expected rejection on its own.

```sh
"$py" -IB spatial.py --change hang --out "$out/blocked"
```

Read `blocked/audit.json`. At the turn, find `dyer/plaque` in the visual
overlaps. Its bottom is at 11,820 mm. Subtract the 10,400 mm landing level
to get 1,420 mm, short by 680 mm. Raise `sign_mm` in the building parameters
in [world.toml](world.toml) or try `bare`. The sign has no body to stop the
player. The two questions have different answers.

The ordinary `prepare.py` flow remains available for experimenting with a
compiled site, including a closed crossing. The opt-in `spatial.py` checks
the bound candidate before replacing `game/builds/current.txt`. Rejection
leaves the old selection in place. Run it again without a change to restore
the base. Walk and display checks are separate. The review files never
feed a build.

## Replay the cases

```sh
"$py" -IB verify_spatial.py --trust --display --out "$out/port"
"$py" -IB spatial_views.py "$out/port"
```

Open `port/index.html`. Toggle the plan layers, compare fixed eye positions,
then follow a member to the audit, before and after cut lists, or walk log.
The verifier uses a disposable copy. It compares the inventory and selected
ID after every undo. The summary records PNG hashes and which views changed
or matched. Omit `--display` for static measurements and headless walks only.
For the independently built lofts, run their own `check.py` with
`--trust --display --out "$out/lofts"` using this interpreter, then add
`--bridge "$out/lofts"` to the report command.

| Place | Edit and expected evidence | Repair or control |
|---|---|---|
| Stepped house | `hang` intrudes into the turn. `hole` removes 0.36 m² of 10.56 m² and leaves the walking line. `lift` raises five pieces 320 mm. | `bare` removes the sign. `widen` makes the turn 2,600 mm deep. `impossible` asks for 3,000 mm against a fixed wall and fails before assembly. |
| Ribbons | `post` obstructs the 1,080 mm exterior apron. | `boarded` retires that approach, keeps the post and checks the street. |
| Clock Market | `crowd` moves stall1_3 from 27.45 to 25.9 m north. Test the east approach and both other entrances. | `retreat` moves it to 28 m. Only this stall may change. |
| Iron gallery | `low` puts the light 1,450 mm above the deck. | The same plan position clears at 2,340 mm. |
| Garden | `spill` obstructs the bypass even though a detour works. `reopen` promises the collapsed lane again without changing the stones. | The base terminates only the arch and keeps the bypass. |

At Linen Court compare 3,600 mm pier pitch, 2,710 mm between the inner
shoe faces after rounding, and a 2,460 mm reserved strip. See
`base/shoes.json`. The centred strip clears at 2,710 mm. At 2,712 mm each
side intrudes by one millimetre. This limit applies to this bay and axis.

## Read the limits

- **Use** comes from the plan. An explicit end withdraws one promise.
  The selected walks include longer links between measured bands. A route
  around an obstruction proves only that other route.
- **Geometry** uses the installed review library. Check the first hit in
  both directions and all parts crossing the volume. The plan and section
  draw projected bounds. Read `overlaps` and the hit records for triangle
  results. Touching the boundary alone is allowed.
- **Support** on these flat floors uses the union of named rectangular
  tops after verifying their triangles. Ground uses the flat height patch.
  Visual stair tops are checked at 24 tread stations. Collision uses the
  sloping proxy. `line_tested: false` on a stepped visual run means there
  is no continuous visual ramp. Entry and departure test the direction
  of the planned crossing at each gate.
- **Runtime** uses the port's actual controller. A walk places the player
  once at the start of each route. Rendered bookmarks are separate, with
  the base eye 1.62 m above the reference floor.
- **Review** remains necessary for the character of the space, visibility,
  draw order and flicker. Keep [surface review](ARCHITECTURE.md) independent.
  Headless transforms precede upload. Display checks read back the instances.
  Both use kit faces and box colliders near the bands, rounded to mm. Text,
  linear spans, arbitrary support meshes, structural stability, full camera
  motion and unmeasured stretches are outside this check. Collapsed faces
  are flagged as unverified. A missing or unproved required floor cannot
  pass on a clear line alone.

The small `corner.py` control uses two walking half-widths, 300 and 900 mm,
both ways. An outside panel misses both lines but enters the reservation.
Removing a quarter of the floor leaves 75% sampled bearing at 100 and 50 mm
pitch. Only the test slabs are declared roots. The port's floor test uses
its own eligible tops.

## Remove the recipe

Review [spatial_cost.py](spatial_cost.py) before trusting the modified
copies. It writes ordinary stock rows in one temporary copy, removes
`landing` there and repeats the same changes in both copies.

```sh
"$py" -IB spatial_cost.py --trust --display --out "$out/direct-first"
"$py" -IB spatial_cost.py --trust --display --reverse --out "$out/recipe-first"
```

Compare `direct/timing.json` and `recipe/timing.json`. Fourteen changes
include a deeper replacement lamp and a new stall. Both arms must deliver
the same members, sampled scene and verdicts. Widening by hand revises the
design and five cuts. The local function derives all five from one edit.
The other thirteen changes cost the same number of assignments. Timing
includes numeric review and restoration. Cache order, human repair and
visual judgement limit what machine seconds can tell us.

## Read the street as a group

An opening can mark a cross street, a service yard or a missing building.
To test the difference, make two disposable copies. In `steps/plots.py`,
advance `edge` by 2 m just before computing `centre` in the spice row, at
index 2 in one copy and 3 in the other. Give the previous lot a right end
and the next a left end. Review and trust each changed worker afresh.
Walk east at northing 13.65 m. Look north through each opening and back
from the court. Both rows have 33 m of shops in 35 m. One opening centres
on Linen Court at x = 51 m. The other faces a stall at x = 59 m.
Decide which destination the opening should suggest. Neither a frontage
ratio nor a successful walk answers that question.

## Choose the inner finish

At the middle return the two inner rails end at their posts. Keeping
the stops inset leaves space for the turn. To continue the visible line
across the 430 mm east and 262.5 mm upward offset, try these changes
after the initial build above.

```sh
"$py" -IB spatial.py --change sweep --out "$out/sweep"
godot --headless --path game --fixed-fps 60 --quit-after 10000 -- --walk --itinerary ascent,descent,link
"$py" -IB spatial.py --change deep_return --out "$out/deep"
"$py" -IB spatial.py --change newel --out "$out/newel"
"$py" -IB spatial.py --out "$out/again"
```

[The flight kit](steps/kit.py) returns both top seats in world metres.
[The court](steps/descent.py) selects the inner pair across the turned
frame. The sweep is a single inclined cap. The oak newel takes two
short arms with deliberate ends. Neither adds a stop or changes the
outer posts. Inspect the joint from both flights with the trim visible.
The cap overlaps the end stock. This is a finish trial, with no guarantee
of a flush joint, physical support for the newel or a graspable surface.

[The hillside exchange](../exchange/README.md) checks a different promise.
Its gallery can lose all its edge stock while still owing protection.
