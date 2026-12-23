# A3 · Verde marble

[Research plan](plan.md) · [Ledger](ledger.md#04-spatial-representation) · [Why a vein moves](foundations.md#marble) · [Blender workflow](workflows.md#procedural-marble)

*Selected views are included here. The full comparison sheets remain in the local study.*

For the follow-up on material quality, see [four marbles beside real stone](marble-samples.md).

**Visual study for review · 2026-12-17.** Follow the dark green band
across the front of the slab. Should it carry around the corner? Should
it still be in the same place if we shave 32 mm off the front?

**A** uses one image on each face. **B** samples a 3D pattern wherever
the surface cuts through it. I made A by taking a flat, unlit slice of B
at the original front face. Both start with the same artwork and physical
scale. This isolates the mapping choice. It gives no measure of how long
an artist would take to paint the image or build the pattern from scratch.

## One more image layout

The simplest mapping uses a separate pair of image coordinates (UVs) on
each face. The full image spans 400 mm. A face uses only its share of
that distance. The break at the right edge comes from choosing a different
part of the image for the side.

![Folding the same image over the front edges joins the white vein. A seam remains along the top of the right side.](../reports/appearance/marble-fold.webp)

One extra layout choice helps. Extend the front across the top and sides
as if folding a sheet of paper. The vein crosses the front edges without
painting a single pixel. The top and side still meet at a seam. For a prop
seen mostly from the front, **I would keep this folded image** if the
artist likes the composition.

## A second mesh

The arch uses the same image and the same 3D recipe without retuning
either. For A, unwrap the inner and outer curves into strips using distance
along the curve and depth. The stripes run up the sides, a useful effect
for a decorative border. For B, leave the original axes and scale alone.
The same diagonal band crosses the front, then reappears inside the opening.
**I prefer B for an arch carved from one block.**

## A fresh cut

![The front moves 32 mm into the slab. The image retains the original front design. The solid exposes a new part of the band.](../reports/appearance/marble-cut.webp)

Move the front plane halfway towards the back. Keep the origin, width,
height and pattern fixed. The image uses horizontal and vertical position
on the front, so its composition survives. The 3D pattern also uses depth,
so the band moves up. The four unlit sections below remove reflections,
shadows and the rounded edge from the comparison.

An artist can choose a new image region, paint the other faces or bake
the desired views from a 3D source. A single front image leaves the
interior unspecified. The solid supplies **one invented interior**. Its
veins are an artistic choice, with no claim to reconstruct real stone.

## At play size

![Two 252 by 212 pixel renders. Both retain the green stone and high contrast veins.](../reports/appearance/marble-play.webp)

Both read as green marble to me. The top face is the easiest place to
tell them apart. For a fixed prop at this size I would use the single
image. These are small Blender renders. Game lighting, texture filtering,
motion and performance remain untested.

## How the comparison was made

| Decision | What stayed fixed | What changed |
|---|---|---|
| Artist | Green and ivory layers, fine white and warm veins, scale and orientation | A uses one 400 mm square image. B uses the position of each surface point in the original block. |
| Geometry | Matched meshes within each pair, 1.8 mm rounded edges | Slab 226 × 164 × 64 mm, then 32 mm thick. Separate arch 158 × 147 × 54 mm with inner and outer radii of 41 and 79 mm. |
| Renderer | Blender 5.3.0 Cycles, same camera and lighting within a pair, roughness 0.315 on both | Only the input to base colour changes. No bump, displacement or transmission. |

The original pattern uses Blender nodes. Distort the position in metres
with broad and fine 3D noise. Project it along (−4.7, −7.3, 9.6) and repeat
a green colour ramp through those layers. Add grain, narrow white contours
of a separate noise field and sparse warm lines across the layers. The
image material uses four nodes including the output. The solid uses 34.
The image needs a layout on each mesh. The solid needs a stable origin and
axes. Neither required repainting for this cut. No shared Via helper was
used or assessed.

For the slab, measure x across, y into the block and z up, in millimetres.
The centre of the original front is the origin. A uses (x, z) on the
front, (x, y − 32) on top and (y − 32, z) on the right. Divide each pair
by 400 and add (0.5, 0.5). The folded version substitutes (x, 82 + y)
and (113 + y, z) on the original top and right. B uses the same (x, y, z)
frame throughout, converted to metres.

### Checks and limits

- **Face check.** Compare the middle 218 × 156 mm at 1,090 × 780 pixels,
  unlit, Standard colour transform, 16 samples. Mean absolute difference
  per 8-bit RGB channel between A and B was 0.323 out of 255 before the
  cut. Comparing each version to itself before and after, A changed by
  0.00013 and B by 52.87. Visual preference needs a separate judgement.
- **Restoration.** Return the front to zero and rebuild the UVs from
  the original dimensions. Both unlit fronts matched their uncut controls
  pixel for pixel in the reopened session. Recomputing UVs from stored
  mesh coordinates instead gave a maximum difference of one level.
  The uncut image control itself differed slightly between sessions
  (mean 0.041, maximum 5). Only the central fronts were checked.
- **Render conditions.** Orthographic camera, three area lights, AgX
  Medium High Contrast, seed 31, 32 samples with denoising. The 1,200 ×
  1,008 slab and corner views span 304 and 143 mm respectively. The arch
  spans a 238 mm frame. The cut view recentres the thinner slab. The
  252 × 212 view uses the original slab camera.
- **Cost.** The original unlit slice took 6.27 s and produced a 3,072²
  16-bit RGB PNG of 45,229,888 bytes. One slab render took 6.74 s for A,
  7.00 s folded and 11.20 s for B on an Apple M4 Pro with eight CPU
  threads. These are individual offline observations with persistent
  render data. Artist time and runtime memory remain unknown.
- **Source.** Original study meshes, pattern and renders. The WebP sheets
  show the comparison. Measurements use the original PNGs. The authoring
  scene and source texture remain local to the review. No scan or external
  model was used.

The outstanding visual decision is whether a folded image carries enough
of the stone around the corner. Separating pieces, baking all faces and
delivering a game model are still open in the [plan](plan.md#sequence).
