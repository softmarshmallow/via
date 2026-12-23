# A3 · Leather in use

[Research plan](plan.md) · [History and use](ledger.md#10-history-and-use) · [Folded cloth](fabric.md)

*Selected views are included here. The full comparison sheets remain in the local study.*

**Material study for visual review · 2026-12-18.** Look just above the
front seam of the black strap. The pale scrape stays beside the same
stitches as the strap bends. The bright reflection travels across it.

## Four finishes

Each strap measures 94 × 43 mm with a nominal thickness of 3.04 mm.
The brass stud, stitching layout, bend and four studio lights stay fixed
across finishes. The last column combines three decisions about previous
use. The later close-ups separate them.

The photographs show different objects at different scales. Use them
to compare surface character. None supplies pixels to the renders.

| Real reference | What to look for in the study |
|---|---|
| [Brown leather texture](https://commons.wikimedia.org/wiki/File:LeatherTexture.jpg) · Gaz Davidson (bitplane) | Soft variation in the chestnut colour. The creases in the render are sharper than the folds at the bottom of the photograph. |
| [Black leather](https://commons.wikimedia.org/wiki/File:Black_Leather.jpg) · Cbobdude | Fine valleys between raised patches. At this magnification the rendered pebbles look broader and more angular. |
| [Red Oxford shoes](https://commons.wikimedia.org/wiki/File:Red_leather_oxford_shoes_by_Eugene_Pik_%282021%29_03.jpg) · Eugenepik | The maker identifies the finish as pull-up leather. The photo shows a sharper reflection than the strap. It gives no measure of how far the colour should shift. |
| [Velvety texture of nubuck](https://commons.wikimedia.org/wiki/File:Velvety_texture_of_nubuck_leather.jpg) · Best For My Feet | The boot shows uneven, soft shading. The wheat strap has a more regular direction to its brushed surface. |

## Inside and outside the bend

Follow a dark valley in the black grain. It crosses one of the narrow
folds on the compressed face, then opens up on the stretched face.
The final view shows the strap resting flat with shallow creases (주름)
left by earlier flexing. Rubbing and scraping are off in all four views.

The oxblood finish picks up thin glints on the ridges. The wheat sample
has short fibres, or nap (기모), which soften the same ridges.
[Leather Naturally’s terminology guide](https://www.leathernaturally.org/wp-content/uploads/2026/03/Leather-Terminolgy-Factsheet-%E2%80%94-March-2026.pdf#page=5)
describes how buffing the grain side gives nubuck its soft surface.

The two bend directions are separate edits of the fresh strap. The last
view retains about a third of the imposed crease height. That fraction
and the fold paths are artistic choices shared by all four examples.
Real hides can differ in stiffness, thickness, recovery and grain direction.

## Colour under stretch

In the two stretched views the geometry, camera, lights and surface
roughness are identical. Look first at the glint on the right. Then
compare the centre, where the red changes to copper.

![One red close-up flat, then two identical bends with the pull-up colour change disabled and enabled](../reports/appearance/leather-pullup.webp)

[TL San Martín’s guide to pull-up leather](https://tlsanmartin.com/en/guides/pull-up-leather-boots-shoes/)
describes how oils and waxes move under stretch and lighten the finish.
The shader illustrates that effect with a lighter band at the crest of
the specified outward bend. The artist chose the band width and tint.
The shader has no model of oil transport or recovery time.

## Rubbing and scuffing

Compare the middle columns independently against the fresh edge.
The first edit smooths and darkens a thumb-sized patch. The second
adds broken scratches and edge abrasion (마모). The last view includes
both edits and the creases left by flexing.

On nubuck the fibres lie flatter along the contact path. The dark patch
has a soft edge. On the polished red finish the scrape interrupts the
reflection, with pale streaks running across the coloured face.

[Rich Lemonie’s photograph of TWA terminal seating](https://commons.wikimedia.org/wiki/File:Wear_%26_Tear.jpg)
shows broad, irregular areas of colour loss. The scrape here covers
a smaller area. The seat and the strap have different uses and the
seat photograph gives no evidence for the layers in the strap.

## Bending the worn strap

![All four worn straps flat, bent inward and bent outward with the same scrape above the stitching](../reports/appearance/leather-used.webp)

The artist decides which marks survive and where a hand or a hard edge
touched the surface. Bending the shape changes which face compresses.
The renderer handles the moving highlights. The current pose alone
cannot establish the earlier contact path.

A supplied image mapped to the strap can keep grain and existing marks
in place through a bend. That is a reasonable choice for a fixed prop.
The separate edits here let the artist keep the same scrape, reduce
the remaining creases or disable the red colour shift independently.
This study leaves shared support open.

## Scope and checks

- Blender 5.3, Cycles CPU, Open Shading Language, 12 samples per pixel,
  render seed 213, fibre seed 859. Each still measures 928 × 580 pixels.
  The orthographic view spans 112 mm for each whole strap, 36 mm at
  the centre and 46 mm near the seam. The camera follows the height
  of the surface within each group.
- The strap bends along its middle surface. The creases change the mesh.
  Fine grain uses the original flat coordinates. Each nubuck scene adds
  161,011 short fibre curves. The same fold depths and contact path let
  us compare finishes without assigning them different mechanics.
- Reopening the saved file confirmed 57 scenes. The six hide meshes
  have the same two material coordinates at every corresponding vertex
  and no non-manifold edges. The two red controls share a mesh and
  camera transform. Five re-rendered frames matched pixel for pixel,
  including both controls.
- These are authored stills. Force, fatigue, elapsed time, real-time
  performance and export to a game remain untested. The repository
  plates contain original renders only.
