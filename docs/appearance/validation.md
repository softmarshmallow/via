# A8 · Four comparisons behind R87

**20 December 2026 · Challenge 155 · Evidence for the ratified scope**

[Ratified scope](rfc.md#ratified-scope) · [Ledger](ledger.md) ·
[What remains](plan.md#validation-and-remaining-checks)

The best case for Via is a maker changing one decision and being able
to trust the next export. A flat image can keep an old mark perfectly.
A perfectly valid pack can also deliver the wrong mark.

| Comparison | What we actually ran | What remains unproved |
|---|---|---|
| [V1 · Painted wood](#v1--one-recipe-two-drawings) | Two separately scripted drawings, including a second coding agent working from written instructions. Blender views on the tag. | Independent human reuse, preference and labour saved. |
| [V2 · Outside material](#v2--a-studio-keeps-its-own-shader) | A separate consumer script and a Blender graph used the same three calculations at two resolutions. | Unaided artist handoff, exact boundaries from sampled images and other tools. |
| [V3 · Uncertain revision](#v3--a-valid-file-can-be-the-wrong-one) | Actual GLBs and Via pack checks. A local script rehearsed selection, diagnostics and holds. | Behaviour of a shipped exporter under interruption or concurrent reads. |
| [V4 · Placement](#v4--a-placement-changes-without-a-new-world-concept) | A hand placement, a generated placement and an ordinary copy loaded through Godot after two checked stages. | General generators, irregular roofs, large scenes and installed automation. |

These are local experiments at Via checkout `38d641573f8f`. The trial
scripts use existing tools and formats. No independent human artist
or outside studio took part.

## V1 · One recipe, two drawings

The common instruction specified millimetres, +X along the grain, +Y
across, +Z out, the [Craft walnut image](../../examples/craft/finishes/walnut.png)
at 42 mm repeat, teal #24615C over cream #E5C996, a fixed scratch, a
deeper chip and a bare cut end chosen by the maker. A cut adds no wear.

- [Luggage tag](../reports/appearance/a8/maker/README.md). Three cuts,
  a tint, a quarter turn, a wood swap and undo kept the same face and
  end inputs on both routes. Fixed UVs and a fresh image for each cut
  matched the editable recipe in all eight pairs to within one level at
  one close pixel per pair. Play-size reductions matched. The control
  used the same artwork and prepared sections, with no repaint.
- [Door rail](../reports/appearance/a8/rail/rail.webp). Read the rows as
  original, retinted and cut, then replacement wood. A flat crop from
  252 to 210 mm took a 214-pixel scratch away. The surviving crop and
  the rotated wood replacement each matched the saved layers exactly.
  Stretching the image instead changed 33,425 pixels. A fixed end
  image sufficed because this drawing required no section continuity.
  [Drawing](../reports/appearance/a8/rail/rail.py) · [Checks](../reports/appearance/a8/rail/measurements.json)

**Removal.** Ordinary fixed mapping already carried scale through the
turn. Removing a saved selection worked until exposed wood included
the same teal. A colour selection then repainted 256 wrong pixels.
Keep editable selections. Use the original blank when a new section
really depends on it. A finished image needs no mandatory solid.

## V2 · A studio keeps its own shader

[Blender material source](../reports/appearance/a8/consumer/studio.py) ·
[Node instructions and checks](../reports/appearance/a8/consumer/README.md) ·
[Input generator](../reports/appearance/a8/feed/generate.py) · [Input hashes](../reports/appearance/a8/feed/digests.json)

![A different material on two end cuts, with a protected satin area](../reports/appearance/a8/consumer/studio.webp)

The consumer discarded the producer's look. Original coordinates drove
the rings, open paths controlled gloss and distance kept the centre
satin. A numeric table and separate 16-bit data images carried the
values. The trial uses these encodings only for comparison.

| Result | What survived | Where a simpler answer or a limit matters |
|---|---|---|
| Original coordinates | At 96,000 cell centres across both densities, evaluating both ends in Blender recovered a 2.999924 mm separation for a 3 mm saw gap. Worst component error below 0.00121 mm. | A rigid frame and two cut positions suffice here. The maker supplies the interior. Full coordinate maps can be optional. |
| Directional visibility | At centres the maximum error was below 0.000008. Blocking just the middle path leaves half open. | At the exact inclusive edge, 0.25 became 0.500008 at both densities. Use the declared paths for an exact query. The rectangular stencil still works. |
| Signed boundary distance | At centres the worst error was below 0.00077 mm. | A bare 3 mm threshold let gloss intrude in 4 and 20 cells per face at 1 and 2 pixels/mm. A conservative 3.71 or 3.36 mm threshold reduced that to zero while reserving 335.73 or 168.73 mm² extra. |

The numeric consumer agreed with independent references within
7.11 × 10⁻¹⁵. The Blender consumer needed four registered images per
density, data sampling, explicit decoding and two adjusted threshold
nodes. It needed no repaint. A single finished mask is enough to
hand over when the width and effect are final. A distance field lets
the recipient choose a different width. The guard here applies only
to nearest samples in this fixture.

## V3 · A valid file can be the wrong one

![The old patch leaves with a cut, but a replacement with the same name needs a decision](../reports/appearance/a8/recovery/comparison.png)

A crop kept every surviving pixel. Copying a 3 mm strip reapplied only
the edge rule. A replacement with the same name, vertices and UVs still
gave no authority to move the old plate mark. A supplied mask and an
explicit remap produced the same two models.

The real pack checker rejected a missing file and accepted stale or
mixed revisions. The stale close image differed from the requested
remap by 12,780 pixels. The [rehearsal](../reports/appearance/a8/recovery/README.md)
held dependent results on six of fourteen jobs, including first export
and retry. A [limited permission](../reports/appearance/a8/recovery/hold.json)
released only the distant file. All fourteen unrelated badge updates
finished. Undo recovered both GLBs and their pack.

**Removal.** A maker can track revision choices and withhold the pair
manually. The compiler cannot recover that choice from the files.
Check the requested revision where the authoring decision is known.

## V4 · A placement changes without a new world concept

[Godot method, captures and replay](../reports/appearance/a8/world/README.md)

![A cover moves over a named pad and then a generated one. The ordinary copy stays put.](../reports/appearance/a8/world/placements.webp)

Fixed asset references and a project script produced identical
frames in seven states. Without reassignment the first slide still
showed the old image. With reassignment it changed 57,991 screen
pixels on A alone. After undo, sliding B's cover changed 57,981 on B
alone. Removing a spill changed 6,510 pixels at the same source build
ID. Undo restored sharing and the original files.

**Removal.** Fixed asset names already solved visual correctness.
Even sharing the file path, three names created three Godot texture
resources. Reusing an asset ID when safe gave one, then two, then one.
The project script supplied the selections, compared the candidate with
the source and caught a 20 mm placement change that invalidated the gap.
A missing cover relationship held the calculation for that pad. These
guards ran in the study. The generator explicitly accepted an asset
parameter. No general reassignment mechanism was necessary here.

## What the comparisons justify

A maintained offline workflow can carry the maker's choices from a
drawing to a checked export. Existing image mapping, simple projections,
direct geometry and normal assets remain valid ways to implement parts
of it. The [ruling](rfc.md#ratified-scope) assigns responsibility
for the outcomes. Each new helper still has to earn its place under
[doctrine §4](../doctrine.md#4-how-a-challenge-is-ruled).
