# A3 · Bark and moss

[Research plan](plan.md) · [Geometry and appearance](ledger.md#08-geometry-dependent-appearance) · [Cuts in wood](wood.md)

*Selected views are included here. The full comparison sheets remain in the local study.*

**Material study for visual review · 2026-12-18.** Follow one split in
the white birch as the edge rolls back. Then look at the same oak
[with two different moss placements](#which-grooves-stay-bare).
The first edit changes the surface. The second keeps it fixed.

## Four trunks

The front views span 178 mm. The four studio lights and camera stay
fixed. The first two columns change the depth and darkness of the
fissures (균열). A loose piece then lifts and finally falls away.
These are authored states. They carry no elapsed time or tree age.

The oak has long furrows and narrow ridges. On the pine, shorter breaks
divide grey and rusty plates. On the birch the short horizontal marks
represent lenticels (피목). Trace the longer tear separately. On the
plane, the pale areas show where an older layer has come away.

| Photograph | Botanical reference and comparison |
|---|---|
| [English oak](https://commons.wikimedia.org/wiki/File:Quercus-robur-bark.jpg) · Sten Porse | [NC State Extension](https://plants.ces.ncsu.edu/plants/quercus-robur/) describes ridges and furrows. The render has rounder ridges and deeper shadows than the photo. |
| [Scots pine](https://commons.wikimedia.org/wiki/File:Pinus_sylvestris_-_bark.jpg) · Kazisvet | [Yale Nature Walk](https://naturewalk.yale.edu/trees/pinaceae/pinus-sylvestris/scotch-pine-19) distinguishes the dark lower trunk from orange, flaky bark higher up. This patch combines exposed russet and greyer scales. The blocks are more regular here. |
| [Paper birch](https://commons.wikimedia.org/wiki/File:Betula_papyrifera-bark.jpg) · Rob Duval | [Virginia Tech](https://dendro.cnre.vt.edu/dendrology/carddetail.cfm?ID=14) describes pale, horizontal strips with warmer material beneath. The reference has a larger rough scar and more ragged edges. |
| [London plane](https://commons.wikimedia.org/wiki/File:Bark_of_London_Plane_-_geograph.org.uk_-_7178146.jpg) · Bob Harvey | [NC State Extension](https://plants.ces.ncsu.edu/plants/platanus-x-acerifolia/) describes exfoliation (박리) revealing cream and olive tones. The study exaggerates those colours and the contrast between adjoining layers. |

## Under a loose edge

A fixed bark photo can carry a convincing pattern across a trunk viewed
at a distance. At the lower angle, the view reaches under the loose
layer. The surface behind it becomes visible and the shadow follows
the curling edge.

![Low angles on an oak chip, a pine scale, a hollow paper birch curl and a raised London plane plate](../reports/appearance/bark-edges.webp)

Look at the short chip on the oak and the overlapping scales of the
pine. The chosen pieces lift from specific outlines. The remaining
surface carries the corresponding marks after the pieces are removed.

Compare the birch with the [National Park Service photograph from Wind Cave](https://npgallery.nps.gov/AssetDetail/9341474a-155d-4519-3e35-7e1a7110df1d).
The render rolls one continuous strip with a cleaner edge. On the plane,
a broader piece lifts with much less curl. Its shadow and the cream
area beneath it are easiest to separate in the third column.

## Moss on the same bark

Start from the lifted version in each row. The small cushions stay in
place as additional shoots fill the gaps. The artist chose a common
distribution of damp, shaded areas and excluded the exposed patches.
This makes the examples easy to compare. It leaves differences in
colonisation between species open.

[The reference by Fedem81](https://commons.wikimedia.org/wiki/File:Close-Up_of_Tree_Bark_with_Lush_Green_Moss.jpg) shows a moss cushion in a fork.
In the renders each shoot has tapered leaves. Compare the depth at
the edge of a cushion and how much of the surface underneath remains
visible. The reference has finer, less regularly pointed tips.

## Which grooves stay bare?

The [University of Maryland Extension](https://extension.umd.edu/resource/lichen-algae-and-moss-trees)
describes moss on tree bark in moist, shady locations. Here the author
moves the assumed damp region from left to right. The oak, loose chips,
camera and lights stay fixed. Within that region the same field that
deepens the furrows favours shoot placement. No water or light exposure
was measured.

![Identical oak with no moss and two different placements of the main damp patch](../reports/appearance/bark-placement.webp)

The left furrow is still there in the right image. Its shape provides
a possible foothold. The artist supplies the missing information about
the site. Rendering supplies leaf highlights, cast shadows and occlusion.
The existing [Via moss wall](../../examples/vegetation/moss_wall_native/README.md#receiving-surface)
already treats coverage and density separately on stone. This bark
study uses its own offline geometry and leaves shared support open.

## Scope and checks

- Blender 5.3, Cycles CPU, Open Shading Language. Each 928 × 580 still
  uses 12 samples per pixel with render seed 213. The surface noise
  seed is 542, the birch mark seed 913 and the shoot seed 1341.
- The curved section has a nominal radius of 237 mm. The oblique views
  span 67, 84, 87 and 91 mm in species order. The low views span 55 mm
  and the moss details span 59 mm. Photographs vary in lighting and scale.
  The repository plates contain only original renders.
- Reopening the saved file confirmed 57 scenes. The 406,901 corresponding
  surface vertices per patch retain the same two material coordinates.
  The denser cushions retain the first set of shoots. The two oak
  placements share the bark meshes. Five re-rendered views matched
  pixel for pixel.
- Cracks, sheet thickness, lift and coverage are artistic choices.
  This study does not predict fracture, growth, moisture or the effects
  of age. It tests local stills only. Game export and performance remain open.
