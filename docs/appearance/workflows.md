# A2 · Existing material workflows

[Appearance plan](plan.md) · [Ledger](ledger.md) · [A1 · Physical evidence](foundations.md)

The [later synthesis](synthesis.md) compares these documented workflows
with twelve Blender studies and adds Project Titan EVO, Copernicus,
Designer, Advanced Wood and Infinigen.

**Documentation and source review · 2026-12-17.** The practical question
is what the artist has to do again after a change. The instructions below
trace documented operations and identify likely repair work. One
[read-only comparison](#a-pattern-that-follows-a-handle) checks an existing
texture against its drawing. No authoring application was run, no test asset
was made and no editing or rendering cost was measured.

| What the artist wants | Simplest starting point | Keep editable for the next change |
|---|---|---|
| [Use a walnut image](#supplied-walnut) | Map the face at a chosen scale. Give the end its own image if it matters. | Original images, orientation, scale and face assignments |
| [Cut matching marble](#procedural-marble) | Sample both pieces in the uncut block. Bake the finished faces before moving them apart. | Original block, cut positions, pattern and its frame |
| [Move a brass plate](#a-brass-plate-on-finished-wood) | Keep a mask for the footprint. Add shape-driven wear only where useful. | Layers, mesh inputs and the artist's decision about the old position |
| [Thicken a glass base](#glass-in-a-viewer) | Compare a tint with the target renderer's glass material. | Inner shape, dimensions and optical settings |

An artist can stop with a standalone model in every case. For a Via world,
the additional question is [which reader will open it](#three-ways-to-see-the-same-asset).

## Supplied walnut

**Starting inputs.** An existing mesh, which way the grain runs, one
walnut image and the distance one repeat should cover. An artist supplying
a finished model with the desired bindings can skip the mapping work.

1. **Map.** In Blender, lay out the face coordinates in the UV editor.
   Rotate the long grain along the board and size the image by distance.
   Preserve the image origin on the surviving face. Give an exposed crosscut
   a separate end image if wanted. The [UV manual][uv] notes that newly
   added faces may need additional mapping.
2. **Bind.** Connect the colour image to Principled BSDF Base Color. Start
   with constant roughness and metalness. Add the supplied normal or
   roughness maps only if they help. The [glTF exporter][export] recognises
   particular material connections.
3. **Edit.** Trim one end. Check the remaining pattern against a fixed point,
   then inspect the new end and the bevel. Repair new face coordinates or
   assignments as needed. Avoid fitting the full image to the shorter board
   unless stretching was intended. Rotating the whole object with its UVs
   should require no repainting.
4. **Deliver.** Export the model with its images embedded in a GLB or
   referenced beside a glTF. Reopen the delivered model and check the grain
   under a different light. A missing normal map and a wrong grain direction
   have different causes.

**Where this wins.** Veneer, a painted sign and a small distant prop can
all use a chosen image directly. [Cinder 4](../../examples/craft/finishes.py)
even uses a plain walnut tint on its far copy. Its
[custom exporter](../../examples/craft/export.py) embeds selected PNGs and
UVs directly. The example does not depend on Blender recognising a shader
graph or on a recipient owning the original texture-making tools.

**Where it runs out.** A face image alone does not supply the interior
of the board. When a particular ring must cross several newly cut faces,
compare the [wood evidence](foundations.md#wood) and the next workflow.

## A pattern that follows a handle

[Rush](../../examples/craft/RUSH.md#raise-the-bow-then-taper-the-body)
offers a useful intermediate case at Via `08c7bcb`. Its close copy uses
17 cords around a grip. The play and far copies use an existing
[stripe image](../../examples/craft/finishes/tiny-ties.png). The question
is whether the marks correspond to the positions in the drawing.

**Read-only check.** In the [handle drawing](../../examples/craft/rush.py),
the wrap spans 0.37 to 0.63 along the bow parameter. Its reduced copies
map that interval to one image width. The first cord sits at 0.38, with
0.015 between cords. To predict a cord's horizontal position, subtract
0.37, divide by 0.26 and multiply by the 512-pixel width. The
[finish binding](../../examples/craft/finishes.py) reads a fixed PNG.

All 16 image rows have the same 17 light stripes. Taking the midpoint
of each contiguous light run, with the first pixel centre at 0.5, gives
the following sample in texture pixels (texels).

| Cord | From the drawing | From the PNG |
|---|---:|---:|
| First | 19.69 | 19.5 |
| Middle | 256.00 | 256.5 |
| Last | 492.31 | 492.5 |

All 17 centres agree to within half a texel in the wrap parameter. This
does not measure the on-screen match, filtering or the position of each
cord against the lower-detail mesh.

**What the artist would have to redo.** Raising the bow keeps these
parameter values. The image can follow through the existing mapping.
Moving a single cord leaves the supplied stripe image unchanged. If the
artist wants the distance copy to follow, that drawing needs a matching
edit. This separates a change the mapping already handles from a possible
reason to share the layout during offline preparation.

## Procedural marble

**Starting inputs.** One block or two, a scale in real units, orientation,
pattern and cut locations. Keep a copy of the parts in their original
positions. A procedural pattern is a way to propose an interior when the
artist has no measured volume.

### What Blender already offers

The [Texture Coordinate node][coords] can read an object's frame, including
a separate reference object. A [3D Noise Texture][noise] can sample a
three-dimensional position. The [Via rock example](../../examples/rock/render.py)
already combines broad bands and finer variation in Blender using positions
in the scene. The consequence of each coordinate choice below is a prediction
for the bookends.

| Coordinate choice | When changing the cut | When moving one finished piece |
|---|---|---|
| Generated, with bounds recomputed for each piece | Normalising to new bounds can stretch or shift the pattern. | The piece can carry its pattern, though the common scale may already be lost. |
| One fixed reference for both pieces | While both are in the block, a new surface samples the intended depth. | The piece moves through the pattern if the reference stays behind. |
| Object coordinates with both local frames preserved from the block | New faces at their original positions can sample the same pattern. | The pattern travels with each rigid piece. Recentring origins or applying transforms can change the relationship. |
| UV images baked before separation | New cuts need new samples and usable UVs. | UVs carry the recorded surface through translation and rotation. |

The third row is an important alternative to extra tooling. Two parts can
have independent transforms and still begin with the **same local origin,
axes and scale**. Merely picking the Object output on two independently
centred models does not establish that fact.

### A comparison an artist could repeat

1. **Keep the uncut frame.** Place the pattern once. Start with the
   [sloping band](foundations.md#a-cut-to-reason-about) so a misplaced
   sample is obvious. Try a more irregular pattern only after checking the
   crossing. Choose unrelated pattern origins for the two-block control.
2. **Cut in place.** Keep the strip removed by the saw in the spacing
   between pieces. Check the band on the two facing surfaces. Compare
   preserving the local frames with one fixed reference and an image bake.
3. **Bake for a portable prop.** Give distinct faces non-overlapping
   destinations in the bake image. In [Cycles][bake], select the target
   image, leave a margin between UV islands and capture just the intended
   properties. For a diffuse stone colour, use the colour contribution
   without direct or indirect light. Bake roughness and tangent-space
   normals separately if needed. Save and bind the results.
4. **Move and recut separately.** Turn one bookend, then put it back.
   Compare unlit markings before highlights. Move the cut in the source
   assembly, check the new face and refresh the affected bake. A changed
   atlas layout can force other regions to be baked again. Restore the cut
   and compare the surviving regions.
5. **Deliver.** Bind the images using the [portable material layout](#portable-material-layout).
   Keep the source object and graph for recutting. A recipient with the
   exported surfaces alone cannot sample a hidden face.

**Where to stop.** If preserved local coordinates and an ordinary bake keep
the pair aligned, document that recipe. A reason to investigate shared
support would be repeated manual reconstruction of the original frame
across unrelated makers and edits. The ability to generate another noise
pattern would not resolve that loss.

## A brass plate on finished wood

**Starting inputs.** The receiving surface, the actual plate footprint,
an optional protected region and a decision about what happened before
the plate moved. On a new object the artist may simply be adjusting the
design. On an old cabinet a once-shielded patch may be intentional.

| Change | Evidence to update | Decision to preserve |
|---|---|---|
| Reposition during design | Present contact and any current occlusion | No old mark unless requested |
| Remove after years in service | Present contact disappears | The artist's old footprint and chosen degree of fading |
| Reshape a rounded corner | Geometry-derived wear candidates | The artist's instruction to leave one edge pristine |

**Plain comparison.** For one mark, paint or place a mask on the wood.
Keep it independent of the moving plate if it represents an earlier
installation. A projection of the plate's outline can differ from its
actual contact area when the back is hollow or raised.

**Painter workflow.** The following uses the documented operations in
Substance 3D Painter.

1. Import the mesh with consistent units and UVs. [Bake mesh maps][baking]
   for the effects in use. Curvature can select rims. Ambient occlusion
   responds to blockers included in the bake. An [ID map][settings] can
   separate regions using source vertex or material colours.
2. Apply a [Smart Material or Smart Mask][smart] and inspect the layer
   stack. Keep the protected edge and any historic patch under explicit
   artist control. A cavity or a dark corner alone cannot prove past use.
3. After changing the model, [reimport through Project Configuration][project].
   Refresh the maps whose inputs changed. A plate move can change occlusion
   on an unchanged board. It need not change that board's curvature.
   [Adobe's reprojection notes][strokes] warn that strokes in the 2D view
   depend on UVs and that 3D strokes can miss a moved part. Check both.
4. [Export textures][painterout] with an [output template][template] for
   the receiver. Check channel assignment and normal convention. Bind the
   images to the model. Keep the layered project for later edits.

**When shape must change.** [Houdini Labs Edge Damage 2.1][edge] uses
geometry and an optional mask to alter edges. It is a relevant comparison
for a chipped silhouette. Recheck contact after changing the shape.
Polishing a grip can be expressed with roughness alone. If a simple
exclusion plus a painted mark already works, the setup and repeated bakes
are costs a shared tool would have to justify.

## Glass in a viewer

Start with the [empty bottle in A1](foundations.md#glass). Keep the
exterior and light fixed. Raise the inner floor. Try a plain tint first,
then compare glass in a viewer whose material support is known.

1. **Boundary.** [glTF transmission][transmission] allows light to pass
   through a surface while retaining reflections. Alpha coverage controls
   how much surface is present. Reducing opacity cannot by itself express
   a longer path through glass.
2. **Body.** The [glTF volume extension][volume] requires a closed boundary
   for a volume. A hollow bottle needs the inner and outer glass surfaces
   joined at the lip. The air in the cavity should stay outside the glass
   material. Zero thickness selects thin-wall behaviour.
3. **Export.** The [Blender glTF manual][export] describes Principled
   transmission and Volume Absorption connected to the material output.
   It maps absorption colour to attenuation colour and density to inverse
   attenuation distance. Check the exported thickness factor. If a thickness
   texture is needed, the documented path uses the green channel and the
   Thickness input of the glTF Material Output group.
4. **Inspect.** Thickness is in mesh coordinates, attenuation distance in
   world units. Check the scale after export. A thickness map is an estimate
   for a renderer that cannot trace the path. A ray tracer can compute the
   path from the geometry. Revisit the map after a change to the inner
   shape. Keep camera-dependent highlights out of the colour image.

If a reader ignores the volume, record that separately from the artist's
choice of tint. A plain material may be adequate in play. No support for
these extensions in a particular Godot version was tested here.

## Other ways to keep a construction decision

These alternatives address different points in the workflow. None is a
required intermediate format.

| Existing mechanism | What the author can keep | Missing input or repair to check |
|---|---|---|
| [Houdini Rest Position][rest] | Store positions before deformation so a pattern can follow the original surface. | The optional reference mesh needs matching topology. A new cut creates new points. Check the values there or evaluate in the original block before moving the pieces. |
| [Karma Texture Baker][karma] and [Houdini glTF output][hout] | Bake to a UV target using a chosen projection. Bind maps through a supported material for export. | Check the source surface hit at a narrow seam. The exporter lists Principled Shader and Mtlx Gltf Material. A rest attribute alone does not supply a portable finish. |
| [MaterialX standard nodes][mtlx] | Describe a pattern using an explicit position or named geometry property and a 3D noise operation. | The supplying tool must provide the property, space and units. Check that the receiving implementation supports the chosen operations. |
| [OpenUSD primvars][usd] | Carry a value on a whole mesh, per point or per face corner. Face-varying data can preserve a UV discontinuity. | An interpolation rule describes existing values. It cannot infer where an independently modelled piece came from. Check every conversion and the values created at a cut. |

## Portable material layout

For a first comparison, the [glTF 2.0 material model][gltf] and
[Blender's recognised node connections][export] give an ordinary target.
Use only the channels the object needs.

| Property | What to look for in the exported model | Common repair |
|---|---|---|
| Base colour | An image in sRGB for colour, multiplied by a linear factor, or the factor alone | Remove unintended double tint and lighting baked into the image. |
| Roughness and metalness | Linear data, green for roughness and blue for metalness if packed | Check channel order and factors. Separate constants are enough for a uniform finish. |
| Surface relief | A tangent-space normal map read as linear data, with the intended UV set and orientation | Check the green channel convention, tangent frame and seams after import. |
| Glass | Transmission and optional volume parameters, plus a deliberately chosen simpler appearance for limited viewers | Check reader support before changing the artwork. |

## Three ways to see the same asset

**Source review at Via `08c7bcb`.** The asset contract and the two readers
answer different questions. A loss in a scene preview can occur even when
the model still contains every image.

| Route | What the source establishes | Suitable question |
|---|---|---|
| Original standalone GLB | [Craft's exporter](../../examples/craft/export.py) embeds the selected PNGs and writes UVs. Its [viewer](../../examples/craft/viewer/capture.gd) opens each model directly. | Are the intended maps present and visible in this viewer? |
| Model placed by Via and loaded in Godot | [Build §7](../../spec/build.md#7-assets-and-materials) lists the model and detail files. The [loader](../../engines/godot/addons/via_loader/loader.gd) reads the first model through `GLTFDocument` and carries the imported surface materials into its mesh. | What survives import and placement under matched conditions? Check each optional effect in the actual host. |
| Static world GLB from [the second reader](../../engines/gltf/export.py) | [Build §15.3](../../spec/build.md#153-gltf-export-the-second-reader-enginesgltf) describes a reduced copy. For placed models, `Copier` keeps material factors and omits texture bindings, UVs and tangents. | Are placement and gross shape correct? This route cannot settle whether the source grain or normal map survived. |

The [pack contract](../../spec/assets.md#22-sources-and-the-keys-each-takes)
follows image references from the model. A loose image beside it needs
a binding. [Measurement](../../spec/assets.md#31-what-is-read) can tolerate
a material extension without establishing that a given host will draw it.

## Evidence and limits

Manuals reviewed on 2026-12-17. Version numbers describe the documentation
read. No installed application version was inferred.

| Source | Scope |
|---|---|
| Blender 5.3 | [UVs][uv], [coordinates][coords], [noise][noise], [Cycles baking][bake] and [glTF export][export]. The [5.2 LTS guide][export52] also documents image connections and channel packing. |
| Adobe Substance 3D Painter | Experience League pages for [baking][baking], [reprojection][strokes] and [templates][template] dated 2026-10-08. The pages describe operations without pinning a binary version. |
| SideFX Houdini 22.0 | [Rest Position][rest], [Edge Damage 2.1][edge], [Karma baking][karma] and [glTF export][hout]. |
| Interchange | [MaterialX 1.39][mtlx], [OpenUSD 26.08][usd], [glTF 2.0][gltf] and the Khronos [transmission][transmission] and [volume][volume] extensions. |

**Recommendation for the next study.** Give the plain image and the
preserved block coordinates equal attention. Keep the material recipe
fixed while changing the mapping, then keep the mapping fixed while
changing the cut. Record the decisions an artist repeats, any repair of
new faces, time to regenerate, and what the standalone viewer receives.
The [plan](plan.md#what-to-record-for-one-edit) calls for the same edit
without a helper before considering shared support. This review supplies
the comparisons. It does not rank their cost or visual quality.

[uv]: https://docs.blender.org/manual/en/latest/modeling/meshes/uv/unwrapping/introduction.html?highlight=island
[coords]: https://docs.blender.org/manual/en/5.3/render/shader_nodes/input/texture_coordinate.html
[noise]: https://docs.blender.org/manual/en/5.3/render/shader_nodes/textures/noise.html
[bake]: https://docs.blender.org/manual/en/5.3/render/cycles/baking.html
[export]: https://docs.blender.org/manual/en/5.3/addons/scene_gltf2.html
[export52]: https://docs.blender.org/manual/en/5.2/addons/scene_gltf2.html
[baking]: https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/baking/how-to-bake-mesh-maps
[settings]: https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/baking/mesh-map-settings
[smart]: https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/features/smart-materials-and-masks
[project]: https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/interface/project-configuration
[strokes]: https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/features/uv-reprojection
[painterout]: https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/export/export
[template]: https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/export/output-templates/creating-export-presets
[rest]: https://www.sidefx.com/docs/houdini/nodes/sop/rest.html
[edge]: https://www.sidefx.com/docs/houdini/nodes/sop/labs--edge_damage-2.1.html
[karma]: https://www.sidefx.com/docs/houdini/nodes/lop/karmatexturebaker.html
[hout]: https://www.sidefx.com/docs/houdini/nodes/out/gltf.html
[mtlx]: https://github.com/AcademySoftwareFoundation/MaterialX/blob/main/documents/Specification/MaterialX.StandardNodes.md
[usd]: https://openusd.org/release/user_guides/primvars.html
[gltf]: https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
[transmission]: https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_transmission/README.md
[volume]: https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_volume/README.md
