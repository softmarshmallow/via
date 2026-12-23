# Carved stone ledges

**A3 · Blender study for review · 2026-12-18**

[Appearance ledger](ledger.md) · [Research plan](plan.md) · [Moss on bark](bark.md#which-grooves-stay-bare)

The best place to look is the right edge of the **V**. After the copper
roof slides over the right ledge, the shadow changes at once. The streaks
beside the letter and the moss above it stay put. Whether they persist
or fade depends on the history the artist wants.

## Moving the overhang

Two instances of the same limestone relief sit 480 mm apart. Each is
420 mm wide and projects 178 mm. The 496 mm wide roof sits 233 mm above
the top. The sun, camera and ledges stay fixed as the roof slides.

![Left roof, moved roof, first shower and a later interval](../reports/appearance/ledges-move.webp)

1. **Before.** The roof has sheltered the left stone for a while. The
   artist assumes the right one has stayed damp enough for moss.
2. **Move.** The 27 roof parts slide 480 mm to the right. All 33,250 tufts
   on the right retain their positions and colours. Cycles changes the
   light reaching them.
3. **Shower.** With the roof still on the right, fresh water darkens the
   newly exposed left stone and changes its reflections. The old stains
   still belong to the right stone.
4. **Later.** The artist gives the left ledge new streaks and scattered
   growth. The original right clumps take on a browner tint. This choice
   assumes a drier spell under the roof. A damp, shaded site could keep
   them green.

[Slide the roof over fresh stone and a fixed stain](../reports/appearance/ledges-clean.webp)
to see the light change without adding time. The staged scenes record
the intended offsets. Moving a Blender object by hand changes lighting
only. The exposure values and growth meshes are prepared separately.

## Rain and shade

![Open paths in blue, shelter in ochre, with a long stay at each of three roof positions](../reports/appearance/ledges-shelter.webp)

For this comparison the artist supplies seven equally weighted rain
directions. Geometry supplies the roof width, height and offset. At
each point along a ledge, project each direction to roof height and
test whether it misses the roof. The horizontal shifts are 0 and
approximately ±20, ±42 and ±75 mm. Each boundary softens over 10 mm.
This calculation treats the roof as a rectangle. It ignores brackets,
splashes, water coming off the roof and wind along the depth axis.

| Roof position | Open paths on left | Open paths on right |
|---|---|---|
| Left | 2.8% | 97.5% |
| Centre | 48.1% | 48.1% |
| Right | 97.5% | 2.8% |

These are averages across each ledge width for the assumed directions.
They say nothing about rainfall volume. Blue and ochre extend the values
down the face for inspection. The shader uses those values to weight
hand-placed runoff paths (빗물이 흐르는 길) and surface variation.
[One shower](../reports/appearance/ledges-rain.webp) shows those paths
before persistent marks appear. Lighting comes from a separate sun and
sky setup.

## Three histories

![The same overhang on the right, with three possible histories and matching close views](../reports/appearance/ledges-histories.webp)

The lower row keeps the right stone, camera and lighting identical.
From left to right the roof has just arrived, has been in place for
a while, or has always been here. Only the first two frames follow
one another. The third is a separate starting assumption.

[Follow the exposed stone](../reports/appearance/ledges-growth.webp)
from the first deposits to moss, then
[inspect the projecting edge](../reports/appearance/ledges-lip.webp).
The same local sites support the early tufts and the denser cushions.
The colour and roughness change on the top and front. The side faces
keep their original finish. No stage advances erosion or changes the cut.

## Protecting the inscription

![Moss in the cut, the artist's protected area in orange and the same cut kept clear](../reports/appearance/ledges-carving.webp)

The V-shaped grooves, diamonds and border are in the mesh. The deepest
cut is 6.83 mm. The artist can reserve the letter strokes and diamonds
with a margin that fades from 2.5 to 8.9 mm beyond their outlines.
That suppresses permanent staining and removes 2,772 tufts near the
carving in the exposed view. All other tufts use the same mesh in both
versions. The border and gaps between strokes can still weather. The
carving still catches shadow and can darken when wet.

## The simple finish

![One finish per ledge compared with shelter across the width of the stone](../reports/appearance/ledges-fixed.webp)

The top row assigns each whole ledge a dry or damp finish. It keeps the
drawn streaks and a flat green pattern. The bottom row adds the local
rain estimate and raised shoots. With the roof all the way to one side,
swapping two finishes communicates the broad effect. At the centre,
marking both ledges damp puts green under the sheltered inner ends.
An artist could paint a separate mask for that placement. A change of
roof position would require revisiting the mask if it describes present
shelter. A mask describing old stains can stay where it is.

![Flat stain and raised shoots at 336 by 210 pixels](../reports/appearance/ledges-small.webp)

At 336 pixels across the pair I would keep the flat finish for a fixed
background. It already shows which side was wet. For repeated edits to
partial shelter the width calculation saves redrawing a boundary. It
still needs a rain direction, a choice of past conditions and a decision
about which marks to preserve. The comparison changes both the coverage
rule and shoot geometry. It gives no independent cost or quality estimate
for either one.

## Photographs and limits

- [Moss on a Stone Wall](https://commons.wikimedia.org/wiki/File:Moss_on_a_Stone_Wall_-_geograph.org.uk_-_1213562.jpg)
  by Stuart Wilding · Geograph, [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/).
- [Moss on a dry stone wall](https://commons.wikimedia.org/wiki/File:Moss_on_a_dry_stone_wall.jpg)
  by P Smith, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
- [Moss growing in gravestone lettering, Brompton Cemetery, London](https://commons.wikimedia.org/wiki/File:Moss_growing_in_gravestone_lettering,_Brompton_Cemetery,_London.jpg)
  by John Cummings, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

The wall has broken patches above largely bare faces. The single cushion
has looser, brighter tips than our dense, regular shoots. The cemetery
stone shows how much of the grooves moss can occupy. The photographs
come from different sites and scales. They supply visual references
only. No photograph was used as a texture.

[Historic England](https://historicengland.org.uk/whats-new/research/back-issues/control-of-biological-growth-on-masonry)
connects moss with retained moisture. [Etyemezian and colleagues](https://www.nps.gov/articles/000/impingement-of-rain-drops-on-a-tall-building.htm)
studied how wind and rain affect delivery and washing on a limestone
building. [USGS](https://www.usgs.gov/faqs/how-does-acid-precipitation-affect-marble-and-limestone-buildings)
describes dark crusts on sheltered limestone in polluted air. The cleaner
sheltered finish is specific to this study.

[Wong, Heng and Ng](https://research.cuhk.edu.hk/en/publications/geometric-factors-for-modeling-weathering-texture-2/)
studied geometry in weathering textures. [Lu and colleagues](https://graphics.cs.yale.edu/publications/context-aware-textures)
related captured textures to their surroundings. Here the artist chose
the paths, sites and stages. We have no matched time series, calibrated
climate, growth rate or prediction of moisture.

## Checks and scope

Blender 5.3 Cycles on CPU, Open Shading Language, 12 samples per pixel.
The 43 scenes share one 407,281-vertex carved surface. Four small views
use 336 × 210 pixels and 39 use 960 × 600. Reopening the file confirmed
the same two instances and the roof offsets. The check rendered 41 scenes
directly, then reversed the slide and restored the exposure inputs to
recreate the starting dry view and rain diagram. All 43 results matched
the gallery PNGs pixel for pixel on the study machine.

The review uses prepared stills. The photographs, gallery and Blender
file stay outside Via. Only original render comparisons accompany the
notes. The study changes no Via interface, asset contract or runtime.
Independent uses, supplied masks, game delivery and editing costs remain
open.
