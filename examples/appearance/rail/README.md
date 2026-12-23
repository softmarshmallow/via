# Painted wooden rail

[Make one](#make-one) · [Swap an ingredient](#replace-one-ingredient) ·
[Cut and turn](#cut-turn-and-undo) · [Edge wear and fitting history](#wear-and-fitting-history) ·
[Replace the timber](#replace-the-timber)

Make a standalone glTF and an ordinary Via pack. Start with a teal rail
over cream and walnut. Change the top colour and look inside the central
chip. Its cream rim and exposed walnut should stay where they were.

![Four rails under the same lights, from teal to red, pale ash and different damage](../../../docs/reports/appearance/09/rails.png)

## Make one

Use Python 3.11 or later with a [local development wheel](../../../docs/distribution.md#local-wheel-development)
that includes `appearance.painted_wood`. The [wheel guide](../USAGE.md)
shows how to copy the drawings and source art into a working directory.
Pillow handles PNGs for the example. From here, with that environment active,
run the following commands.

```sh
uv pip install Pillow
python rail.py build/teal
via pack check build/teal/pack.toml
python rail.py build/red --top '#973F2D'
```

Open `build/teal/rail.gltf` or `build/red/rail.gltf` in a glTF viewer.
Keep each model with `face.png`, `wood.png`, `left.png` and `end.png`.
The viewer needs neither Via nor the source drawing. Use `pack.toml` if
you want a Via asset named `rail`. No world or Craft drawing is required.

Use a new directory per drawing. Keep [rail.py](rail.py), [model.py](model.py)
and the [source artwork](art/) for the next edit. Each output's `drawing.json`
records the colours, mapping, versions, image names and content hashes.
It is a record of the drawing. The editable inputs stay with you.

## Replace one ingredient

```sh
python rail.py build/cream --undercoat '#F5DFBC'
python rail.py build/ash-finish --wood art/ash.png --end art/ash-end.png --left art/ash-end.png
python rail.py build/alternate-wear --shallow art/alternate-shallow.png --deep art/alternate-deep.png
python rail.py build/comparison --compare
```

Each custom command starts with the original drawing. Combine flags for
multiple changes. `--compare` writes all five successive states shown in
the [comparison](../../../docs/reports/appearance/09/README.md).

| Choice | Default | What a replacement means |
|---|---|---|
| `--top` | `#24615C` | Recolour intact paint. |
| `--undercoat` | `#E5C996` | Recolour exposed primer in scratches and chip rims. |
| `--wood` | `walnut.png` | A 168 × 168 tile. Grain runs horizontally. The tile repeats six times from the left on the front and also supplies the bare back, top and underside. |
| `--shallow` | `shallow.png` | White exposes primer wherever wood is still covered. |
| `--deep` | `deep.png` | White exposes wood even where both masks are white. This mask also holds the bare 7 mm strip. |
| `--end` | `walnut-end.png` | The 168 × 72 right cut. Changing the wood tile leaves this image alone. |
| `--left` | `walnut-end.png` | The other end has its own image choice. |

Supply **opaque 8-bit RGB PNGs** in sRGB for wood and ends. Use single
images without alpha. Prepare both masks as **8-bit greyscale PNGs**
using only 0 and 255. These are data values. Save the files top row
first. The drawing uses nearest sampling.

Supplying either mask flag declares that its pixels cover the original
252 × 42 mm face from edge to edge at 1,008 × 168 pixels. Align the
artwork first. A matching image size alone cannot establish that match.
The right-end image runs from bottom to top of the timber across the
file and from front to back down its rows. The left end reverses the
horizontal direction. Each end is a separate supplied section.

This drawing changes opaque colour. A scratch reveals a different
layer without making a dent. Recolouring keeps damage in place.

## Cut, turn and undo

Use a development wheel with `Piece` in `via.library("appearance.painted_wood")`.
The full comparison writes 18 models, including the undo states, into a new directory.

```sh
python rail.py build/edits --edits
via pack check build/edits/joined/pack.toml
```

![The saw cut, quarter turn, closed joint and undo](../../../docs/reports/appearance/10/overview.png)

For one model at a time, try these edits. All lengths on the command line
are whole millimetres in the original timber. Add `--marks` to draw three
small cream marks that make the missing strip easy to see.

```sh
python rail.py build/marked --marks
python rail.py build/gap --marks --saw 100 103
python rail.py build/upright --marks --saw 100 103 --turn
python rail.py build/closed --marks --saw 100 103 --join
```

The blank starts at X = 0. `--trim-to 210` shortens it at the right.
`--saw 100 103` removes 3 mm from the interior and keeps both pieces.
`--turn` rotates the right piece a quarter turn, or the whole rail if
there is no saw cut. `--join` aligns the pieces again and closes the gap
with the left piece fixed. The right piece still starts at 103 mm in
the original artwork. Both pieces use the supplied left and right end
images. Keep `left-face.png` and `right-face.png` beside a split model
in place of the single `face.png`.

The [edit sequence](rail.py) keeps earlier drawing inputs. Undo rebuilds
from those inputs in a fresh folder. Compare `marked` with `restored`,
`edge` with `edge-undo` and `start` with `undo`. In your own script, retain
each drawing and its unchanged source files while you need to undo.

## Wear and fitting history

```sh
python rail.py build/plain --top '#973F2D' --trim-to 210
python rail.py build/worn --top '#973F2D' --strip 3 --trim-to 210
python rail.py build/new-fitting --top '#973F2D' --fitting 80 --trim-to 210
python rail.py build/saved-seat --top '#973F2D' --fitting 80 --former-seat 211 --trim-to 210
```

`--strip 3` enables a rule before cutting. It exposes cream within 3 mm
of the current right end wherever top paint remains. The bottom stays
bare. With a saw cut, only the piece carrying the original right end
inherits this rule. With no rule, cutting adds no wear.

`--fitting 80` puts a brass plate at X = 80 mm in the original timber.
The plate follows its piece through a turn or a join. Keep the whole
plate on one surviving piece. `--former-seat 211` separately declares
a rectangular 6 × 20 mm patch centred at (211, 22) that keeps the original
teal during retinting. After the cut, only its leftmost 2 mm remain.
Moving a fitting alone leaves no patch.

Try `python rail.py build/attached --saw 100 103 --turn --fitting 130`
to turn the brass with the right piece. Replace `--turn` with `--join`
and use a fresh folder. The fitting now sits at X = 127 mm in the
assembly, still at X = 130 mm in the original timber.

[Compare the seam, wear and brass fitting](../../../docs/reports/appearance/10/README.md)
or [use the recipe directly](../../../docs/sdk-workflow.md#keep-the-original-timber-through-a-cut).

## Replace the timber

Use a development wheel with [`appearance.recovery`](../../../docs/sdk-workflow.md#review-an-uncertain-replacement)
and Pillow 10.1 or later. Run `python replace_rail.py build/study --demo`
for [all nine requests](../../../docs/reports/appearance/11/README.md).
The example uses a new directory for each request. Inspect `report.json`
for decisions and `current/` for deliverables. `preview.png` stays outside it.

To try one edit, ask to carry the long scratch from walnut to ash.
Both models are called `door_rail`. The new blank has a fresh red coat
and its own bare 7 mm strip. Only the long scratch is requested.

```sh
python replace_rail.py build/walnut --original
python replace_rail.py build/ash --earlier build/walnut/report.json
```

The second command exits 1. It cannot locate that scratch. Look at
`build/ash/preview.png`. The only current output is the independent badge.
If the omission is acceptable **on this distant copy only**, copy the
`source` digest from `build/ash/report.json` into the command below.
Keep this permission tied to that digest on subsequent attempts.

```sh
python replace_rail.py build/distant --earlier build/walnut/report.json --omit-far-for REVIEWED_SHA256
```

The overall request still exits 1. Open `build/distant/current/far/rail.gltf`.
The close copy, pack and scene remain held. Try two competing locations with
`--offset 32 --offset 128`. The missing-location permission cannot resolve them.

Choose **one** repair for the replacement. Move the original stroke
horizontally, register a full-size binary mask on the new face, or
deliberately remove the mark. The mask below comes from the demonstration.

```sh
python replace_rail.py build/moved --offset 128
python replace_rail.py build/supplied --mask build/study/registered.png
python replace_rail.py build/clean --remove
via pack check build/moved/current/pack.toml
via check build/moved/current/build
```

Each repair makes both models, the pack and the scene available.
The distant image looks the same after removal and after authorised
omission. The report preserves the difference.

## Replace an existing pair

```sh
python versions.py build/saved --original --seed rail_wear_7
python versions.py build/saved --offset 128 --seed rail_wear_7
python versions.py build/saved --show
python versions.py build/saved --original --seed rail_wear_7
```

Each command prints one complete directory. Use its pack, scene and
images together. Keep old directories for existing readers. Try
`python versions.py build/saved` with no location. The JSON error names
the missing stroke, held pair and earlier revision. Check `--show` again.
The [interruption checks](../../../docs/reports/appearance/19/README.md#1213--replace-the-whole-group)
also cover a reader spanning the switch.

[Original artwork](ASSETS.md) · [Recipe from Python](../../../docs/sdk-workflow.md#paint-a-wooden-face) · [Worked edits](../../../docs/appearance/painted-rail.md)
