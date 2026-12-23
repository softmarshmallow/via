# The props in Via's README

[Twelve props](gallery.webp) · [Crank](crank.webp) · [Rail](rail.webp)

Every frame is its own build of a drawing that ships in the wheel. Nothing is
moved, stretched or painted afterwards. Godot photographs the exported glTF
from one fixed camera in the [Craft preview studio](../../../examples/craft/viewer/capture.gd).

| Picture | Drawing | What changes |
|---|---|---|
| `gallery.webp` | Twelve of the [24 Craft previews](../../../examples/README.md#author-a-standalone-prop) | Nothing. The existing pictures share one sheet. |
| `crank.webp` | [Hand mill](../../../examples/craft/README.md) | The arm grows from 104 to 149 mm in steps of 3 mm. The barrel grip replaces the pear, then the edits are undone. |
| `rail.webp` | [Painted rail](../../../examples/appearance/rail/README.md) | The upper rail is the original. The lower one is trimmed from 252 to 168 mm in steps of 6 mm, painted red and changed to ash. Undoing the cut brings back its last scratch. |

The two stills replace the animations for readers who ask for less motion.

To rebuild all five, use a Python environment with the `libvia` wheel and
Pillow. Put Godot 4.7 and `img2webp` on PATH. Godot needs a display. From
the checkout, choose a new output folder.

```sh
python docs/reports/props/make.py build/props
```
