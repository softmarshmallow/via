# V4 · One finish, three placements

**Two ordinary ways to assign finishes gave identical pictures.** In
this Godot loader three asset names still made three texture resources
when all three pointed to the same file. Reusing one asset name where
the results matched let the loader share them.

![Godot inspection of two selected pads and an ordinary copy](placements.webp)

## What changed in the game

A is a named instance. B is the output `row#middle` of a Python generate
step. Its position comes from a start and a pitch. Both have a cover.
C is an ordinary copy of the starting GLB. It keeps its baked finish
regardless of shelter. Only A and B participate in preparation.

| Edit from the preceding state | Changed texture pixels | Changed screen pixels on edited pad | Resources with three names / shared when equal |
|---|---:|---:|---:|
| Start | 0 | 0 | 3 / 1 |
| Slide A’s cover 520 mm east | 280,288 | 57,991 | 3 / 2 |
| Raise its gap from 2.5 to 3.75 m | 57,114 | 12,296 | 3 / 2 |
| Remove only A’s spill | 31,156 | 6,510 | 3 / 2 |
| Undo A to start | 316,136 | 65,637 | 3 / 1 |
| Slide B’s cover 520 mm east | 280,288 | 57,981 | 3 / 2 |
| Undo B to start | 280,288 | 57,981 | 3 / 1 |

Every other pad stayed unchanged. Texture counts compare 768 × 480
RGB values before lighting. Screen counts use the [A7 convention](../../../../appearance/delivery.md#three-routes-in-the-same-player)
of more than four levels in any 8-bit RGB channel in each 400 × 288
region. Across seven states both routes had byte-identical decoded
frames. Both undos restored the original build IDs, GLBs and frames for
each route. Every loaded pad image matched its intended source, including
all 25,448 protected compass pixels. Resource counts measure distinct
Godot texture handles on the pads. GPU memory and frame time were unmeasured.

## Where the work went

1. [The study](pads.py) writes one small source world per state,
   checks the pack, builds with Via, checks the result and reads the
   actual instance columns and asset bounds. The drawing identifies
   two pad and cover pairs. Both are axis-aligned with full-depth,
   960 mm wide covers, initially centred 390 mm west of each pad.
   Gaps round to mm. The [A6 directions](../../../../appearance/authoring.md#a6--two-platforms-under-different-covers)
   determine visibility. A separate three-strip stencil checks both
   masks. This new artwork uses seed 155 and a fixed protected compass.
   The spill is a separate input. Removing it kept the source build ID.
2. With **fixed names**, bind the selected pads to distinct asset
   names once. Change only the matching pack file reference or its
   content. With **sharing**, the project script compares whole GLBs.
   The fixed placement and generator parameter both select the starting
   asset when identical. Only one different result exists at a time.
   Both routes reference the same number of distinct files, 376,312
   bytes at the start and 755,016 after the slide in each pack.
   Both required the pairings, mapping, old spill choices and a way to
   select the generated asset. No per-edit hand repair occurred.
   Without the script the maker can keep the two fixed names or switch
   one assignment at each split and each return to sharing.
3. Rebuild from the same drawing with those bindings. Compare instance
   names, placement, facing, scale, tint, asset facts, source model
   geometry including UVs, intended file bytes and selection.
   The [unmodified loader](../../../../../engines/godot/addons/via_loader/loader.gd)
   loads each candidate. [Inspection](inspect.gd) reads names, origins,
   mesh counts and decoded textures. A fixed orthographic camera is
   below the covers looking down, with a directional light and shadows
   disabled. No manual texture substitution takes place in Godot.
4. **Remove reassignment.** Loading the slide's checked source alone
   gave the original frame, missing all 57,991 changed pixels on A.
   **Remove the pairing.** The local check refuses A and still resolves
   B. **Lower the replacement by 20 mm** using its pack sink. Via
   accepted the candidate. The study caught the changed placement and
   2,520 mm gap and excluded it from the viewing list. These refusals
   exercise the study's checks. No production exporter performed a hold.

The generator accepts an asset choice. Arbitrary generators, two
simultaneously changed finishes, irregular roofs, large scenes and
streaming remain open. Equal GLBs alone cannot establish that
different gameplay or collision identities may be merged. Each pad
keeps its own editing decisions.

## Replay and limits

[Runs and timings](runs.json) · [Loaded results](comparison.json) ·
[Image and binding checks](check.py)

Use a local Via release binary, the SDK virtual environment, Python
with NumPy and Pillow, and Godot 4.7.2. Read the small generated step
in `pads.py` first. The script creates a fresh folder, trust profile
and store under `target/a8-world`. From the Via root on macOS run

```sh
python3 -B docs/reports/appearance/a8/world/pads.py
trial="$PWD/target/a8-world/$(cat target/a8-world/latest.txt)"
HOME="$trial/home" godot --path "$trial/view" --audio-driver Dummy \
  --rendering-method gl_compatibility --log-file "$trial/log.txt" \
  --script inspect.gd -- "$trial"
python3 -B docs/reports/appearance/a8/world/check.py
```

The recorded run used Apple M4 Pro and Godot Compatibility. The
seven source builds, fourteen candidates and one drift control took
2.34 seconds together before loading Godot. The 15 loads include one
unchanged-assignment control. A fresh displayed run reproduced all
15 screen hashes. Renderer and timing observations are local.
