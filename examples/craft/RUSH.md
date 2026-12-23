# Rush woven carrier

![Pale reeds pass alternately inside and outside upright stakes beneath a wrapped bow](previews/rush.webp)

Follow [the drawing](rush.py) from `mould` to `weave` and `handle`.
Each course follows a different oval. The section sweeps along a guide,
alternating sides at 32 uprights. Three teal courses mark the pattern.
The handle ends enter two sockets at a fixed height of 97 mm.

## Build and inspect

Use the [Craft setup](README.md#make-one) in `examples/craft`.

```sh
blender -b --factory-startup --python-exit-code 1 -P rush.py -- build/rush
via pack check build/rush/pack.toml
via pack list build/rush/pack.toml
python compare.py build/rush/pack.toml foot east west grip
```

Open `build/rush/close.glb` directly or reference `rush` in the generated
pack. The origin is on the foot. East and west label drawing X. Under
Via's default axes, drawing +X becomes negative asset right.

## Raise the bow, then taper the body

```sh
blender -b --factory-startup --python-exit-code 1 -P rush.py -- build/high --lift 133
blender -b --factory-startup --python-exit-code 1 -P rush.py -- build/narrow --lift 133 --narrow
via pack check build/narrow/pack.toml
python compare.py build/narrow/pack.toml foot east west grip
python changes.py build/rush build/high --protect base
python changes.py build/high build/narrow --protect bow
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- rush "$PWD/build/rush" rush "$PWD/build/high" rush "$PWD/build/narrow"
BLENDER=blender python -m unittest -v test_gallery.Gallery.test_rush
```

Compare the three `close.webp` images. The first edit raises the bow
from 103 to 133 mm above the sockets. The grip moves from 200 to 230 mm
above the foot. The second pulls the foot inward 22 mm on each side.
It redraws the stakes and courses while keeping the top hoop, handle
and fittings fixed. Omit both flags to restore the original. The test
checks both edits and compares restored bytes.

| Copy | Course steps | Grip ties | Triangles |
| --- | ---: | --- | ---: |
| close | 128 | 17 swept cords | 48,472 |
| play | 64 | stripe drawing | 15,400 |
| far | 32 | stripe drawing | 7,480 |

At every level the course step count is a multiple of 32. Rounding to
56 steps for the middle copy would skip turns at uprights. The local
check uses the exported triangles at 256 radial crossings on eight
interior courses, rays through the hand opening and two-sided samples
at both sockets. These checks leave the rest of the weave, moving
joints and strength unverified. Switch distances belong to the engine.

The [short grip fixture](README.md#a-copy-with-the-right-plan-and-the-wrong-height)
tests mount evidence separately. It is independent of this drawing.

[All drawings and preview instructions](README.md#reproduce-the-gallery)
