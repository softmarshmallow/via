# Caverns

Two caverns share a bare ridge and the same named approach. The chamber has a
low entrance, widening vault, open skylight and raised landing. The cleft is
open overhead, with an elevated shelf on each side. Part of the lower route
passes below the left shelf. A ramp takes the walker up to that shelf.

## Build

Run from the repository root with the [installed commands](../../docs/install.md)
on your path. Both layouts use the same source world and need no external assets.

```sh
via-cavern examples/caverns/world.toml examples/caverns/chamber.toml --out runs/caverns/chamber
via check runs/caverns/chamber
via-cavern examples/caverns/world.toml examples/caverns/ledges.toml --out runs/caverns/ledges
via check runs/caverns/ledges
```

For a development checkout with Python 3.11 or later and `via` on your path,
replace `via-cavern` with `python3 -I tools/caverns/author.py --lib lib`.
Only the collision checks and rendered views require Godot 4.7.2.
The Godot loader can open each output directory directly.
Keep the adjacent `<build>.inputs/` beside the build for its models and generated
Via change. The adjacent `<build>.caverns.json` records the resolved mounts,
views, walking surfaces and connections in world coordinates. See [the authoring contract](../../spec/caverns.md).

Each recipe has four nonblank lines. Both use the default 4 m width and
share nine nonblank lines of host world setup. The library generates the
rock models, terrain cuts, point placements, walk surfaces and camera
poses. The host supplies the approach and terrain profile. The examples supply no meshes, cut masks or generated
sidecars as source files.

## Check a one-line edit

```sh
examples/caverns/check.sh
```

The script builds both recipes and four variants under `runs/caverns/`. It
runs the stock `via check`, queries native surface elevations and ramp
meetings, and uses the normal Godot loader for the collision checks.
Set `VIA`, `GODOT` or `PYTHON` to use specific executables. Pass an output
directory as the first argument to keep runs separate.

| Variant | Change | Evidence |
| --- | --- | --- |
| Moved chamber | Set `approach.at` to `[60, 24]` | Mouth, jambs, shelf and views move. The old cavern floor and skylight cut are gone. |
| Wide chamber | Set `width = 8` | Jamb mounts move 2 m on each side. A capsule at the original jamb clears the widened entrance and collides farther out. |
| Offset skylight | Add `skylight_offset = 1.5` | The roof and the host terrain open at the new aperture. Rays through the interior reach the exterior there. |
| Disconnected cleft | Add `ramp = false` | Both shelf elevations and their geometry remain. The same walker cannot reach the left shelf from below. |

The headless check also finds two floor elevations at the same horizontal
point below the left shelf and tries capsules of two heights against the
chamber throat and the cleft overhang. These are measured clearances and a
walking route for the example's dimensions. The generic templates supply no
navigation mesh, game-specific character tuning or guarantee of fit to an
arbitrary host terrain profile.

## Edit the view along a walk

Both rows below show the same standing stone on the same landing. The top
row uses the stock chamber. The bottom row adds one line to its recipe:

```toml
profile_edits = [{ at = 12, radius = 5, ceiling_drop = 4, right_inset = 2 }]
```

![Standing stone visibility before and after editing the chamber, walking from left to right](review/profile-comparison.jpg)

The columns are 2.0, 7.2 and 18.0 m inside the mouth, at a standing eye height
of 1.7 m. Each column keeps identical cameras, lighting and materials between
rows. The lower vault hides the stone on entry. Its base becomes visible
under the vault as the walker advances, and the full silhouette appears
farther in. The stone is part of the compiled pack with mesh collision.

```sh
examples/caverns/check_profile.sh runs/cavern-profile --render
```

Omit `--render` for the headless check. Both modes write `visibility.json`.
The checks cast rays to 21 points inside the stone and count first hits on
its mesh. The stock chamber gives 21, 21 and 21. The edited chamber gives
0, 9 and 21. A 1.8 m walking capsule follows the same route through both.
Graphical mode additionally produces `profile-comparison.png`.

## Review the geometry

The matte views use the tested Godot build, including terrain and imported
models. To compare variants at matching scale and angle, run the renderer
with identical last arguments on the two builds. It takes a display.

```sh
godot --path engines/godot --log-file runs/caverns/render.log \
    --script "$PWD/examples/caverns/render.gd" -- \
    "$PWD/runs/caverns/chamber" "$PWD/runs/caverns/chamber-views" chamber
godot --path engines/godot --log-file runs/caverns/render.log \
    --script "$PWD/examples/caverns/render.gd" -- \
    "$PWD/runs/caverns/ledges" "$PWD/runs/caverns/ledges-views" ledges
```

Each set includes the approach, an interior view and an alternate view.
The chamber set also includes an eye-height view from inside the throat
and a fixed site view for comparing anchor placements. The optional
renderer supplies the review cameras and lighting. The approach, chamber interior and upper view make the
ceiling transition and skylight easier to compare. The two cleft interiors
show the opposed landings from the floor and from the raised shelf.

For a landmark comparison, add `pack = "starter"` at the top level in a
copy of the host world, and add `landmark = "rock_b"` to a copy of the chamber
recipe. Rebuild into a fresh directory and render with the same chamber
cameras. The library seats the stock rock on the raised landing.


### Captured views

![The low chamber on the left and the open cleft on the right](review/layouts.jpg)

The top row looks ahead from player height. The lower row steps into the
chamber and looks back across the cleft from a raised shelf. All four views
use the native builds and their shipped materials.
[Four edits at fixed cameras](review/edits.jpg) and
[adding a pack landmark](review/landmark.jpg) show the effects in isolation.
