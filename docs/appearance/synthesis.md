# What changes when the artist edits the object?

**Comparative synthesis for review · 18 December 2026 · Twelve studies, nine material families**

[Study index](ledger.md#a3-visual-studies) · [Physical evidence](foundations.md) · [Existing workflows](workflows.md) · [Open questions](#questions-for-review)

**Turn a walnut beam and both the image and the solid carry the knot
with the wood. Move the saw and only the solid reveals a new section.**
Making one new image from the solid at that cut brought the two results
back into close agreement. An artist who expects another cut has a reason
to keep the interior editable. Someone placing the finished beam can use
the image.

The distinction matters in the other studies too. A plate's seat locates its
contact with the chest today. A roof can block rain from a chosen direction.
Only the artist can say whether the chest faded around that plate or
whether old moss should still be there.

| Follow one change | Look for it in the existing comparisons |
|---|---|
| [Cut or turn](#cut-or-turn) | A vein on an arch, a knot on a bevel and a new end image |
| [Change the thickness](#change-the-thickness) | A darker foot inside the same bottle outline |
| [Remove a layer](#remove-a-layer) | A blue line under glaze, an undercoat and a broken rim |
| [Move the contact](#move-the-contact) | A polished letter and a patch left by a brass pull |
| [Bend or open a surface](#bend-or-open-a-surface) | A denim tear, a scrape by a stitch and a curled strip of bark |
| [Move the shelter](#move-the-shelter) | A dry inner corner and old growth in a new shadow |
| [Deliver the result](#deliver-the-result) | Which parts of the authoring work reach a game |

**Evidence.** The observations come from the linked Blender studies.
Several used custom geometry and Open Shading Language shaders. The small
views are studio renders. The photographs guide visual judgement across
different scales and lighting. The tool comparisons below come from
documentation and published examples. We did not reproduce the studies
in the other applications, time an artist or import these assets into a
game. A simpler finish described as a possibility still needs comparison.

## Cut or turn

### The walnut end

For solid wood the artist chooses the grain direction, scale, centre of
the growth rings (나이테) and which pieces came from one blank. For
veneer the artist can choose a different facing on every side. The saw
supplies the plane and angle. With the original positions available,
each new face can sample that section. Reassembly must account for
the wood the blade removed. The renderer supplies the moving highlight.

[Liu and colleagues][liu] relate ring and fibre structure to appearance.
In [our four woods](wood.md#tilting-the-saw) tilting the cut spread the
pine bands, while [planing the maple](wood.md#planing-the-top) removed
many of the eyes by 8 mm. Their limited depth was an artistic choice.
On oak, radial rays (방사조직) were clearer in the real slice than in
the render. Direction alone cannot recover those features.

In Blender, start with [UVs][coords], the coordinates that locate each
face on a supplied image. If the next cut must expose related grain,
one [ordinary option](workflows.md#procedural-marble) is to sample a
3D pattern while keeping the blank's origin, axes and scale on each
part. Leaving a single reference fixed in the room would let the pieces
slide through the grain.

[3ds Max Advanced Wood][max] already offers a 3D wood map with an adjustable
grain axis, scene units, scale, ring spacing and early and late wood.
Pores can read as dots across the grain and streaks along it. Rays
radiate across the rings and can form short marks on a long face.
Choosing the walnut preset twice still leaves the two pieces' relationship
unspecified. The map requires a supporting renderer. This is a comparison
of controls from the manual.

![Two cuts compared using the old end image, a newly sampled image and the solid](../reports/appearance/walnut-refresh.webp)

In the [box and beam trial](walnut.md#turning-and-reassembly), both the mapped
images and the solid carried the knot through a quarter turn of the beam
and restored it on undo. Closing the 3 mm saw gap left a 445 mm beam.
On the [lid bevel](../reports/appearance/walnut-box-bevel.webp), wrapping
the top image continued a strip where the solid exposed curved rings.

| Mean difference from the chosen solid | Old end image | Fresh image of that cut |
|---|---:|---:|
| At the knot | 18.64 | 0.93 |
| 90 mm farther in | 18.02 | 0.83 |

The [measurement](walnut.md#updating-just-the-end) averages absolute
8-bit RGB differences over the central 88 × 88 mm of each end. It excludes
the bevel and says nothing about fidelity to a real tree. The solid was
the source for both fresh images. The shipped [Craft walnut PNG at a
42 mm repeat](walnut.md#where-an-image-is-enough) was a separate comparison.
For the finished 288-pixel view the study favoured images. Craft ships
the PNG independently of the tools used to author it.

### The marble corner

An artist may want the best vein to stay on the front, or a vein to
continue through stone carved from a single block. [Successive real
slabs](foundations.md#marble) give information about folds that one face
leaves unknown. A synthetic interior is one possible interpretation.

In [the mapping comparison](marble.md#one-more-image-layout), the same
artwork went onto a slab and an arch. Folding the image over the front
edges carried the vein round the corner, leaving a seam where top and
side meet. This worked for the frontal view. [Removing 32 mm](../reports/appearance/marble-cut.webp)
kept the image composition and moved the band in the 3D version. Neither
required repainting that cut.

The [four marble comparisons](marble-samples.md) exposed a separate
problem. Even with consistent sections, green bands repeated more
regularly than in the scan and fine pink seams faded on the lit arch.
Judge pattern and scale on an unlit section before changing the shader.
For a fixed [small slab](../reports/appearance/marble-play.webp) the
single image was enough. The paired bookends and a second cut after
separation remain open.

## Change the thickness

The artist chooses a surface tint or [coloured glass](foundations.md#glass).
Construction supplies the inner and outer boundaries. With [absorption (흡수)][absorbs], a
longer path through the same glass can deepen its colour. The renderer
determines the path under the particular view and lighting.

In the [bottle comparison](glass.md#changing-the-base), both treatments
gave a gold body at 4 mm. Raising the inner floor to make a 15 mm base
left a bright line with the tint and produced a deep brown band with
absorption. [Changing only roughness](../reports/appearance/glass-stripes.webp)
blurred the stripe behind clear glass. Painting a dark foot would fix
that mark to the bottle under every view.

[Blender's glTF exporter][export] documents transmission and volume
absorption. The [target viewer](workflows.md#glass-in-a-viewer) still
has to honour thickness, units and the material. A tint sufficed for the
broad colour in this view. Relighting and game-distance comparison are
open. No history of use is needed for this change.

## Remove a layer

A scratch, a lost coat and a missing piece of clay leave different
surfaces. The artist chooses the layer order, depth of damage and any
protected ornament. [Cobalt often sits beneath the glaze on blue-and-white porcelain][cobalt].
Whether a flake takes the pigment with it depends on what failed.
[Cutler and colleagues][cutler] show how internal layers can give meaning
to newly exposed faces.

- On the [painted walnut chest](chest.md#scratches-and-chips), a scratch
  changed the reflection, a chip showed the undercoat and a deeper mark
  showed grain. Shading did all three. [Plain blue](../reports/appearance/chest-distance.webp)
  was enough for the intact chest at 288 pixels.
- On the [porcelain rim](../reports/appearance/ceramic-painted-rims.webp),
  the artist kept the blue under a shallow flake. Removing a wedge broke
  the line and exposed clay on new faces. [Satin glaze](ceramics.md#glaze-depth-and-sheen)
  spread a reflection while the underlying streaks stayed put. Whether a
  painted border follows a reshaped vessel is still untested.

For a single patch, [Blender Texture Paint][paint] can place a mask on
the surface using its UV layout. [Substance 3D Designer][designer] lets
an author [blend whole materials through a mask][blend] and
[expose selected controls][expose] to another artist. For example, the
artist could vary the worn area independently of coat roughness.
Designer's [Paint Wear][wear] generator also accepts baked
curvature (곡률), ambient occlusion (주변광 차폐) and a mask.
[Houdini Labs Edge Damage][edge] can limit actual geometry changes with
a mask. The deciding view here is across the outline of the broken rim.

## Move the contact

[Wong, Ng and Heng][wong] separate the places a blemish is likely to
occur from its appearance. The height of a letter helps locate wear once
someone specifies how a hand crosses the dial. The artist selects the
[corrosion layer][corrosion] and how much rubbing removes. The renderer
turns changes in colour, roughness and metalness into reflections.

| Edit tested in Blender | What the shape supplied | What the artist supplied | What the viewer could see |
|---|---|---|---|
| [Rub either side of a dial](metal.md#moving-the-contact-path) | Heights of ridges and letters | Handled side, earlier tarnish or corrosion, degree of rubbing | Bright raised marks on either side of the same dial. The groove could stay dark. |
| [Move a brass pull 104 mm](chest.md#moving-the-brass-pull) | Flat seat, screw positions and present contact | Design revision or former installation, fading and rub below the ring | The shadow moved in both cases. Only the worn panel retained holes and an old patch. |

An artist could take a Designer finish into Substance 3D Painter and
decide where it shows on this particular chest. [Painter generators][generator]
use baked mesh maps such as curvature and position. [Smart Masks][smart]
reuse a set of effects. A [paint effect][effects] over a generator could
spare the rounded strip under the chest rail. The [protected strip](../reports/appearance/chest-edges.webp)
in Blender was an explicit exception. No rule about rounded edges
could identify the artist's preference for that strip.

Moving the plate may change an occlusion bake that
included it. The unchanged board has the same curvature. Neither input
locates a former installation. After changing the mesh or UVs, inspect
[reprojected strokes][strokes] as well as refreshed maps.

[Compare the patches](../reports/appearance/chest-masks.webp). The soft
oval missed the pointed ends of the old plate. Its edge softness also
differed. The outline was useful close up. At small size either suggested
that the fitting moved. **For one fixed historical mark I would start
with a painted mask on the board.** This remains untested. The trial used
a procedural oval and the former seat outline. We did not compare a
hand-painted decal, a generic curvature filter or the time to repair them.

## Bend or open a surface

Blender UVs can carry an image through a bend. [Houdini Rest Position][rest]
can store the original locations for a procedural pattern before
deformation. A separate reference mesh needs matching topology. When a
tear creates new edges, the artist still has to choose what spans the gap.

| Edit | What must follow the material | What the Blender study showed | Simpler choice and its limit |
|---|---|---|---|
| [Fold and fray fabric](fabric.md#across-a-fold) | The [weave][clothes] fixes the crossing order. The artist chooses which yarns break. | All 33,758 intact crossings kept their order through the fold. Breaking opposite sets of yarns left [different strands across the same hole](../reports/appearance/fabric-torn-denim.webp). | A supplied weave image is plausible for intact cloth in the distance. We did not test it against the loose ends or shadows through the gap. |
| [Bend a worn strap](leather.md#bending-the-worn-strap) | A scrape stays by its stitches. The current bend can lighten [pull-up leather][pull]. The artist chooses residual creases. | The reflection moved across the scrape. At [the same bend](../reports/appearance/leather-pullup.webp) the red lightened independently of the highlight. | An image could carry the scrape. The colour change needs the pose as well. The bend and remaining crease were specified by hand. |
| [Peel bark](bark.md#under-a-loose-edge) | The lifted piece and exposed patch share a boundary. The artist sets the tear, curl and stage of loss. | A [low view](../reports/appearance/bark-edges.webp) showed the underside of the birch curl, the surface behind it and a moving shadow. | A bark tile can describe a distant trunk. A flat colour change alone cannot open a space under the strip. |

[Infinigen][infinigen] offers a close precedent. Its [material generators][infpaper]
pair shading with fine geometry. Its [snow example][snow] builds both
on a subdivided cube. The research values accurate geometry for computer
vision. Our examples give a narrower reason to keep geometry in a game
asset when the camera can see through a hole or under an edge. The renderer
can then cast a shadow through the opening as light moves. The cost at
game distance is unknown.

## Move the shelter

[Lu and colleagues][lu] relate textures to local shape and surroundings.
In the [oak comparison](bark.md#which-grooves-stay-bare) the same furrow
could be bare or green as the artist moved a damp patch. On
[carved limestone](ledges.md#rain-and-shade) the roof width, height and
position let us estimate where seven **assumed** rain directions reached
the lip. With a centred roof, the average share of open paths was 48%
on each ledge. Most of those paths reached the two outer ends.
Applying the [same damp finish](../reports/appearance/ledges-fixed.webp)
to each whole ledge put green in both sheltered inner corners.

![The same roof and lighting with a recent move, an older move and a roof that was always there](../reports/appearance/ledges-histories.webp)

[Sliding the roof 480 mm](ledges.md#moving-the-overhang) changed the
shadow immediately. A shower darkened the newly exposed stone along
chosen streaks. The artist kept the old tufts, later browned them and
added growth on the other side. The [reserved strokes](ledges.md#protecting-the-inscription)
kept the carved letters readable through all three changes. The mask
excluded lasting stains and moss while the cuts could still catch shadows.

[Historic England][moist] links moss to persistent moisture. Rain can
[wash stone][wash], and sheltered limestone can [accumulate crusts][crust].
The browning is one possible history. A damp, shaded site could stay green.
The offsets and meshes were prepared for each scene. Dragging the roof
in Blender changes the lighting alone. At [336 pixels](../reports/appearance/ledges-small.webp)
a flat stain already identified the previously wet side.

[Copernicus][cop] offers one documented way to use a geometric fact.
For example, the author could store the fraction of open rain paths at
the vertices of the stone, [convert the values into a UV image][raster]
and [paint an exception][brush] around the letters. That image could
limit a layer of new staining. The values still need a rain assumption.
Recomputing today's shelter should leave an artist's old stains in place.
This transfer was not tried in Houdini.

## Deliver the result

### What Project Titan EVO demonstrates

[SideFX's Project Titan EVO][titan] brings Houdini 22 assets into a
playable Unreal environment. The tutorials show several paths through
production. The last column applies their lessons to our comparisons.

| Published example | What the author prepares | What a later edit would call into question here |
|---|---|---|
| [Reusable materials][tile] and [bridge][bridge] | Build repeating metal, brick and plank surfaces in Copernicus. Lay out bridge parts for tiles and trim sheets, images containing strips of detail. | Lengthening a beam can change repeat count while preserving scale. Revisit a visible end separately if it needs the grain at the cut. |
| [Asset baking and texturing][asset] | Prepare detailed and simplified meshes. Bake the detailed shape into maps for the simpler one. Feed the maps into layered materials. | A change to the relief or receiving UVs can invalidate the maps. A change of paint colour alone can reuse the same geometry maps. |
| [Pipes from curves][pipe] | Generate parts and UVs along curves, make a trim sheet and package the tool as a Houdini Digital Asset for Unreal Engine 5. | A length edit can reuse the chosen strips. A change to an individual fitting or its former seat may need a separate mark. |

Baking (베이킹) records a result in an image for later use. In Copernicus,
[Bake Pre-Process][pre] sets where projection rays start, point and end.
[Bake Geometry Textures][bgeo] transfers details such as curvature and normals (법선) into
the final UV layout. [Karma Texture Baker][karma] can also capture
material and lighting results. For the walnut end, the artist wanted
the colour at one cut without the studio light. The ordinary Blender
route is to [bake that colour][bake] to an image using the end's UVs.
The study sampled the solid at that plane. It did not compare the bake
commands or their speed across applications.

Titan demonstrates editing through Houdini Engine in the Unreal editor.
That leaves open what a recipient with only a finished model can edit.
The [Rush handle](workflows.md#a-pattern-that-follows-a-handle) shows
why an artist might keep a drawing alongside the delivered texture.
The 17 cord centres agreed with the existing stripe PNG within half a
texture pixel. Raising the bow can carry that image. Moving one cord
independently would leave the old stripe behind. That second edit is
a prediction from the drawing and PNG, still unmeasured.

### What Via can check today

A supplied image, a hand-painted mask baked into a finish or an outside
model with its own materials can all enter a standalone workflow. Keep
the original artwork and editable source where another cut or repaint
is expected. The [A2 interchange review](workflows.md#other-ways-to-keep-a-construction-decision)
distinguishes MaterialX descriptions from OpenUSD values on geometry.
A recipient still needs the referenced inputs and a compatible reader.

The current [asset contract](../../spec/assets.md#22-sources-and-the-keys-each-takes)
follows files bound by the model. [World paint](../../spec/assets.md#26-materials)
has a separate binding. Checking the asset's dimensions does not certify
the display of a shader. Source inspection at Via `b206d28` confirmed
the [Godot loader](../../engines/godot/addons/via_loader/loader.gd)
reads the original model and its surface materials. The [static world
GLB exporter](../../engines/gltf/export.py) omits placed-model textures,
UVs and tangents. A missing knot in that preview is a poor reason to
redesign the material.

## Questions for review

At the time of these studies, [R86](../charter.md#via-craft) covered
offline construction. The [later comparisons](validation.md) informed
[R87](rfc.md#ratified-scope), which covers bounded offline material
authoring. The game still owns rendering. Human repair costs remain open.

The [remaining comparisons](ledger.md#progress-against-the-plan) include
paired bookends, a relit bottle and a reshaped vessel. They can wait
unless one of these questions turns on them.

**Follow-up after these twelve studies.** The [weathered entrance](entrance.md)
combines a bottom cut, two histories for one brass fitting and a shifted
roof over old stains. It reuses the earlier work in one scene. Independent
reuse would require another author's construction or a separately made asset.

1. **Does the same work recur independently?** On a separately made
   object, does the artist have to reconstruct a cut location, fitting
   outline or shelter boundary that construction already supplied?
   If the supplied image, conventional mapping or painted mask survives
   the second edit, what work is left to save?
2. **Does the difference survive delivery?** Compare the same finished
   model standalone and through an ordinary Via pack in the same host.
   Match lighting, close and play views. Keep a supplied asset and a plain
   finish in the comparison. Where is the first visible loss, and what
   do the extra maps or geometry cost in bytes, memory and frame time?
3. **What comes back on removal?** Following [doctrine §4](../doctrine.md#4-how-a-challenge-is-ruled),
   repeat the same edit and undo with and without any candidate aid.
   Count repeated decisions, repaired faces and masks, seams, artist time
   and regeneration time. Check the recovered finish and unrelated marks.
   If the ordinary workflow is as easy to change, what would justify
   keeping the aid?

[liu]: https://www.cs.cornell.edu/projects/wood/
[coords]: https://docs.blender.org/manual/en/5.3/render/shader_nodes/input/texture_coordinate.html
[max]: https://help.autodesk.com/cloudhelp/2022/ENU/3DSMax-Lighting-Shading/files/GUID-08A43355-BF9E-4F95-A24D-1549F9476F57.htm
[absorbs]: https://www.pbr-book.org/4ed/Volume_Scattering/Volume_Scattering_Processes
[export]: https://docs.blender.org/manual/en/5.3/addons/scene_gltf2.html
[cobalt]: https://www.vam.ac.uk/articles/chinese-blue-and-white-ceramics
[cutler]: https://graphics.cs.yale.edu/publications/procedural-approach-authoring-solid-models
[paint]: https://docs.blender.org/manual/en/5.3/sculpt_paint/texture_paint/introduction.html
[designer]: https://www.adobe.com/products/substance3d/apps/designer.html
[blend]: https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/nodes-reference-for-substance-graphs/node-library/material-filters/blending-material/material-blend
[expose]: https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/manage-parameters/exposing-a-parameter
[wear]: https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/nodes-reference-for-substance-graphs/node-library/mesh-based-generators/mask-generators/paint-wear
[edge]: https://www.sidefx.com/docs/houdini/nodes/sop/labs--edge_damage-2.1.html
[wong]: https://ttwong12.github.io/papers/imperfct/imperfct.html
[corrosion]: https://www.canada.ca/en/conservation-institute/services/care-objects/metals/basic-care-recognizing-metals-corrosion-products.html
[generator]: https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/effects/generators/generator
[smart]: https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/features/smart-materials-and-masks
[effects]: https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/effects/effects
[strokes]: https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/features/uv-reprojection
[rest]: https://www.sidefx.com/docs/houdini/nodes/sop/rest.html
[clothes]: https://akaspar.pages.cba.mit.edu/textiles-recitation/background.html
[pull]: https://tlsanmartin.com/en/guides/pull-up-leather-boots-shoes/
[infinigen]: https://infinigen.org/
[infpaper]: https://openaccess.thecvf.com/content/CVPR2023/papers/Raistrick_Infinite_Photorealistic_Worlds_Using_Procedural_Generation_CVPR_2023_paper.pdf#page=6
[snow]: https://github.com/princeton-vl/infinigen/blob/main/docs/source/ImplementingAssets.md
[lu]: https://graphics.cs.yale.edu/publications/context-aware-textures
[moist]: https://historicengland.org.uk/whats-new/research/back-issues/control-of-biological-growth-on-masonry
[wash]: https://www.nps.gov/articles/000/impingement-of-rain-drops-on-a-tall-building.htm
[crust]: https://www.usgs.gov/faqs/how-does-acid-precipitation-affect-marble-and-limestone-buildings
[cop]: https://www.sidefx.com/products/houdini/lookdev/copernicus/
[raster]: https://www.sidefx.com/docs/houdini/nodes/cop/rasterizegeo.html
[brush]: https://www.sidefx.com/docs/houdini/nodes/sop/texturemaskpaint.html
[titan]: https://www.sidefx.com/titan-evo/
[tile]: https://www.sidefx.com/tutorials/titan-evo-materials/
[bridge]: https://www.sidefx.com/tutorials/titan-evo-bridge-modeling/
[asset]: https://www.sidefx.com/tutorials/project-titan-evo-asset-texturing/
[pipe]: https://www.sidefx.com/tutorials/titan-evo-pipe-from-curves/
[pre]: https://www.sidefx.com/docs/houdini/nodes/cop/bakepreprocess.html
[bgeo]: https://www.sidefx.com/docs/houdini/nodes/cop/bakegeometrytextures-2.0.html
[karma]: https://www.sidefx.com/docs/houdini/nodes/lop/karmatexturebaker.html
[bake]: https://docs.blender.org/manual/en/5.3/render/cycles/baking.html
