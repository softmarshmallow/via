# 11 · Same name, different timber

The original and replacement share the name `door_rail`, dimensions of
252 × 42 × 18 mm and **byte-identical glTF files**, including the UVs.
The maker chose red over ash for the new blank, kept a bare 7 mm strip
and asked for just the long scratch. No location was supplied.

![The original walnut, an incomplete ash preview, a distant-only omission, a scratch moved 128 mm and deliberate removal](comparison.png)

Blender 5.3 rendered the four delivered models under the same lights.
The flat second row is the exact labelled preview. No close model was
exported for that request. The [distant-only report](far-only.json)
shows why its model can travel while the whole request stays incomplete.

| Request | Current rail files | What the maker sees |
|---|---|---|
| Original walnut | Both copies, pack and checked scene | Left scratch, central chip and short right scratch |
| First ash export | None | Missing location, no earlier revision |
| Replace, then retry | None on either attempt | The earlier walnut files remain intact and identifiable |
| Allow this missing stroke on the distant copy | Distant model and its four images | The close copy, pack and scene stay held |
| Same permission, two possible locations | None | The preview identifies the ambiguity |
| Move the stroke 128 mm to the right | Both copies, pack and checked scene | Only the requested stroke moves |
| Supply a registered mask | Both copies, pack and checked scene | Identical to the move at both resolutions |
| Remove the stroke explicitly | Both copies, pack and checked scene | Same distant pixels as the permitted omission |

The independent brass badge finished on **9/9** requests. The five
incomplete previews live outside the export directories. A missing
location and a deliberate removal can look identical. Only the maker
can say which happened.

## What the checks read

The [independent reader](check.py) follows the six face bindings,
compares all **889,056** front pixels in nine models and checks the
four scene manifests. The moved stroke covers 1,141 pixels at 1,008 × 168
and 281 at 504 × 84 with nearest sampling. [Measurements](measurements.json)
include both counts. The two tiny reference probes alone would miss the
original stroke, which spans source columns 36–236.

The [installed example tests](../../../../examples/appearance/rail/test_recovery.py)
exercise [six vectors](../../../appearance/plan.md#replace-unrelated-timber).
The separate 1 mm repair selects (25.5, 20.5) and clears (10.5, 20.5)
at both resolutions. The [SDK test](../../../../sdk/python/tests/test_appearance.py)
checks the six permission variants. Only the exact grant passes.
The example also deletes the bound front image from a staged distant
model. Via rejects that delivery even with permission. The badge continues.

## Reproduce

From the checkout with a [local development wheel](../../../distribution.md#local-wheel-development)
containing `appearance.recovery` and Pillow installed, use a fresh directory.
This run used Python 3.12.12 and Pillow 13.0.0.

```sh
python -IB -m unittest discover -s examples/appearance/rail
python -B examples/appearance/rail/replace_rail.py target/rail-11 --demo
python -B docs/reports/appearance/11/check.py target/rail-11
blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python docs/reports/appearance/11/render.py -- target/rail-11 target/rail-11-views
```

For a single request see [Replace the timber](../../../../examples/appearance/rail/README.md#replace-the-timber).
This milestone only selects into fresh directories. Detecting stale or
mixed revisions of an existing pair and keeping readers safe through
interruption remain [12 and 13](../../../appearance/roadmap.md#painted-wood-and-recovery).
