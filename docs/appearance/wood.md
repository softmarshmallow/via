# A3 · Inside the grain

[Research plan](plan.md) · [Wood structure](foundations.md#wood) · [Supplied walnut](workflows.md#supplied-walnut)

*The photographs are linked at their sources. The side-by-side reference sheets remain in the local study.*

**Material study for visual review · 2026-12-17.** Follow one growth ring
(나이테) from the long side of a pine block to the end. Where does it go
when we tilt the saw?

## Three views of real wood

Romeyn B. Hough mounted actual slices of wood in
[*The American Woods*](https://www.lib.ncsu.edu/specialcollections/forestry/hough/index.html).
Each left column shows cropped sections from a card digitised by NC State
University Libraries. The middle column shows Blender sections in the
same directions. On the right is a solid block under studio light.

Read the samples from top to bottom. The **face** runs roughly tangent
to the rings (접선단면). The **radial** cut runs along a radius
(방사단면). The **end** cuts across the fibres (횡단면).

**[Black walnut](https://www.lib.ncsu.edu/specialcollections/forestry/hough/vlgimage/plate_35.jpg).**
The boundary between darker heartwood (심재) and paler sapwood (변재)
forms an arch on the end. The simulated arch has heavier rings and the
long face has a softer boundary than the specimen.

**[Red pine](https://www.lib.ncsu.edu/specialcollections/forestry/hough/vlgimage/plate_19.jpg).**
The long side is the easiest place to start tracing a band. The model
has more even spacing and a rounder knot than the real slice.

**[White oak](https://www.lib.ncsu.edu/specialcollections/forestry/hough/vlgimage/plate_38.jpg).**
Look for the fine rays (방사조직) crossing the rings on the end. They
stand out more clearly on the card. The simulated bands of pores form
more regular rows.

**[Bird’s-eye maple](https://www.lib.ncsu.edu/specialcollections/forestry/hough/vlgimage/plate_07b.jpg).**
The eyes are clearest on the broad face. The radial view picks up ripples.
The real specimen has sharper curls and more variation between eyes.

Each procedural sample covers 56 × 22 mm. I chose the three positions
independently in each virtual log. The pine and oak end samples turn a
quarter turn to follow the cards. The card crops guide colour and pattern
by eye. The measurements apply only to the renders.

## Tilting the saw

![Red pine at 0, 45 and 65 degrees from square with the exposed cuts at one scale](../reports/appearance/wood-cut.webp)

Start with a **100 × 56 × 24 mm** block. Keep the lower edge of the cut
fixed and move the top edge back. The lower row looks straight at the
resulting faces at the same scale. The red bands spread out as the cut
runs farther along the fibres. Follow the lowest arch where it meets
the bottom edge in each picture.

| Angle from square | Top edge moves back | Distance up the cut |
|---|---:|---:|
| 0° | 0 mm | 24.0 mm |
| 45° | 24.0 mm | 33.9 mm |
| 65° | 51.5 mm | 56.8 mm |

The cut length is the thickness divided by the cosine of the angle.
This predicts the extent of the new face. The path of an individual
ring also depends on the shape of the growth layer inside the block.

## Planing the top

![Top faces of walnut and maple after removing zero, four and eight millimetres](../reports/appearance/wood-depth.webp)

At 4 mm the walnut exposes a dark band around a pale patch near the knot.
At 8 mm the dark area covers most of the board. In the maple model I
gave the small distortions a limited depth. Many eyes fade by 8 mm.
How deep those marks run in a particular tree is unknown.

## What determined the result

I chose solid wood, the grain direction, the position of the log centre,
ring spacing and local features. Each cut samples the same pattern at
positions in the original wood. The approach draws on
[Liu and colleagues’ solid wood study](https://www.cs.cornell.edu/projects/wood/simulating_the_structure_and_texture_of_solid_wood.pdf#page=2).
The four materials contain no photographs.

Blender 5.3 Cycles rendered the blocks with a satin finish and rounded
edges. The specimen comparisons include estimated end darkening. The
angle and depth sequences omit lighting, edge rounding and face-dependent
colour so the grain is easier to follow. The local gallery has 14 angles
and nine depths per wood. Reopening the Blender file and rendering the
45° pine section reproduced the same pixels.

For a fixed board with a small visible end, an artist can still use
separate face and end images. The solid pattern earns its extra work
here when the next cut needs to uncover related grain. This study leaves
veneer, moving fibre highlights, editing cost and game export open.
