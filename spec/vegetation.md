# Plant form and its surroundings

This is a pre-build Python authoring library. A specimen has a root frame,
parented axes and attachment locations. A world can place the resulting
ordinary pack model many times. An author can also bake an individual specimen
against a particular piece of scenery. The world, build, and runtime loader
use the existing asset and placement contracts in both cases.

## Axes and appearance

`vegetation.growth.tree` produces a tuple of axes. Each carries an ID, a parent
ID (absent at the root), a polyline and a radius for each point. Distances
are metres in one right-handed, Z-up authoring frame. The origin is the root.
Translate or rotate that frame once on delivery. A child starts at its parent
attachment. The leader of a leaning specimen bends near the ground and
recovers to vertical above it. Ground slope alone does not prescribe a lean.
A rock, tree, or fallen log need not point along the same surface normal.

```python
from vegetation.growth import tree

upright = tree(seed=17, height=5.0)
swept = tree(seed=17, height=5.0, lean=(-0.8, 0.0))
assert [axis.id for axis in upright] == [axis.id for axis in swept]
```

A named guide can replace the local polyline of one axis. Its descendants
follow their attachment along the parent by normalized arc length. Unrelated
limbs retain their positions. A guide for an unknown axis is an authoring
error. The same seed and inputs reproduce the same axes.

The model builder can skin an axis, attach leaf meshes, or use opaque crown
clusters. Appearance consumes the axes. Changing appearance cannot alter the
positions of obstacles, roots, or branch junctions. Branch IDs are local to a
specimen and combine with its instance identity when reported in a world.

An open-grown broadleaf is available for authoring a specimen in isolation.
Its scaffold limbs, secondary branches, terminal shoots and root flare use
the same `Axis` type. The requested height is the distance from the planting
plane to the highest woody point. A pack may dress this form in its own bark
and foliage, or bind a completely different model to the same logical asset.

```python
from vegetation.growth.broadleaf import broadleaf

axes = broadleaf(seed=17, height=7.0)
```

## Broadleaf appearance and stock pack

The installed vegetation library turns growth axes into a self-contained glTF
model. Its default appearance is `natural`. Provide the same seed for the
wood layout and dressing when reproducing the stock specimen.

```python
from pathlib import Path
from vegetation.appearance import broadleaf_model
from vegetation.growth.broadleaf import broadleaf

axes = broadleaf(seed=17, height=7.0)
broadleaf_model(axes, seed=17).write(Path("oak.glb"))
```

Textured wood shades continuously around each stem, across its triangle
edges and the UV wrap. The cap has a flat end face, and each branch owns its
surface at the fork. Tangents follow the bark UVs. The natural bark uses a one-by-two-metre tile. Each stem fits a whole
number of tile widths around its circumference, with a two-metre repeat along
its length. Its measured
colour uses a white multiplier by default. An optional sRGB `bark_tint`
multiplies the bark without recolouring the leaves. The `leaf-cards` look uses
tintable grayscale bark. The `stylized` and `fine-leaf` looks use vertex colour.

Worlds can select the shipped [broadleaf pack](../lib/packs/broadleaf.toml)
with `pack = "broadleaf"` and place its `tree_oak` immediately. This selection
is per world. The pack contains the baked model, so opening an authored world
requires neither Python nor a texture download. The library, pack and
[example world](../examples/vegetation/broadleaf_world.toml) all use the
same authoring contract. Placement uses the footprint of the trunk. Runtime
collision and distance models can be supplied by the consuming pack.

The [surface textures](../lib/packs/vegetation/materials/README.md) can also
dress other geometry. The natural bark comes from a CC0 scan. The grayscale
bark has its own normal map. The leaf surface supplies tintable tissue, and a
separate masked atlas supplies the outline for leaf cards.

### Colour and veins on lobed climbing leaves

A palmate leaf has several main veins diverging near its stalk. These
features give a close viewer the orientation of a single blade. The optional
appearance pack can supply an opaque, nonrepeating colour plate for a single
blade with this vein pattern. An atlas can hold multiple specimens. Each tile
has its own root, tip and side lobes. A dressing maps the stalk and tip to the
corresponding landmarks, even when its outline changes. The blade mesh
supplies the boundary and folds. The growth library supplies the same axes
regardless of finish.

The natural plate supplies colour at neutral tint. A neutral plate derived
from the same specimens supplies relative tissue and vein values for an
author's pigment. Sample colour as sRGB, multiply pigment in linear space and
keep lighting out of the plate. Compare the finishes on identical blades and
in identical light, with the same roughness and without secondary normal or
transmission maps. Record the neutral reference and show the result at
leaf and wall scale. Scans and their preparation belong to the stock pack.

The [climbing-wall example](../examples/vegetation/climbing_wall/README.md)
exercises this contract. For instance, bake its corner with
`--stage final --leaf-finish tintable` to apply a pigment to the sampled leaves.
The [field reference](https://plants.ces.ncsu.edu/plants/hedera-helix/) shows
pale veins and three to five lobes on juvenile climbing growth. The combination
of procedural geometry and scanned leaf maps is also illustrated in
[SpeedTree's documented workflow](https://docs.unity.com/en-us/speedtree-modeler/10/photogrammetry-in-speedtree).

### Meadow blade

Via's original opaque blade finish uses one UV rectangle per blade. U spans
the width and V runs from the tip (0) to the root (1). The mesh defines the
outline. Vertex colours supply the tint over a neutral midrib and fine veins.

```python
from vegetation.appearance.materials import MEADOW_BLADE, bind_vegetation_materials

bind_vegetation_materials(mesh, MEADOW_BLADE)
```

### Moss mat on an existing surface

The stock `moss-mat` finish binds repeating colour and a tangent-space normal
to existing UVs with `bind_vegetation_materials(mesh, MOSS_SURFACE)` from
`vegetation.appearance.materials`. One repeat covers about 0.095 m.
The default uses the scan's original colour. To choose a palette, supply
an opaque sRGB colour in `#RRGGBB` form when binding the material:

```python
from vegetation.appearance.materials import MOSS_SURFACE, bind_vegetation_materials

bind_vegetation_materials(mesh, MOSS_SURFACE, moss_tint="#A5BB69")
```

A tint selects the neutral tile and multiplies it by the tint converted to
linear RGB. The neutral tile carries the original colour tile's per-texel
relative luminance, encoded in sRGB. White selects the neutral tile with
an identity multiplier. Both modes share the original normal texture, UV
repeat and roughness. The portable GLB embeds the selected colour tile and
normal and stores the tint in its standard PBR base-colour factor. Supply
tints when first binding the corresponding surface.

Binding adds no triangles. Hosts can blend these same tiles into a receiving
material with an asset's coverage mask. The world or example owns patch
placement, the receiving surface and any optional edge geometry. A receiving asset
can supply its own density field. A native renderer can use the screen footprint
to combine that field with the scan. The portable material requires only its
standard PBR inputs. See the
[native wall comparison](../examples/vegetation/moss_wall_native/README.md).

### Bark at a branch junction

The natural appearance shapes a short collar on thick limbs and exposed
roots growing directly from the trunk. It samples the actual trunk surface,
seats the branch against it, and eases the branch shading into the trunk.
In the wood nearest the join, a local colour and tangent-space normal atlas
carries the parent's bark pattern into the child's grain. The rest of the
branch keeps its own repeated bark. A standalone trunk has no junction
atlas. The generator selects the junctions at bake time; its glTF uses
ordinary opaque PBR materials and embedded images.

For example, `broadleaf_model(broadleaf(seed=17), seed=17)` includes the
low scaffold fork in the reference tree. Check the same junction in plain
clay and with bark, from more than one direction. A natural crease can remain
visible in clay; a sudden stripe where a pale patch of bark ends at the
intersection is a material defect. This separation follows the distinction
between welding and intersection blending in the
[SpeedTree branch generator](https://docs.unity.com/en-us/speedtree-modeler/10/branch-generator-properties).

## Growing toward open sky

A host can opt a tree into local sky exposure at bake time. Supply the shade
geometry in the tree's local, Z-up metre frame. The root, solid bounds and seed
are sufficient for unguided growth. Changing the sun used to render the tree
has no effect on baked axes.

```python
from vegetation.growth import Box, SkyExposure, tree

wall = Box("wall", (1.2, -4, 0), (1.4, 4, 6))
axes = tree(seed=17, height=4.6, sky=SkyExposure(obstacles=(wall,)))
```

At each shoot increment the library tests 256 fixed directions over the
upper hemisphere against opaque axis-aligned bounds. Visible sky steers the
next increment horizontally. Exposure and orientation influence how far it
extends. The leader retains a stronger upright tendency than the branches.
The planting surface supporting the root stays outside the supplied bounds.
Wood stops before intersecting an obstacle, allowing for its radius. Children
grow only from junctions the parent reached.

`SkyExposure(obstacles=bounds, response=0.0)` keeps the solid constraints
while disabling the light response. Values through `1.0` increase the
response. Omitting `sky` preserves the ordinary seeded tree and its guide
workflow. Artists can also edit a grown axis using its resulting attachment.
This model estimates external diffuse sky. Self-shading, species-specific
growth rates and seasonal sun paths are outside its scope.

[The Grove's shade model](https://www.thegrove3d.com/learn/shade-drop-and-prune/)
is the practical precedent for estimating open sky at a growing tip.
[Pałubicki et al. (2009)](https://algorithmicbotany.org/papers/selforg.sig2009.html)
describe how competition for light or space can influence branching. The
[window comparison](../examples/vegetation/README.md#window-light)
isolates external shade by opening one shutter at a time. The
sampling and growth implementation is Via's own.

In the [treefall-gap example](../examples/vegetation/README.md#treefall-gap),
the host derives opaque bounds from the cores of neighbouring crowns and
woody obstacles. A fallen canopy tree opens one side to the sky. The same
sapling seed is baked in both gap positions and under an intact canopy.

## Contact and passage

The caller names solid obstacles and supplies them in the route's coordinate
frame. The first implementation accepts explicit axis-aligned boxes, including
thin panels. Empty space in a window is represented by the gap between pieces
of solid material, with a separate solid if the opening has glass. A supplied
proxy should describe the visible constraining face closely enough to test the
requested clearance. The author chooses alternative guides in priority order.

An entire line segment, expanded by the stem radius and requested clearance,
must fit along each span. A test of the end points alone misses a thin wall.
A successful route chooses the first complete alternative. If all routes
are blocked, an optional shoot can end before contact. A required passage
reports the branch, obstacle and location of the first obstruction on its
preferred route. A rejected edit must not export the previous complete stem
as a new successful result. An explicit diagnostic preview can draw the valid
prefix. Changing a wall belongs to the wall's author.

For attached plants, a named oriented face supplies local surface coordinates.
For a faceted host, `raycast` samples the front of its supplied triangles
and reports the hit location and host identity. A contact on the front face
stays on that face. A trailing shoot may leave the
surface deliberately. For patches, the same face and exclusions drive surface
cover and the near-detail geometry. Results can be rebuilt without storing
triangle indices or retaining a game-engine collider. Arbitrary remeshing,
simulation of tissue forces and automatic growth through solid walls are
outside this contract.

## Climbing across a support

`vegetation.growth.climbing.cling` bakes a rooted surface-clinging plant in
a local, right-handed Z-up metre frame. Give the function a set of named
exterior rectangular faces, a root in one face's UV frame (metres) and a seed:

```python
from vegetation.growth import Face
from vegetation.growth.climbing import cling

front = Face("front", (0, 0, 0), (1, 0, 0), (0, 0, 1), (2, 3))
side = Face("side", (2, 0, 0), (0, 1, 0), (0, 0, 1), (2, 3))
plant = cling("wall_plant", [front, side], ("front", (1.6, 0.1)), seed=17)
ivy = cling("ivy", [front, side], ("front", (1.6, 0.1)), seed=17, profile="ivy")
```

Faces expose their positive-normal side. A shared edge interval permits a shoot
to pass between compatible faces. Touching at a point, proximity, or facing
another surface across a gap does not create a connection. Split a surface
around openings. Supply additional solid or forbidden volumes with
`blockers` (named boxes). A facing surface must also be respected when it
obstructs a growing stem. The clearance check applies between samples and
through a fold, accounting for the woody radius. A free terminal span can
leave the last supported contact within its length bound.

`length`, `radius` and `free_tip` are in metres. `guide` gives an optional
preferred direction in the local 3D frame. `required_face` names a
destination that must be reached for this bake to succeed; invalid inputs or
unreached required destinations are reported. Optional shoots may end at an
obstruction. Return parented axes and matching contact samples indexed by
axis ID (`None` denotes a free sample). A consumer can dress the axes without
changing them. The existing single-face `vine()` function retains its own
explicit path and free-tip defaults.

The default `profile="standard"` keeps the uniform supported radius, one
leader and up to five laterals. Via's `profile="ivy"` is an art-directed
approximation of a climbing leader with finer side growth. Each lateral can
carry up to four short, irregularly spaced shoots. Only reached, supported
joints can branch. A child starts at its parent's centre and radius at the
joint, narrows rapidly on departure and tapers towards its tip. Axis IDs
extend the parent ID with a stable bud number. Unknown profiles are errors.

For ivy, `radius` is the basal radius. The centre follows the local radius
above each face. The radius stays constant through a convex miter and varies
linearly between samples elsewhere. Clearance uses this varying radius over
the whole span, including the optional curved tip. The length of all free
segments on one axis together is at most `free_tip`. The tip can stop early
at an obstruction and never reattaches.

Both profiles cross coplanar joins and exposed convex folds. At an
inside corner a shoot may stop. The author supplies the rectangular faces
and the openings between them. The [five wall builds](../examples/vegetation/climbing_wall/README.md)
measure clearance on the emitted stems and foliage and show both sides of the fold.

## Climbing ivy appearance

Via's ivy modeller consumes the oriented contacts above in metres. A wall,
return or rectangular pier uses the same face and root contract. Supply
solid and opening boxes as exclusions to reject an entire intersecting leaf.

```python
from vegetation.appearance.ivy import ivy_model

mesh, leaves_by_axis = ivy_model(ivy, seed=17, detail="game", leaf_finish="atlas")
mesh.write("ivy.glb")
```

One climber or an ordered iterable with distinct axis IDs produces one GLB.
The game setting uses four-sided stems and ten triangles per leaf including
the stalk. Set `lobed=True` for twelve triangles, retaining each basal
lobe and its notch from the full five-lobe contour. `blade_scale` scales
the blade about the petiole tip and `blade_width` scales its lateral span
about the swept midrib. Both default to 1.0 and require positive finite
factors. `mesh.output_streams()` exposes the resolved normals, colours and
UVs used for export, retaining the split at the midrib. Density in (0, 1] thins fans deterministically. The full setting
preserves the wall study's folded blades. Stem and blade streams are grouped
by material. The atlas finish leaves the image external for shared materials,
with linear vertex tint and UVs for the neutral Ivy029 atlas. Tintable embeds
that image. Matte uses local blade UVs. The lower-level `dress` returns
separate wood and foliage meshes with per-axis features for diagnostics.

For an offline source bundle run
`python3 tools/ivy_snapshot.py via-ivy-sdk-v2.tar.gz` at the repository root.
Verify the archive digest before extraction and check every file against
`manifest.json`. Add the extracted `lib/` to the Python import path. The
bundle includes the MIT licence, neutral CC0 atlas and its receipt. It supports
matte, flat-control, atlas and tintable. The natural scan and tissue controls
require the full material pack. No example modules or native binary are
needed to build an ivy GLB.

## Verification and sources

The example has a free shoot with 60 mm radius and 10 mm clearance on either
side. A 300 mm gap accommodates it; an 80 mm gap stops it. Another shoot has
a required passage through a wall. Closing that opening invalidates the
requested path. A separate flat-ground specimen and fixed cameras provide
controls. Rendered appearance and measured clearances are reviewed independently.

The separation between a generated skeleton, artist-authored guides and its
rendered model follows common tree-authoring practice. The basal curve is an
art-directed approximation. Real shoot posture responds both to inclination
and to the organ's own curvature. Contact and free stem sections have a
precedent in climbing-plant modelling. The small guide and obstacle contracts
and their tests are Via's design. [Houdini Labs branch generation](https://www.sidefx.com/docs/houdini/nodes/sop/labs--tree_branch_generator-1.2.html), [SpeedTree geometry forces](https://docs.unity.com/en-us/speedtree-modeler/10/geometry-forces), [Bastien et al., 2013](https://doi.org/10.1073/pnas.1214301109), [Hädrich et al., 2017](https://doi.org/10.1111/cgf.13106).
