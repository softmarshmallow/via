# Dune fields

An authored sand thickness, in metres, over a world's own ground. The construction
is ours. It depicts a family of forms, without modelling transport, migration,
conservation of sediment or the response of wind to the underlying relief.

```python
from lib.land.dunes import DuneField

sand = DuneField(seed=23, supply=0.18, wind_to_deg=90)
initial_m = sand.thickness(east_m, north_m)
```

Use absolute coordinates on both sides of a tile boundary. The field continues
past every crop. Zero thickness exposes the original ground exactly. A world
chooses its own terrain composition, material and post spacing.

1. Project onto the downwind axis and its left normal, about each fixed site.
   The bearing is **toward** travel, clockwise from north in 45 degree steps.
   Changing it rotates the sand alone. A seed is an integer.
2. Stagger sites on an 84 m east by 64 m north lattice. Each site's
   signed indices and seed name its displacement, scale and unequal horns.
   A crop neither seeds nor clips a site. Neighbouring sites can contribute
   even if their crests lie outside the crop.
3. Across each site the crest bows downwind on both sides, losing height
   toward the tips. Upwind the sand rises from a soft toe over several crest
   heights. The centre's slip-face grade is 0.63 at supplies of 0.18 and up.
   An estimate of the crest tangent lengthens the lee run toward the horns.
   This moderates the transverse grade without guaranteeing an angle of
   repose on the complete surface.
4. Supply is a dimensionless control in [0, 1]. At 0.18 the crescents are
   mostly isolated. At 0.65 the same sites broaden across the wind until
   adjacent flanks intersect as scalloped barchanoid ridges. In each transverse
   band (64 m pitch for north or south, otherwise 84 m),
   combine overlapping crosswind sections *before* drawing the faces. The
   squares of local crest height weight the downwind crest position,
   lee run correction and toe length. The fourth root of the sum of fourth
   powers of local height sets the saddle height.
   This keeps one lee break through a junction. Separate bands meet by their
   higher envelope. The site-specific bend tightens toward each horn. The
   two reaches and the shoulder curvature vary independently. Below 0.18,
   scale the envelope by a smoothstep from bare ground at zero to full
   height at 0.18. Crest heights increase with supply. Thickness at an arbitrary point need not
   increase because the horns spread outward, moving the lee face.
5. `spacing_m` sets the mean east-west site interval in metres (default 84).
   Scale all three dimensions about the world origin by `spacing_m / 84`,
   preserving section grades, seed and relative spacing.

## Summit and brink

The summit is the high point of a downwind section. The brink is where the
steep slip face starts. Choose their separation with `brink_offset_ratio`,
a finite number in [0, 4]. Zero (default) keeps the sharp, coincident break.

```python
sharp = DuneField()
wide = DuneField(brink_offset_ratio=2.1)
```

In the initial envelope take the joined section height H before any low-supply
fade. The downwind span B equals H times the ratio. This shortens the shoulder
toward both horn tips and gives a saddle one continuous brink. The summit stays
in place. Ease the last half-span of the upwind rise (at most a quarter of the
rise length) to a horizontal tangent. From the summit to the brink the surface
drops by `0.055 * B * (distance / B)²` metres. The grade thus grows from zero
to 0.11, then breaks to the usual tangent-corrected slip face from that lower
height. The extended footprint can meet another band's windward toe.

At the example's default spacing, the section through (131.0625, 92.25) has
a 5.7644 m summit. Ratios 0.25 and 2.1 give about 1.44 m and 12.11 m of
shoulder there. These are authored examples. Other sections scale locally,
and sampling, grade correction or burial can obscure a break.

Field surveys in [southern Morocco](https://www.sciencedirect.com/science/article/pii/S0169555X00000477)
and the [Salton Sea dune field](https://doi.org/10.1002/2013JF002867) record
different summit and slip-face positions. The section function and its
coefficients are authoring choices.

The morphological references are the National Park Service's
[Monitoring Aeolian Features and Processes, figure 5A](https://www.nps.gov/articles/aeolian.htm)
for the change in form with sand availability under one prevailing wind and
[Dune Types](https://www.nps.gov/grsa/learn/nature/dune-types.htm) for crescent
shape and horn orientation. The spacing, coefficients and supply values here
are authoring choices.

## Thin drifts and sampled faces

[Field Evidence for the Initiation of Isolated Aeolian Sand Patches,
figure 1b/e/h](https://doi.org/10.1029/2022GL101553) shows patches on
gravel in the Namib. We use the contrast of thin deposits and exposed
gravel as a reference. The shape function and numeric ranges are ours.

The analytic `thickness` is the initial envelope. Between high forms, compact
wind-aligned drifts put centimetres of sand on the gravel. The same world seed
names a separate stream of sites for the drifts. Overlapping patches with
mean site pitches of 42, 20 and 7 m along the wind connect and split the
streaks. A taper over the outer 40% of the windward run and the same distance
beyond the toe favours a veil there. Only their combined influence above a
threshold deposits a film, at most 58 mm at default spacing. Take the higher
of film and dune. Gaps expose bare gravel. Supply zero removes both.

Use the sampled, grade-corrected grid for terrain delivery.

```python
rows = sand.grid(east_m=0, north_m=0, step_m=0.5, cols=513, rows=513)
```

The origin is the southwest post and rows advance north. Each round inspects
the four right triangles around each interior post. Where the two edge differences
together exceed a grade of 0.635, contract both toward the highest elevation
of the three posts. Each post receives the largest requested lift for the
round. Twenty simultaneous rounds read forty extra posts on every side, then
discard the margin. A shared post on aligned grids thus sees the same inputs
when the coordinate arithmetic agrees (as with the half-metre example).
This is a local shaping rule that adds sand, with no sediment budget. Check the
resulting surface including the ground for steep slopes. The fixed pass count
does not promise a hard limit on arbitrary relief or at every resolution.

The `weather` step relaxes the whole bed by moving material between adjacent
posts along one axis at a time. Here the underlying ground stays fixed, and
the check combines both components of the sand gradient. For the example's
final grades, check the sum of the sand and gravel fields at all four
corners of each bilinear cell.

## Guided dune ridges

A long ridge can turn in plan while its crest stays high. The land library
separately describes the horizontal path of the crest and the sand height
along it. Windward and lee cross sections descend from that shared crest.
The construction is ours. Al-Masrahy and Mountney recorded the wavelength and
amplitude of along-crest sinuosity separately from dune height and spacing in
[their Rub’ al Khali surveys](https://doi.org/10.1016/j.aeolia.2013.06.004).
A guided ridge depicts a landform at an instant. Predicting its movement would
require wind and sediment transport over time.

```python
from lib.land.dune_ridge import DuneRidge

seeded = DuneRidge.meander(seed=7, height_m=22, relief_m=4)
# Alternatively, place the turns and the swells at independent stations.
ridge = DuneRidge(path=((0, 0), (60, 18), (160, -21), (230, 0)),
                  elevations=((0, 20), (130, 23), (230, 19)))
posts = ridge.grid(east_m=-60, north_m=0, step_m=1, cols=121, rows=231)
```

The path knots are `(along, cross)` in metres. Elevation knots are `(along,
height above bed)`. Both use the same origin and bearing. Local `along`
increases in the bearing direction, clockwise from north on the eight compass
headings. Positive `cross` points to the right. A ridge must be single-valued
across its bearing. `crest_point(along_m)` gives the corresponding world
easting, northing and sand thickness. The bed underneath belongs to the world.
One way to taper an authored end is to place a zero height there. Otherwise
its last height and cross offset continue past the last knot. The first end
works the same way.

`left_run` and `right_run` set the horizontal run per metre of height for the
two sides. The asymmetric profile rounds the left toe. A sampled smaller
sand field can be supplied as `background` to `grid`. It contributes its full
height at the toe and fades toward zero on the primary crest. A background
which rises above the primary ridge can form a separate summit. The final
walkable surface, including the bed, is the one to check. At successive
stations along a bend, compare the crest with samples taken to both sides of
its local tangent. Inspect both the extracted line in plan and its silhouette
from ground level. Natural saddles can stay in the crest.

`DuneRidge.meander` alternates turns with seed-dependent reach. Its origin
sets the phase and its wavelength sets the separation of successive turns on
the same side. Vary these between neighbours. For a ground made of several
sand fields, `grade_limited(posts, step_m, passes=20)` returns a copy after
the sampled-face corrections described above. Tiled callers supply a halo of
two posts per pass on each side before cropping. Inspect the final grade;
the pass count limits the operation's reach on steep input.

## Wind ripples

Wind ripples are small crests and troughs on a loose sand surface. A host
samples an optional signed relief in metres at absolute world coordinates.
The same seed, wind bearing and location yield the same relief on neighbouring
tiles. `spacing_m` sets the nominal gap across the crests. `amplitude_m`
controls the relief, and a host-supplied strength between zero and one can
leave some sand smooth. The shape construction is ours. Wind-tunnel and
field observations by [Andreotti, Claudin and Pouliquen](https://doi.org/10.1103/PhysRevLett.96.028001)
provide a reference for the pattern. These authoring values specify a static
surface rather than predicting sediment transport from a wind speed.

```python
from lib.land.wind_ripples import WindRipples

ripples = WindRipples(seed=23, wind_to_deg=90)
height_offset_m = ripples.relief(east_m=8.0, north_m=3.0, mask=0.8)
```

The wind bearing is clockwise from north in 45-degree steps, in the same
convention as `DuneField`. The defaults are 0.255 m spacing and 0.005 m
amplitude. At full strength the signed height lies between minus and plus
the amplitude. A warped asymmetric wave supplies neighbouring crests. At
seeded locations, one crest divides around a saddle. The shorter arm can
fade back into the trough or rejoin the parent. The construction uses
absolute positions on either side of a tile boundary.

`grid(east_m=..., north_m=..., step_m=..., cols=..., rows=...)` samples
south to north, each row running west to east. Both `grid` and `relief`
use only Python's standard library. For dense previews, the
[example adapter](../examples/dunes/ripple_batch.py) extends `WindRipples`
with `PreviewRipples.samples(east_m, north_m, mask=1.0)`. It accepts
broadcastable NumPy coordinates and strengths. It must match the scalar
field at each post, including where adjacent preview tiles overlap.

Use the high-frequency relief at a sampling rate appropriate to its spacing.
A fine near mesh can cast and receive its own shadows. A renderer can derive
normals from the same field farther away and filter out unresolved waves.
Camera motion changes the sampling footprint, not the position of a crest.
Keep these small features off a coarse terrain height grid. Evaluate the
large-scale bed independently, so an optional material treatment cannot
move a navigable crest or introduce a step in collision.
