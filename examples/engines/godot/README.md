# Alder Crossing

Walk from a riverside workshop to a grove overlook and back. Move the crossing eight metres
north, extend the workshop by one bay and reload without losing a local lamp edit.

## Start from a copy

Copy this entire directory outside Via. Use Godot **4.7.2 stable** and Python 3.12. Run the
following in the copy with `godot` on PATH, or set `GODOT` to its executable. This example
uses the Compatibility renderer. The commands below use a POSIX shell.

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python --only-binary :all: 'libvia==1.0.0a2'
. .venv/bin/activate
python -IB -c 'import via; print(via.runtime_path() / "lib")'
```

Review the two commands in [world.toml](world.toml) and the installed code in `ways/`
and `map/` under the printed location. The crossing lint runs as a worker and the player
map runs as an export step. For this reviewed copy, run

```sh
python -IB prepare.py --trust
"${GODOT:-godot}" --path game
```

The trust grant applies to the declared steps in this copy's `.via/profile`. Use
`--trust` again only after reviewing changes to their code. The first setup copies the
installed reader into `game/addons/via_loader`. Save local changes before switching to
a different reader. Setup refuses to overwrite an edited reader. The four
`place.keep_out` warnings locate a lamp, two signs and a bracket placed deliberately in tree-free
space. The automated walk checks actual clearance along the centre of the lanes.

To play from the editor, open `game/project.godot` and press **F5**. Walk with **WASD**,
hold **Shift** to run, look with the mouse or turn with the left and right arrows. **M**
toggles the full map. **Esc** releases the mouse and a click captures it. Head east across
the water and follow the sign up the slope. At the overlook, turn right at **Return path**
and follow the southern lane around two bends. It meets the east end of the bridge.
Cross back to the workshop lamp. The rotating map shows the fork. Use **M** for the
labels and a north-up view. For the shorter return, turn around and take the direct lane.

## Edit and return

While playing, run `python -IB prepare.py --change move`, then press **R** in the game.
The crossing now runs from (54, 36) to (74, 36) in metres. Both eastern lanes name its
east end, so both follow the edit. The two southern bends stay at northing 15 m.
Two runs of railing modules stand on its own surface automatically. The lamp follows the
west lane. The workshop front grows from 9 to 12 m at a 3 m pitch, so the new bay is
`bays#r3`. Earlier bays retain their IDs and transforms. Run `python -IB prepare.py`
and press **R** again to return to the original crossing at northing 28 m.

Change `brightness["lantern"]` on the root of [main.tscn](game/main.tscn) and save it.
The bound [lamp](game/lamp.gd) looks up its placement ID each time a chunk enters the
scene. The build supplies its pose. The game owns the script, per-instance values, shape of
the player, sign and controls. This tests live replacement and streamed reinstantiation.
The example does not save a generated Godot scene over an authored one.

A build goes to a fresh directory. Setup checks it and loads the entire world, bindings and
map in a headless Godot process. Only then does it atomically update
`game/worlds/current.txt`. The game reads that ID on reload and keeps unchanged loaded
chunks by digest. A rejected build leaves the previous ID selected. Fix the reported input
and rerun setup. Invalid live scene bindings leave the old world attached. Old builds stay
in `game/worlds/` for comparison. These generated files, the loader copy and the local
profile can all be recreated from the source and the reviewed wheel.

## Run the checks

The following commands create fresh copies. Supply new output directories outside this
folder to retain builds and views. The test grants trust to the same two steps in its private
profile. Use the stock example for these checks.

```sh
python -IB test_play.py
python -IB test_play.py --display --out ../alder-views
python -IB test_play.py --scale --out ../alder-scale
python -IB pace.py ../alder-scale/play/game ../alder-paced
```

- The bounded check walks both routes before the edit, after the edit and after undo.
  It checks the character's ground support, deck contacts in both directions, collisions,
  sign visibility, lamp binding on revisit, map vectors, labels and tree clearance.
  A failed compilation, a valid build missing the spawn and a failed binding must each
  leave the previous world playable. The expected `doc.syntax` error and `FAIL blocked by bracket`
  belong to deliberate negative cases. Require a final `PASS Alder Crossing`.
- A display run captures the approach, bridge, entrance, look back, return sign and full map
  in all three states. It compares restored PNGs to the originals in the same run. The sign
  check uses the arriving player's camera before capturing the fixed view at the marker.
  This fast replay advances six physics steps per display frame with `--fixed-fps 10`.
- The larger change extends the world to 256 by 128 m at seed 443. It retains the
  420 m direct walk and adds a 431.38 m loop. Reserving the southern lane removes 111
  trees and the return sign adds one placement. The `longer` change adds one bay
  (1,636 to 1,637 placements). Compare the build times, placement counts and whole
  and streamed `ROUTE` lines. For this scale test each stop must occur at the
  same movement tick and within 1 mm in 3D. Use `stops` (metres and tick).
  The displayed `path` rounds to centimetres and can differ across a rounding
  boundary. Headless frames do not measure GPU work.

### Measure displayed traversal

Run `pace.py` after the scale check. Keep the window visible. The check rejects a trial
if any complete interval lacks exactly one draw. It starts a fresh displayed process per route and
mode, with normal engine timing and asynchronous streaming for the streamed walk.
Use `--route direct` or `--route loop` to select a pair. For a separate control, add
`--accelerated` and use a new output directory. This forces the fast replay timing
and waits for the streaming worker on the next physics tick.

`summary.json` records the commands, route stops, scene setup time and nearest-rank
p95, p99, maximum and counts above 33,333 µs. The count retains the existing diagnostic
threshold. It sets no frame-rate target. Each raw JSON file records full wall-clock
intervals between process signals. First stand at the workshop for at least two seconds
and 30 samples, then walk, undo the bay and redo it. Each reload has its own 45 intervals
and a synchronous work timer. The trace records the current leg, position in plan metres,
physics ticks, movement time, window focus and draws. Streamed samples include load,
unload and guard stall counts plus the time spent in stream updates on the main thread.
The interval between pre-draw and post-draw signals includes renderer waits. It cannot
identify GPU execution time or the precise cause of a long frame.

Read the large edit at three levels. The manifest's chunk digests identify changed
outputs. Each trial starts a separate store, warms it with the large base and then
applies the extra bay for the first time. The compiler's
`game/worlds/bay-edit.run.json` reports work on the warm edit.
The test matches field windows to chunk post ranges and counts each execution status,
including field nodes in chunks whose digests stayed the same. Several fields and views
can share one chunk. Global work such as `memo_ms` cannot be attributed to individual
chunks from this report. Finally, after timing the walks, the test fills the loader
cache, undoes and reapplies the bay edit and compares the loader's actual rebuilt chunk
list with the changed digests. A chunk unloaded on the walk never counts as a rebuild
in this comparison.

For the small obstruction case use the original world and run

```sh
"${GODOT:-godot}" --headless --path game --fixed-fps 60 -- --walk --obstruction
"${GODOT:-godot}" --headless --path game --fixed-fps 60 -- --walk --visual-only
"${GODOT:-godot}" --headless --path game --fixed-fps 60 -- --walk
```

The first walk stops at the side bracket. Its arm extends over the route at 1.3 m above
the deck. The second walk succeeds through the same visual intrusion with the collider
disabled. The third uses the shorter arm. The installed wheel with
`via.library("review.geometry")` also supports `python -IB review_bridge.py` to check the
final triangles, collider and support in both directions. At the obstruction the
report names the bracket 9,800 mm along each walk, 500 mm short of headroom.
It also checks the reserved space on the deck, samples the ground below and
traces two rays from the bridge bookmark. The short arm clears both rays.

## Review the workshop sills

The playable scene carries [finish.gd](game/finish.gd), so it still runs
with the pinned release and offline. The installed wheel with
`review.surfaces` and `masonry.boundary` adds the authoring checks. In
a prepared copy, choose new output folders and run

```sh
python -IB review_surfaces.py --out ../sill-check --display
python -IB test_play.py --surfaces --display --out ../walk-and-sills
python -IB measure_surfaces.py --modules 3072
```

Omit `--display` for headless checks. The first command measures the
selected workshop. The second also moves the bridge, adds a bay and
undoes the change in a clean copy. The third builds a separate array of
abutting three-step assemblies in alternating orientations. It checks
known duplicates and 250 µm offsets, streams counts and reports wall
time and whole-process peak memory where available.

Each shelf top measures 1.25 m × 0.5 m. Three coloured slabs form a
stepped profile. A fourth key shares the shelf material and draw
surface. The broken variant draws all four on top of an intact shelf at
the same height. Each bay then has 13 intersecting triangle pairs
(two within one surface) and 296875 mm² of double coverage. That sum
works here because the covers have disjoint interiors. In general,
pair areas can count a patch more than once.

In [review_surfaces.py](review_surfaces.py), `design()` assigns those
patches permanently to the inlays. They share one opaque draw state,
plane and winding. `partition` generates just the remaining shelf finish
and the four inlays. The apron, support and collision stay independent.
After editing the pattern, run `python -IB review_surfaces.py --bake`
and review the change to `game/finish.gd`. Keep runtime-switchable
covers and independent imported geometry out of this rule.

[The collector](game/review_surfaces.gd) reads each bound sill's actual
mesh surface arrays, reverses clockwise fronts and applies the instance
transform. One tick is 15625 µm. These vertices and camera positions
are exactly representable. It refuses an off-grid coordinate and the
host checks the authored positions. Using `get_faces()` on the board
lost about 50 µm at one corner in Godot 4.7.2.

Inspect `faces.json`, `findings.json` and the straight and oblique PNGs.
Only the sills are in the overlap query. A temporary board in the
screened view blocks the straight ray to one crown patch while the
oblique ray clears it. The test moves the crown 125 mm, restores it
and checks identical geometry and, when displayed, identical restored
images. Static evidence cannot establish temporal flicker.

## Change the installation

Use a fresh environment for each wheel, including wheels with the same version. Select the
desired interpreter at setup. The world, script and test commands stay the same. For
example, with the development wheel tool and prepared environments from Via's distribution
guide, set `dev` to the tool's absolute path, `py` to a Python 3.12 executable and `work`
to the parent of the two environments. From this copy run

```sh
for env in public local public; do
  "$py" "$dev" run "$work/$env" -- python -IB test_play.py
done
```

The development launcher checks the selected payload and supplies `VIA_DEV_STORE`
to its child. For same-version cache isolation, `prepare.py` passes that path as
`--store` on the CLI or `store=` to `via.host.build`. Neither build interface selects
the variable automatically. Without an explicit path the CLI uses `.via/store` beside
the world. The older 1.0.0a1 wheel uses `python -IB -m via`
for build and check, then reads the manifest and diagnostics. With `via.host` available,
one `host.build` call replaces the two caller-managed subprocesses and both JSON reads.
Trust and validation still belong to the same compiler. Both paths locate the loader with
`via.runtime_path()`. The sample uses no private SDK imports or source path injection.

## Export and walk offline on macOS

Install the Godot 4.7.2 macOS export template. Run from a prepared copy and choose a
new destination outside it. To also deny the exported game access to a source checkout,
append `--source "$checkout"` with its absolute path.

```sh
python -IB prepare.py
python -IB export_macos.py ../alder-offline --display
```

The preset exports the scenes and scripts. The helper adds the checked build as raw
files under `Alder.app/Contents/Resources/worlds`, so the reader can open the original
deck GLB and arrays. It verifies the relocated build, scans the bundle for local paths
and source files, then runs the exported executable in an empty working folder with
`sandbox-exec` denying network access, source reads, the build environment and child
programs. It walks the loop and direct route in separate launches. Omit `--display`
to run both walks headlessly. This is a local macOS
test with no publication, signing or notarization step. Other export targets are untested.

All game assets are original primitives. The world, scenes, scripts and Via loader use
the MIT license in [LICENSE](LICENSE). They require no downloaded models or textures.
