# Bellport

Walk a working port built inside an old sea gate. Follow the red stalls to
the clock, cross the tiled court and take the iron gallery to a roof above
the harbour. Find eight survey seals on foot. Then change a shop or move
a crossing and walk the result.

The [low-poly construction study](STUDY.md) follows one stone from cut
list to collision and draw member. Follow the same process for shop
ironwork, roof tiles and the port's carved arcades. All detail is authored
in this example. It needs no texture library or character assets.

[Five working frontages](ARCHITECTURE.md) adds a second construction
pass. Inspect the sign fixings, projecting parlour, pierced rose, fitted
linen stalls and salt-store bearings. Try eight reversible edits and check
the resulting member changes and final triangles.

[Down to Clock Market](SPATIAL.md) starts with a plan and section. Fit
the stair, reserve the landing, then walk it in both directions. Try a
low hanging sign, a missing corner or a stall that blocks one entrance.
Compare the same eye positions after each edit and undo.

[Saffron Passage](SAFFRON.md) connects two Spice Row leases to a tea porch
above a through lane. Shorten one lease and recheck the turn, rising bridge,
daylight and public paths.

## Play

Use Godot 4.7 with the Compatibility renderer, Python 3.12 and
`libvia==1.0.0a2`.
The checkout guide covers [making a local wheel](../../docs/distribution.md#local-wheel-development).

This directory is the entire source. To take a clean copy from a working
checkout, start here and choose an empty destination.

```sh
port=$(mktemp -d)
mkdir "$port/game"
cp .gitignore LICENSE *.md *.py *.toml passage_eyes.json rail.gltf "$port/"
cp -R steps "$port/"
cp game/*.gd game/*.gdshader game/*.tscn game/project.godot "$port/game/"
cd "$port"
```

Review the three commands in `world.toml`, the Python steps and the wheel
before granting trust. Steps run as your user. To test a development build, set
`WHEEL` to its full path. Run these commands in the example copy.

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python "${WHEEL:-libvia==1.0.0a2}"
.venv/bin/python -IB prepare.py --trust
godot --path game
```

Preparation copies the wheel's Godot reader, builds and checks a site,
then switches `game/builds/current.txt` atomically. The first build reports
`identity.no_previous`. Keep the relative locations of the pack, the rail
and the builds. Open `game/project.godot` in the editor **after** preparation
and press Play. The scene populates when it runs.

- **WASD** to walk, **Shift** to run, mouse or arrow keys to look.
  **Esc** releases the mouse. Click to recapture.
- **M** opens the chart. The red arrow is you. Gold seals record visits at
  the right elevation. Go east at the gap in the stalls. In the courtyard,
  climb north, turn west twice, then cross the iron link. Take the three
  switchback flights and walk south to the railing. Descend to the link
  and use the separate south stair to return to the market.
- **B** cycles named views without moving the player or collecting stamps.
  **Esc** returns to the walker.
- **K** hides or restores the finishing work. Compare the gate, shop walk,
  balance and roof without moving the camera. Colliders stay put.
- **I** shows the first kit triangle and its applied colour under the
  crosshair, plus the first solid hit within 12 m. Try the scales under
  the pale awning east of the market. The brass stem has no collider.
  The kit ray ignores terrain, signs, water and separately loaded spans.
- **R** reloads the selected build and starts a fresh survey. Falling into
  the water returns the walker to customs.

## Try an edit

In a second terminal in the example folder run one command, then press
**R** in the game. Each change starts from the authored base.

```sh
.venv/bin/python -IB prepare.py --change open
.venv/bin/python -IB prepare.py --change balcony
.venv/bin/python -IB prepare.py --change pole
.venv/bin/python -IB prepare.py --change bridge
.venv/bin/python -IB prepare.py --change fairlead
.venv/bin/python -IB prepare.py
```

Look at **passage**, **balcony**, **poles**, **timber** and **capstone** in the bookmark
cycle. The final command restores base. The first edit opens the third
west shop, the next adds a balcony above Citrus. The next two move the
turning pole and the east stair. The fifth fits a twin roller fairlead
flush into one cap on the quay. The edited cloth passage leads to a real
street. Try walking through from both sides.

Start authoring in [the site plan](PLAN.md), [plot widths](steps/plots.py)
and [frontages](steps/fronts.py). A frame places small pieces in metres
east, north and up. Each child inherits its parent's pose and qualifies its
name. Keep names when changing dimensions. The rust shutter in
[port.gd](game/port.gd) demonstrates a local material override by member
ID. Review changed Python steps and repeat `--trust` after editing code.
The [coverage ledger](COVERAGE.md) lists locations, edits, tests and limits.

## Verify

```sh
.venv/bin/python -IB test_site.py
godot --headless --path game --fixed-fps 60 --quit-after 40000 -- --walk
.venv/bin/python -IB verify.py --trust --display --out ../bellport-review
```

Choose a new output directory outside this example. The comparison runs
sequentially in a fresh temporary copy and preserves your selected build.
Omit `--display` for headless checks only. Read `summary.json`, the Via
change reports, walk logs and the matching PNGs under `base`, `structure` (K),
each edit and `undo`. See `inventory` for triangle counts by stock family. Static captures freeze water. Compare hashes on the same device.
A walk must print `PASS walk`. A timeout alone says nothing about success.
For one displayed view set `OUT` to an absolute output directory and use

```sh
godot --path game -- --views "$OUT" --shots vault,roof,terrace,map
```

Trust and the store live under `.via/`. Preparation passes `VIA_DEV_STORE`
explicitly as `store=` when set, otherwise it uses this copy's store.
Use a fresh example copy and environment for a different wheel. Verification
always uses its temporary store. Generated builds, reader and caches stay
local. No publication, checkout import or account is required.

## Provenance

The plan, buildings, boats, shaders, colours and props are original
procedural work for Via. The offset-pivot stock in `rail.gltf` is a copy of
Via's original linear-spans fixture. The included [MIT licence](LICENSE)
covers this example and that stock. Text uses Godot's fallback font at
runtime. There are no external art files, recorded media or generator services.
