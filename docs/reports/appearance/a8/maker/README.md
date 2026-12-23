# V1 · Luggage tag 07

**Fixed UVs kept every surviving mark.** A saved mask helped when two
materials shared a colour. An independent coding agent drew this tag from
the written recipe. Human adoption and artist time remain untested.

![Two equivalent mappings on the same tag before and after cutting, turning and replacing the wood](tag.webp)

## What changed

The blank measures 168 × 84 × 16 mm. +X follows the grain, +Y crosses it,
+Z points out. The drilled eye stays at (24, 0). Craft's original
[walnut PNG](../../../../../examples/craft/finishes/walnut.png) repeats every
42 mm. A scratch reveals cream #E5C996 under teal #24615C. A deeper chip
exposes wood. Both are colour masks. The end uses a separate invented ring
pattern, with no claim of continuity inside the walnut.

| Edit | Flat PNG with fixed UVs | Local stock coordinates with saved mask |
|---|---|---|
| Start | Bind a finished face and an end image. The study flattened the same art for this control. | Keep a three-value mask, two colours, a wood image and the end calculation. |
| Tint to #A03C28 | Select exact teal and replace. | Change one colour. |
| Trim +X to 150, 130, 112 mm | Select three fresh end PNGs. Reuse the face. | Sample three sections at the new lengths. |
| Turn clockwise 90° | No texture edit. | No texture edit. |
| Replace long-face wood | Select everything except red and cream. Supply a pale wood tile drawn here. | Swap the same tile. Both keep the separate end. |
| Undo | Reload original art and drawing. | Rebuild original inputs. |

**No hand repainting.** The script selected end files by length. The same
lookup works with ordinary UVs. Removing the local frame required no extra
edits here. Reusing the original end instead changed 3,351–3,402 close pixels
per trim. A fixed end still suffices when its precise pattern is irrelevant.
A separate test put a teal 2 × 2 mm patch in exposed wood. Exact-colour
retinting wrongly changed all 256 texels. A saved selection avoids this.

## Checks and replay

The small right-hand mark shrank from 2,389 to 1,063 to zero texels.
The surviving face crop stayed exact on every cut. The 42 mm grain vector
turned from +X to −Y. Both undos matched exactly. Across eight pairs, the
560 × 400 Cycles renders differed by at most one level at one pixel per
pair. The 140 × 100 downsampled views matched throughout. This measures
image differences, with no game or perceptual acceptance test.

Run `python3 -B docs/reports/appearance/a8/maker/tag.py` from the Via root on
macOS. [Inputs and checks](tag.py) call [Blender](mesh.py) and keep intermediate
files in `target/a8-maker`. [Measurements](measurements.json) record versions
and five-run medians. A flat face needed no recalculation for trims or turns.
Each fresh end took about 2 ms and the full recipe about 13 ms. The recipe
recomputed both images even when unchanged. Timings exclude I/O, rendering
and human work.
