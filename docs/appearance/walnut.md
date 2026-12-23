# A3 · Walnut box and beam

[Appearance ledger](ledger.md) · [Earlier wood sections](wood.md) · [Supplied walnut](workflows.md#supplied-walnut) · [Plan](plan.md)

*Selected views are included here. The full comparison sheets remain in the local study.*

**Object study for review · 2026-12-18.** Both methods keep the knot
(옹이) on the same piece when it turns. A new cut asks a different
question. What was inside the wood at that position?

## Two cuts through one beam

Look at the junction of the top and the end. At A the saw grazes a knot.
At B the cut has moved 90 mm farther in. The last column returns to A
and removes a 16 mm bevel all around the end.

![Image mapping repeats the pale end arch, while the solid exposes a different knot and grain at each cut](../reports/appearance/walnut-cuts.webp)

- **Image mapping.** Each blank starts with six colour images, one for
  each outer face. They come from the original solid, so the initial ring
  shapes, scale and knot positions match. Trim the surviving images at
  fixed scale. Assign the old right end image to the new right end.
  Extend each long face over its bevel at the same scale.
- **Procedural solid.** Each piece keeps its position in the original
  stock as the coordinates for its grain. A new face samples its actual
  plane in that stock. The model bends the growth rings (나이테) near
  a branch and assigns paler sapwood (변재) outside the dark heartwood.
- **Renderer.** The same surface response, lights and camera apply to
  each pair. Both methods darken the end relative to the long face.
  A reflection moves as the surface turns. Follow a ring or knot to
  check whether the pattern moved.

## Updating just the end

Hold the cut fixed and replace only the end image. The middle column
uses an image made from the solid at that plane, also called a bake.

![Original end image, a fresh end image and a solid at both positions](../reports/appearance/walnut-refresh.webp)

| Cut | Reuse the original end | Make one image at the cut |
|---|---:|---:|
| A · At the knot | 18.64 | 0.93 |
| B · 90 mm farther in | 18.02 | 0.83 |

Each number is the mean absolute difference from the solid render in
8-bit RGB values, averaged across channels in the central 88 × 88 mm of
the 96 mm end. The camera follows the face. The comparison covers 102,356
pixels per cut and excludes the bevel. It measures agreement with the
chosen solid. A close match says nothing about fidelity to a real tree.

A fixed visible end can use that one image. Moving the saw requires a
corresponding new image if those rings matter. The exterior images alone
cannot tell the artist what to put there. This trial already had the solid
to supply the answer. An artist could also choose an unrelated end photo.

## Turning and reassembly

Roll the right piece 90° around its long axis. The light band moves
from the top to the front. Both methods carry it with the piece without
repainting. Turn it back to recover the two sides of the knot.

![Separated, rolled, joined while turned and reassembled in the original orientation](../reports/appearance/walnut-join.webp)

The 448 × 96 × 96 mm beam loses a 3 mm strip to the saw. This is the
kerf (톱날이 제거한 폭). In the original beam coordinates the new ends
lie at 24.5 and 27.5 mm from the centre. Bring each piece 1.5 mm inward
to close the gap. The joined beam is 445 mm long. A little grain is
missing even when the pieces are correctly aligned.

![Knot on the intact beam, after removing 3 mm and after bringing the faces together](../reports/appearance/walnut-kerf.webp)

## Lid and body

This box is hollowed from a separate 220 × 144 × 92 mm blank. A 2 mm
cut leaves a 68 mm body and a 22 mm lid. The brass pull, pins, plinth
and lining belong to the example. The lid is free to turn.

On the right end of the 14 mm bevel, the image version folds a strip
of the top over the edge. The solid exposes curved rings on the slope.
The corner is the easiest place to tell them apart.

![The bevel on the right end of the lid and the same corner after reversing the lid](../reports/appearance/walnut-box-bevel.webp)

Turn the lid 180°. The pale strip comes forward and the knot switches
sides. Both orientations fit. The original orientation puts the grain
back against the side it came from.

## Where an image is enough

The first column uses Craft's existing [walnut colour image](../../examples/craft/finishes/walnut.png)
with its grain turned along the length and a 42 mm repeat, plus a separate
end image. The supplied colour is warmer and more repetitive. This uses
the shipped PNG and the local study's shading. The other columns compare
the six matching images and the solid.

At 288 pixels wide I would keep the images for the finished box or
a background beam. For repeated visible recuts I would keep the solid
during authoring and make images of the final faces if needed. Either
choice leaves an artist free to place a separate veneer or supplied image.

## Real references

| Photograph | Observation |
|---|---|
| [Black walnut jewellery box](https://commons.wikimedia.org/wiki/File:Blackwalnutbox.png) · Blake Imeson · [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | Darker and more restrained than this render. Its framed lid allows different grain directions. The study uses a single lid to test continuity. |
| [Black walnut section](https://commons.wikimedia.org/wiki/File:Juglans_nigra_MHNT.BOT.2018.6.22.jpg) · Roger Culos, Muséum de Toulouse · [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | The pale band and rings are more irregular in the specimen. Compare its ring structure with a sawn subset on the beam. |
| [Black walnut workbench](https://commons.wikimedia.org/wiki/File:Black_Walnut_Workbench.jpg) · Sww9999 · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | The worktop shows variation across many boards. The beam is one short piece. |

The photos guide the comparison by eye under different lighting and
at different scales. The repository plates contain the study renders.
[Liu et al.](https://research.cs.cornell.edu/wood/) provide a precedent
for modelling interior structure. This simpler pattern is illustrative
and does not reconstruct the photographed timber.

## Checks and limits

- Blender 5.3, Cycles CPU, Open Shading Language, four fixed area lights,
  10 samples per pixel, seed 213. There are 55 stills at 928 × 580 and
  six at 288 × 180. The two blanks share a growth model with different
  ring centres, knot locations and inclinations.
- The six maps per blank and the two new ends use five pixels per mm
  with 14 mm extra coverage at each boundary. The repeat of the supplied
  Craft image is independent of those maps.
- Reopened 61 scenes with all 15 image inputs packed. Checked camera and
  geometry equality for 27 pairs. Distances measured in UV image space
  agreed with stock dimensions to within 0.001 mm across 510 planar
  polygons before the small edge rounding modifier.
- Reversed the lid and beam turns for both methods. All four restored
  views matched the aligned renders pixel for pixel. Three more scenes
  also matched on reopening. This verifies the turns and the saved
  material bindings. Changing a cut used separate geometry states.
- These are local Blender trials. No independent building installation,
  game export, renderer cost or artist timing was tested. The study
  adds no shared tool or change to the asset contract.
