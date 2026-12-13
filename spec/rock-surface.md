# Rock surface authoring

`lib.land.rock_surface` is an optional authoring library over the finite-outcrop and
scarp plan in [Fields](fields.md#finite-outcrops-and-continuous-scarps). It makes a
closed indexed shell in the caller's Via frame. The rock plan still owns stations,
footprint, route exclusions, layer order and the original terrain contact audit.
Build steps can export the shell and its measured channels in the host's usual format.

```python
from lib.land.rock import RockStation, plan_rock
from lib.land.rock_surface import RockSurfaceOptions, build_rock_surface


def ground(points):
    return [x // 100 for x, y in points]


stations = (
    RockStation('west', (0, 0), 1300, 900, 1200),
    RockStation('middle', (3600, 450), 2450, 1400, 1600),
    RockStation('east', (7000, 1100), 800, 800, 850),
)
plan = plan_rock(stations, ground, seed=17, dip_permille=-230)
surface = build_rock_surface(
    plan, heights=ground,
    options=RockSurfaceOptions(mode='hybrid', seed=17),
)
assert surface.passed, surface.diagnostics
```

## Geometry and controls

The library samples profiles in each span between two named stations. Toe and crest
anchors at those stations hold. The span's two ends use the same lattice samples as
their neighbouring spans. All relief is inset inside the plan footprint. Adjacent
profiles are connected by a zipper triangulation, with explicit outward sides,
bottom and end caps. The shell is a single-valued height surface from above. Joint
crevices are recesses in the shell. Narrow ends and the course of the crest come
from the design stations. Caps close the two terminal cross-sections.

Layer boundaries supplied by a plan are clipped to the solid. The plan records its
original `dip_permille`, so the surface can reconstruct each unclipped layer at a
station from its crest level. Neighbouring station profiles interpolate across the
span. Where the exterior intersects a dipping boundary, the sampler adds support
around that intersection and the relief can cut back towards the bed.

| `RockSurfaceOptions` member | Default | Meaning |
| --- | --- | --- |
| `mode` | `hybrid` | `continuous` uses finite bedding ledges and gentle relief. `jointed` uses deeper inclined fracture recesses. `hybrid` combines bedding ledges with fracture recesses. |
| `seed` | `0` | Named local variation seed. |
| `sample_step_mm` | `350` | Target resolution of ordinary profile samples. The library also adds samples around ledges and joints. |
| `cross_profile` | `None` | Optional tuple of `(run_permille, rise_permille)` knots for a toe-to-crest envelope. |
| `cross_profile_sides` | `('face', 'back')` | Which sides use the authored envelope. |
| `seam_step_mm` | `None` | Optional station cross-section spacing. Use the same seam spacing in adjacent builds with different interior resolutions. |
| `ledge_depth_mm` | `320` | Maximum depth of a bedding cut. |
| `bedding_continuity_permille` | `0` | Amount from 0 to 1000 of a persistent dipping cut in `continuous` and `hybrid`. Zero leaves isolated finite ledges. |
| `relief_depth_mm` | `200` | Maximum depth of broad, spatially varying relief between beds and joints. |
| `bedding_blend_mm` | `220` | Vertical blend distance for the per-vertex layer coordinate. |
| `ledge_length_mm` | `2800` | Target physical length scale of finite ledge runs. |
| `joint_spacing_mm` | `1900` | Target distance between joint centres. |
| `joint_width_mm` | `420` | Full width of the joint recess before taper. |
| `joint_depth_mm` | `400` | Maximum joint cut depth. |
| `gap_tolerance_mm` | `25` | Maximum permitted unsupported gap at original plan contact probes when resampling ground. |
| `burial_tolerance_mm` | `75` | Additional underside embed permitted at those probes when resampling ground. |

An authored `cross_profile` starts at `(0, 0)` at each selected toe and ends at
`(1000, 1000)` at the crest. Run strictly increases over the physical horizontal
length of that side. Rise holds or increases from the plan's interpolated ground
towards the crest elevation. Both coordinates are integers within `[0, 1000]`.
Repeated rises give benches on level ground. For example, `((0, 0), (250, 500),
(650, 500), (1000, 1000))` puts the outer quarters and inner thirds on steeper
slopes around a bench. Sampling gives authored breaks priority and uses the
nearest resolvable station lattice points at seams. Relief and layer data are
computed on the resulting envelope. The rock plan still supplies bed dip, so
dipping cuts and stratum weights can cross the authored benches.

Nominal distances are physical millimetres. Fractures, broad relief and the finite
ledge component fade at station seams. Positive `bedding_continuity_permille`
adds a cut following the reconstructed dip through each station. Its strength and
vertical offset vary between named stations, and finite ledges can still deepen it
locally. Along a coarse integer lattice, a crossing that falls between available
samples can depress the adjacent shoulder as an approximation. The authored crest
and toe anchors hold. Seed changes vary relief within a span. Finite features use
the ordered station name pair, feature kind and local ordinal. The continuous cut
also keys its seam profile to each station's name alone. Different spans can
sample different numbers of rows. Adding an unrelated station or editing another
span does not change a span's world geometry, material data or name pair. A changed
station affects the two spans incident to it. Global buffer offsets are traversal
indices and may change when previous spans change.

By default ground and underside are interpolated from the plan's sampled columns.
An optional `heights` batch updates them on the surface's sampling grid. Use the
same terrain source as the plan. A mismatch at an original column or contact probe,
unavailable ground, invalid surface footprint topology or a failed underside contact probe
returns diagnostics and no shell. The top is clipped against sampled ground as
needed, and the underside retains the authored embed distance at each vertex.
Terrain verification is sampled at plan contact points; terrain detail between
samples may need a finer plan or denser verification in the host. The library
hands off shell geometry and scalar measurements. The host owns materials, UVs,
rendering, simplification, collision and the terrain itself.

## Result

`passed` reports the presence of geometry. A failed rock plan preserves its input
diagnostics. Each surface vertex is an `(x_mm, y_mm, z_mm)` tuple of integers in
world coordinates. Each face holds three vertex `indices`, outward winding,
`kind` (`top`, `side`, `bottom`), its `section_id` (the ordered station name pair),
and a `layer` index bottom-up starting at zero. A top face uses its centroid's
height against the sampled layer surfaces. At joins a layer can pinch out. A face
can straddle the exact boundary within the sampling interval. Side and bottom faces
carry the same channel names and can be filtered by `kind`. `surface.vertex_strata` parallels the vertex buffer.
Values `0`, `1000`, `2000` and so on are full layer weights bottom-up. Fractions
between them encode a blend across reconstructed dipping beds, useful when the
host interpolates a material across the triangle.

The dimensionless per-face channels are integers in `[0, 1000]`:

| Channel | High values mean |
| --- | --- |
| `bedding` | The exterior is near a dipping interface. |
| `fracture` | The face lies within the influence of a joint. |
| `exposure` | The face centroid rises above the local terrain, reaching full exposure at 1050 mm. |
| `ground_contact` | The face centroid is near ground. The value falls to zero at 350 mm above ground. |
| `crevice` | The surface lies inside a recessed cut. |

`surface.sections` groups the faces by span. Each entry has `id`, `origin_mm`
(the left station's crest in world XYZ) and `face_indices` into `surface.faces`.
For independently placed chunks, subtract `origin_mm` from each referenced vertex
as integers, then convert to engine axes and numeric units. Adjacent chunks use
the same world positions at their common cross-section. Large coordinates can
therefore keep millimetre precision in the local mesh buffers.

Pass `section_ids` with ordered station name pairs to generate selected spans of an
already fitted plan. The result follows plan order and only requests heights for
those spans. Unknown and duplicate pairs are errors. The two plan ends retain their
caps. A cut at an internal station stays open, with matching cross-section vertices
on the independently built neighbour. A span matches the whole build's geometry
and face data after remapping its vertex and face indices.
An explicit shared `seam_step_mm` also allows neighbours with different interior
`sample_step_mm` to match positions and vertex strata at the cut. Keep the rock
plan, terrain source, cross profile and bedding parameters the same for the two builds.

## Source-linked rockfall

A named detachment can drive both a recess on a bedrock face and a deposit
on the ground below it. This is an optional, build-time land authoring recipe.
It is an original placement heuristic. The input describes one source and
the scale of the bed and release. The surrounding terrain supplies the
receiving surface. Moving the source must move the scar and the deposit
together, including any stones whose poses were specified relative to it.

The contract is local. An unrelated source retains its result when another
source moves or requests more stones. A host may fit the source to its own
cliff geometry and use its own rock assets. The existing weathering field
remains appropriate for background loose material distributed over a slope.

```python
from land.rockfall import RockfallHero, RockfallRecipe, RockfallSite, build_rockfall

recipe = RockfallRecipe("south_slide", seed=7, heroes=(
    RockfallHero("leaning_slab", distance_mm=1500, lateral_mm=700, pitch_deg=24),
))
sites = {"south_slide": RockfallSite(wall=(0, 0, 2700), toe=(450, 0, 0), outward=(1, 0))}
fall = build_rockfall(recipe, sites.get, lambda points: [0] * len(points))
assert fall.deform(*fall.site.wall) != fall.site.wall
```

The resolver maps a stable source name to one local frame. Derive the wall
centre and the foot from the same section or surveyed terrain. In the example
above these are explicit points on a level floor. The outward vector lies in
XY, elevation is Z, and all lengths are in millimetres. The host specifies
the exposed bed dimensions and typical block size where defaults do not fit.
Run `deform(x, y, z)` on the selected, sufficiently tessellated wall, and
instance the returned debris using the host's assets. Each pose identifies a
stone within its source. Asset pivots and bedding/contact of irregular meshes
remain the host's responsibility.

Generated candidates sample the receiving terrain along an outward fan, stop
at a rise relative to the lowest sample reached, and look for supported,
unoccupied ground. Nine footprint probes check how closely the ground follows
a plane through its centre. A smooth downhill grade of up to 45 degrees can
support a static block. A sharp terrace edge or a steeper face can still lead
to a lower catch shelf. Each accepted pose reports the ground elevation at its
pivot and the local XY grade in `support_gradient`. `count` budgets attempts; a constrained ledge may accept
fewer. The same inputs reproduce the poses. A larger candidate budget
preserves the previously accepted generated prefix. An explicit stone uses
its authored local offset, size and attitude; an unsupported authored pose
or a missing required terrain sample reports an error. The heuristic does
not predict trajectories, conserve detached rock volume or find undersides
of overhangs. Use the [two-bank example](../examples/rock/README.md#move-a-named-rockfall)
to inspect the same recipe on different terrain.
