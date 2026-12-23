# Sol 35 · bayonet rangefinder

![Brass and dark green rangefinder with a sun badge, milled dials, blue lens and red release](previews/camera.webp)

Fit a compact lens, turn it past the release and exchange it for a
telephoto. A lens can fit perfectly when locked and still be impossible
to install. Try raising the release to see why.

## Build the camera

Follow the [Craft setup](README.md#make-one) in this directory.

```sh
blender -b --factory-startup --python-exit-code 1 -P camera.py -- build/camera
via pack check build/camera/pack.toml
via pack list build/camera/pack.toml
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- camera "$PWD/build/camera"
```

Open `build/camera/close.glb` or use `camera` from its [pack](../../spec/assets.md).
The [drawing](camera.py) starts with a 136 mm wide body around a 36 × 24 mm
film gate. +Y points up, +Z faces the subject and the origin is on the
base. The seat at (4, 32, 26) mm appears at (−4, 26, 32) mm in Via's
right, front and rise coordinates.

## Change the lens

```sh
blender -b --factory-startup --python-exit-code 1 -P camera.py -- build/wide --edit
blender -b --factory-startup --python-exit-code 1 -P camera.py -- build/long --swap
python changes.py build/camera build/wide --protect body.seat
python compare.py build/long/pack.toml seat flange tripod
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- camera-wide "$PWD/build/long"
```

- In `optics`, `--edit` widens the barrel by 8 mm. Its grip, lettering,
  baffles and front element follow. `--swap` replaces the 45 mm design
  with a red-banded 90 mm design that extends 34 mm farther forward.
  Combine both flags or omit them to restore. Only `lens.front.*` may
  change. The body and the coupling stay fixed.
- Add `--part lens` or `--part body` to export either as its own pack.
  In the locked pose, align the lens origin (`flange`) to the body's
  `seat` with the axes parallel. The [test](test_camera.py) checks the
  individual members and reconstructs the assembly from the exported
  triangles to within 0.00002 mm with NumPy.
- Try `--entry` or `--turn` for static views of the complete mechanism.
  Look at the red button beside the lens. The lever sweeps over it.

## Test the path

```sh
BLENDER=blender VIA_BIN=via python -m unittest -v test_camera
```

The test builds fresh copies, checks the packs and compares the restored
files byte for byte. To try the failures by hand, add one flag at a time
to the first build command with a fresh output folder.

| Flag | Expected result | Repair |
| --- | --- | --- |
| `--jam` | `lens.lever` crosses `body.release` at −35°. Entry, seated start and lock all clear. | Reduce the button projection from 5 to 0.65 mm. |
| `--missing` | Gap unknown at the second tab | Restore `lens.lug1` in `coupling`. |
| `--load` alone | Closed back blocks loading by design | Add `--open`. |

Each complete build reads back the [delivered faces](fit.py), in mm,
and returns the displayed pose to the locked frame. Four axial probes
require flange contact within 0.02 mm. The lugs intentionally sit behind
the tabs with a 0.45 ± 0.02 mm gap at each of three probes.

`lock_path` then starts the lens 45° clockwise as seen from the front.
Insert along −Z by 8 mm in 2 mm steps. Turn counterclockwise in 5° steps
to lock. At these 14 poses, Blender's triangle trees test the lugs and
throat against tabs, seat and shoulder, plus the lever against the
release. Keep the [ordered results](CONSTRUCTION.md#which-part-hits-first)
through the last pose so the failure can also tell you whether the
three endpoints clear the button. Checking only the final fit loses
the blocked turn. The maker
chooses the path, opposing members and allowed contact. Existing frames,
gap checks and triangle trees suffice here. A pack check alone gives no
path evidence. These samples can miss a crossing between steps, complete
containment or a conflict with a different part.

## Load the film

```sh
blender -b --factory-startup --python-exit-code 1 -P camera.py -- build/load --open --load --wind
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- camera-back "$PWD/build/load"
```

`--open` swings the back 105°. Add `--empty` to remove the cartridge or
`--load` to hold it 28 mm behind its seat. `--wind` turns the winding
lever 65° independently. The tests isolate these pose changes by member.
Only the lens has a sampled installation check.

| Copy | Parts | Triangles | Visible decisions |
| --- | ---: | ---: | --- |
| Close | 321 | 117,941 | Raised dial scales, milled grips and a faceted iris |
| Play | 202 | 50,390 | Fewer knurls and ticks, plain grip finish |
| Far | 150 | 28,865 | Keep the coupling and main profiles, omit the fine lens lettering and iris blades |

The lettering uses original strokes. At joins, the shared patch of enamel
is triangulated only once. Grip and turned metal use
the [Craft finishes](../../ASSETS.md#craft). Coloured reflections are
fixed accents under a tinted lens. The optical markings are decorative.
These are static game props. The engine owns animation, interaction and
detail switching.
