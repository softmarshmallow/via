# What an artist has to reconstruct

**A5 and A6 · 18 December 2026 · Study results for review**

[Ratified scope](rfc.md#ratified-scope) · [Godot delivery](delivery.md) · [Ledger](ledger.md)

These are two separately drawn objects. Neither used the entrance, chest,
ledge or Craft authoring code. Each comparison held the desired finish
fixed and changed how the author obtained a mask. The alternatives were
scripted. They show which inputs and repairs recur. We have no independent
human artist timings, preference study or production adoption.

## A5 · A brass plate on a survey radio

Look just above the scratch. The last three views have the same current
plate. Which one was there during use?

![Four Blender views of the first installation, the moved plate before and after use, and a corrected prior shape](../reports/appearance/a5-a7/comparison.webp)

The body measures 400 × 286 × 148 mm. Move a 64 × 26 mm plate 78 mm to
the right. Replace its clipped corners with longer tapers. Then correct
the record of the **former** plate, keeping the new one fixed. Only the
last change should redraw the old patch. The maker chooses the colour,
rim, two fixing marks and whether there was an old installation at all.
A scratch just below it must survive.

| Source of the former outline | Initial work | Change only today's fitting | Correct the earlier fitting |
|---|---|---|---|
| Explicit decal | Set eight points independently in a 288 × 136 pixel mask and save a PNG | Keep the decal | Select the other PNG. Without it, revise eight points for this change. |
| Previous model | Keep the old GLB. Select the six triangles on the plate's flat back and project them onto the panel. | Keep the old selection | Select the corresponding back on the other saved model. |
| Construction drawing | Use the eight existing corners in millimetres | Keep the former profile | Select the other saved profile. |

All routes share the known panel coordinates and hole locations. The
decal was drawn by setting pixel coordinates in the trial script. This
was neither freehand painting nor a timed session in an artist tool.
Selecting an arbitrary contact patch on an unfamiliar mesh remains open.

**Removal result.** At each of eight states, the three routes produced
identical GLB bytes. The sequence installed the first plate, moved it
before and after use, replaced it, changed the prior plate, undid both
shape edits and restored the start. A separate before-use replacement
provided the matched control in the figure. With direct access to the
drawing for the mask disabled, the other two routes reproduced all
**18 of 18** exports, including that control. The saved mesh and the PNG
both avoid retracing a known outline. A supplied decal lets the artist
discard the old assembly for a fixed design.

Correcting the former plate changed 3,168 mask pixels and 6,044 colour
pixels after shading the rim. Nothing outside the mask rectangle changed.
The scratch survived. Restoration recovered the original GLB exactly.
Blender 5.3 reimport checked 10,784 triangles and the same dimensions
for the three delivery controls. The dial lettering is decorative.

Warm median time to generate a GLB in memory over seven repeats was
83.31 ms for the PNG, 82.75 ms for projection and 83.05 ms for the drawing.
Projection reused a selection, the drawing was in memory and the PNG was
read each time. Reading and selecting the back separately took 0.12 ms at
the median over 101 calls. These timings include neither artist decisions
nor writing the finished file. The spread gives no useful ranking.

[Edit results and hashes](../reports/appearance/a5-a7/edits.json) ·
[Removal and geometry checks](../reports/appearance/a5-a7/removal.json)

## A6 · Two platforms under different covers

Two 1.92 × 1.20 m pads share one 768 × 480 tile drawing. Turn B by 180°.
The same earlier spill follows each pad as a control. Give each a
different cover. Preserve all 25,448 pixels of the compass on each.
The green strips above the drawings locate the covers. The exported
inspection models leave the covers out so the tiles remain visible.

![Platform finishes after sliding and lifting a cover, changing history alone and restoring the start](../reports/appearance/a5-a7/placement.webp)

The artist supplied the source, spill, protected circle and three rain
directions with weights 1, 2 and 1. Each cover spans the pad's depth.
From a tile pixel to the cover, the three horizontal offsets are
−0.096, −0.048 and 0 times the vertical gap. More shelter means a lighter
colour. This is an assumed rain pattern. It predicts neither climate nor
the age of a stain. Wetness can change the visible colour of the old
spill while leaving its source untouched.

| Edit on A | Changed RGB pixels on A, out of 368,640 | What stayed fixed |
|---|---:|---|
| Slide the cover 520 mm right | 218,392 | Spill source, compass and B |
| Raise the gap from 2.50 to 3.75 m | 69,120 | The average exposure stayed at 50% while the bands moved. |
| Remove the old spill | 106,398 | Same present shelter |
| Undo all changes | 0 against the start | Original paired GLB recovered byte for byte |

The counts compare each step to its predecessor unless stated otherwise.
A pixel counts once if any colour channel changes. These are texture
pixels (텍셀), before projection onto the screen.

### Removing the shelter calculation

![A translation misses the wider spread. Editing the stencil and projecting three rectangles each recover the reference.](../reports/appearance/a5-a7/removal.webp)

| Method | Work after sliding | Work after raising |
|---|---|---|
| Fixed three-band stencil | 218,392 colour pixels disagree | 264,472 disagree |
| Stencil linked to translation | Follows the slide | 69,120 disagree |
| Edited stencil with unclipped ends | Shift the group by 208 pixels | Change spacing from 48 to 72 pixels |
| Three projected rectangles | Project one weighted copy of the current cover per direction | Height updates the offsets without another mask edit |

Removing the per-pixel cover test and projecting rectangles reproduced
all **10 masks and 10 colour maps** across five states and two pads.
The initial, moved and restored GLBs matched exactly. The edited stencil
also matched once the two adjustments were supplied. For a single fixed
shelter a saved image carries the result. For these edits the ordinary
projections avoid both adjustments.

Medians over 21 warm scripted repetitions on the raised pad, through
PNG encoding, were 24.55 ms for the edited stencil, 24.42 ms for the
rectangles and 25.55 ms for the per-pixel test. PNG encoding alone took
15.48 ms. These exclude initial drawing, disk writes and rendering.

[State comparisons](../reports/appearance/a5-a7/measurements.json) ·
[Rebuilt colours](../reports/appearance/a5-a7/without.json)

### Can Via already supply the placement facts?

A separate pass compiled two tile boxes and two full-depth cover boxes.
The tile tops sit 120 mm above ground. The cover undersides start at
2.62 m and the raised one reaches 3.87 m. We removed the study's placement
and canopy tables from the calculation. Using stable instance names,
[build columns](../../spec/build.md#8-instances) and [asset bounds](../../spec/build.md#7-assets-and-materials),
the reader recovered the two local frames, widths, horizontal offsets
and gaps. It rounded gaps to millimetres for this drawing.

The reader still needed the explicit pairing, projection rule, image
mapping, protected compass and spill choice. All ten masks and colours
matched again. The raised cover with and without the old spill gave the
**same placement build ID**. Undo recovered the first ID. The separate
finished images do change when history changes.

This was an offline read of checked files followed by a comparison with
prepared images. The trial did not implement a live update or an SDK
extension. Box bounds describe these rectangles exactly. They cannot
describe apertures, irregular roofs or arbitrary receiving meshes.

[Placement readback](../reports/appearance/a5-a7/readback.json) ·
[The cost of two finishes in Godot](delivery.md#two-placements)
