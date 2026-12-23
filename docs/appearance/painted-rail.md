# The painted wooden rail

**Worked example for [Appearance §1](../../spec/appearance.md#1-one-cut) · Draft 2 approved**

Try the [standalone rail](../../examples/appearance/rail/README.md),
[five rendered finishes](../reports/appearance/09/README.md) and
[cuts, fitting history and undo](../reports/appearance/10/README.md).
The runnable example has its own original artwork. The image below
comes from the earlier flat-image study.

Cut 42 mm off the right end of a door rail. Keep the long scratch
on the left and the chip near the middle. Let the short scratch go
with the offcut. Use the maker's bare end image again.

![Top to bottom, the teal rail, the shorter red rail and the shorter rail with darker walnut. The separate swatches at right show the same end image.](../reports/appearance/a8/rail/rail.webp)

Read down the three rows. The art stays at the same scale. Look at
the gap before the end swatch on the right. The swatch has been
turned for display. The panel and swatch are flat colour images.
The [3 mm saw loss](#close-a-3-mm-saw-gap) below is a separate
worked edit starting from the full rail.

## What the artist supplies

The drawing names the rail, its long face and its right end. Use the
lower left of the long face as the origin, with +X along the grain,
+Y up the face and +Z pointing out towards you. The face lies at
Z = 0 and the wood extends 18 mm behind it.

| Ingredient | Choice in this drawing |
|---|---|
| Blank | 252 mm long, 42 mm high and 18 mm thick. Keep the left end fixed. |
| Long face | Four samples per mm. The [walnut tile](../../examples/craft/finishes/walnut.png) is oriented along X and repeats every 42 mm from the left. |
| Paint | Teal top coat `#24615C` and cream undercoat `#E5C996`. These are sRGB colour choices. |
| Saved mask | Select paint, exposed cream or bare wood. The two scratches expose cream. The chip exposes wood with a cream rim. The bottom 7 mm are bare. |
| Right end | A separate 168 × 72 image for the 42 × 18 mm section. Reuse it at any cut. No request to match rings through the interior. |

For this drawing let `L` be the current length. Place the lower left
of the unturned end image at `(L, 0, −18)` mm. Across the image follows
+Y, up follows +Z. The display rotation in the figure has no effect
on the binding.

By default, recorded damage belongs to the original face. Its bottom
strip remains bare with any edge rule switched off. The long face
and the end can use ordinary image coordinates.

## Follow the measured edit

**First row.** The face has 1,008 columns and 168 rows. The walnut
repeats six times. The finished colour can be flattened for delivery.
Keep the mask and the original artwork for the next edit.

**Second row.** Change the top coat to red `#973F2D`. Use the paint
selection, so a similar colour in the wood is safe. Then move the
right end to X = 210 mm. Keep the original leftmost 840 columns.
The scratch on the left keeps its position and the chip keeps its rim.
The cut removes 214 cream pixels at the right. Five walnut repeats
remain. Bind the same end image to the newly exposed face.

For a way to see why the cut works, count columns from zero at the
left. Column 839 is centred at 209.875 mm. Column 840 is centred at
210.125 mm and leaves with the offcut. No surviving sample moved.
The [recorded crop](../reports/appearance/a8/rail/measurements.json)
matched the rebuilt layers exactly. Scaling the whole picture to fit
instead changed 33,425 pixels.

**Third row.** Replace only the exposed walnut on the long face with
a darker tile. The red, cream, chip outline and separate end choice
stay fixed. The [A8 drawing](../reports/appearance/a8/rail/rail.py)
also compared the two face images after turning both a quarter turn.
Those images matched. Restoring the initial inputs recovered the
original face pixels.

## Worked edits

The image above shows only the earlier trim. Compare the
[rendered edits](../reports/appearance/10/README.md),
the [rail vectors](../../spec/vectors/appearance/rail.toml)
and the [saw-loss check](../../spec/appearance.md#83-saw-loss).

### Recolour the coat and follow an edge

The red in the second row changes the colour of the existing top
coat. Keep the same damage mask. Recolouring the cream instead
would affect the scratches and chip rim while leaving the exposed
walnut intact. Laying fresh paint over damage is deferred.

Start from the first row and retint the top coat red again. This
time, **before cutting**, enable a 3 mm worn strip along the current
right edge of the long face. It exposes cream wherever top coat
remains. Include the inner limit and count columns from zero.

| State | Recorded short scratch | Explicit rule |
|---|---|---|
| Original 252 mm rail | At its saved position | X = 249 to 252 mm, columns 996–1,007 |
| Trim to 210 mm | Gone with the offcut | X = 207 to 210 mm, columns 828–839 |
| Undo the trim | Back in its original place | Back at X = 249 to 252 mm |

Only the rule follows the unique new right edge. With it switched
off, the cut adds no damage and the result matches the second row.
If the edit leaves two possible successors, hold the affected export
until the maker identifies the edge or permits a fallback. Do not
wear the entire perimeter. Where the strip crosses the bare lower
edge, wood stays visible. Turning the rail carries the named edge
with it, even when that edge appears on the left.

Undo the rule and the colour change as well. The model must again
reference the original teal face, walnut and end choice. The earlier
study measured face pixels only.

### Close a 3 mm saw gap

Start again with the full 252 mm rail and no edge rule. The first
trim took off exactly one walnut repeat. A shift of 42 mm could
therefore look unchanged. To see what a saw removes, add three
cream marks to the saved mask between Y = 20 and 21 mm. Make the
right mark twice as wide as the left.

Saw out the strip from X = 100 to 103 mm. Keep the left piece fixed
and slide the right piece 3 mm left until the cut faces touch.
The joined length is 100 + 149 = **249 mm**.

| Mark | X on original timber | X after closing the gap |
|---|---|---|
| Narrow left mark | 98–99 mm | 98–99 mm |
| Middle mark | 101–102 mm | Gone with the saw strip |
| Wide right mark | 106–108 mm | 103–105 mm |

**Read the joint from both pieces.** At assembly X = 100 mm the left
cut face comes from X = 100 mm on the blank. The right comes from
X = 103 mm. On the right piece, add 3 mm to assembly X to recover
the original coordinate. On the bare bottom strip the 42 mm walnut
repeat reaches the joint at 16 mm on the left and resumes at 19 mm
on the right. Running one continuous tile over the join would erase
the loss. A reused end picture cannot show this difference.

At four samples per mm, drop columns 400–411. Place columns 412–1,007
immediately after 0–399, leaving 996 columns. The adjacent sample
centres come from 99.875 and 103.125 mm, **3.25 mm apart**. They sit
one eighth of a millimetre back from each cut. The **3 mm** measurement
is between the cut planes. Undo restores the middle mark and the full
width.

### Protect a painted label

On the original teal rail, protect a rectangular label when
recolouring the top coat. Ask for the distance in mm to the label's
outline and the side of each point. Keep the inside and outline
untouched in both versions.

- **At least 3 mm beyond the label.** The maker accepts a little extra
  teal. A sampled mask can protect every cell that might reach the
  margin, using its declared error and sampling method.
- **Exactly 3 mm beyond the label.** Keep teal through the limit and
  recolour the remaining top coat immediately beyond it. Extra teal
  would be a defect. Use geometry or a proven equivalent. Hold an
  output that cannot preserve that edge.

A studio can take [direct results or an offline handoff](../../spec/appearance.md#4-using-the-results).
The direct limits are 0.001 mm for coordinates and distance
and 0.000001 for the open fraction. A data image needs its own decoded
error, grid and sampling assumptions. The [Blender measurements](../reports/appearance/a8/consumer/README.md#where-a-sampled-answer-changes-the-decision)
show how both distance and visibility can change between samples.

### Replace the entire rail

Try the [nine requests](../../examples/appearance/rail/README.md#replace-the-timber)
and [compare the actual preview and Blender renders](../reports/appearance/11/README.md).

Keep the name and dimensions, but substitute unrelated stock with a
new base finish. The maker requests the old long scratch on it. There
is no declared match. Even a perfect fit says nothing about where
that scratch should be. A preview could explain the problem this way.

> **Incomplete preview · Painted door rail**
>
> The long scratch is omitted. Its location on the replacement face
> is unknown. The close model and its pack are held. The earlier
> model still belongs to the original rail.
>
> Locate the scratch on the new face, supply a registered mask, or
> deliberately remove the mark. You can also allow its omission for
> a specific output.

The maker allows the omission on a separately requested distant
copy only. The permission covers this replacement, this scratch
and its missing location. A different replacement or two possible
locations need a new decision. The distant copy and independent assets
can proceed. Hold the close model and any pack requiring both copies.

On a first export there is no earlier model. On replacement keep the
earlier complete pair identifiable, including the images it references.
Never fill the gap with an old close model and the new distant copy.
The [hatch study](../reports/appearance/a8/recovery/README.md) showed
such a pair can pass a pack check. If replacement stops partway through,
a retry must recheck the full selection. The
[stopped writer](../reports/appearance/19/README.md#1213--replace-the-whole-group)
and [versioned rail](../../examples/appearance/rail/README.md#replace-an-existing-pair)
exercise both sides of the selection and a reader spanning the change.

### Place two rails under separate covers

Lay two rails with their long faces up under matching rectangular
covers parallel to those faces. Give them identical finishes,
including the same old stain. Each keeps its own sources, recorded
stain and permissions. Both can initially share one delivered model.
Opt both into offline preparation and pair each rail with its own
cover. Leave a third ordinary copy unchanged.

The maker specifies paths and weights towards the covers. Given those
paths, an explicitly empty cover list means fully open. An unknown
list leaves visibility unresolved. The maker's finish darkens exposed
paint according to the open fraction. The saved stain stays attached
to the wood. The game handles live weather.

Request an offline rebuild after each edit. Slide the first cover to
expose more paint. Give the first rail its own finish. The second
keeps the original one. Undo and share again. Now change only the
second rail's saved stain. Its finish can change even when the world
geometry is identical. Undo restores sharing again.

Recheck the actual assignments, inputs and unaffected copies. If
binding the new model shifts the rail and changes the gap used to
calculate its own visibility, hold that delivery and its dependants.
The [20 mm shift](../reports/appearance/a8/world/README.md#where-the-work-went)
was observed on a pad in the separate Godot study.
The [installed landing](../reports/appearance/19/README.md#1416--rebuild-selected-placements)
uses square stone panels for the same placement problem. Changing the
two covers independently produces one, two, three, two and one
compatible assets through undo.

[Recipe order](../../spec/appearance.md#23-painted-wood) ·
[Export and recovery](../../spec/appearance.md#5-which-output-is-current) ·
[Selected placements](../../spec/appearance.md#6-selected-placements)
