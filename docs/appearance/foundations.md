# A1 · What changes when a material is cut

[Appearance plan](plan.md) · [Ledger](ledger.md) · [A2 · Existing workflows](workflows.md)

**Research note · 2026-12-17.** A cut through marble reveals another part
of a pattern. A cut through timber also changes how the face meets the
fibres. A thick glass base can look darker even when the material is
identical throughout. These differences change what it is useful to ask
an artist for.

| Subject | Decision to make once | What construction can supply | What to judge under light |
|---|---|---|---|
| [Marble](#marble) | Which pieces came from one block and how the pattern sits in it | Position of each cut in that block, including lost material | Whether the polished pieces read as a pair |
| [Wood](#wood) | Solid or faced, direction of grain and scale of the pattern | Where and at what angle the face cuts the fibres | Whether the surface and the moving highlight agree |
| [Glass](#glass) | Body tint or a surface treatment, clarity and intended viewing distance | Inner and outer surfaces, dimensions and openings | Reflection, distortion and depth of colour |

The observations below come from published work. The numerical examples
are calculations on paper. The comparisons are proposals for review.
No materials were generated or rendered.

## Marble

**A line ending at a saw cut need not start at the same height on the
other side.** First ask how much stone was removed.

### Evidence

[Wex et al. (2014)](https://www.sciencedirect.com/science/article/pii/S0191814114001448)
studied 40 marble wall panels from a Roman house in Ephesos. The panels
were successive slices of one block. Tracing the folded layers across
the series let the authors reconstruct the internal folds. A single
section was insufficient to recover their three-dimensional orientation.

[Passchier et al. (2021)](https://www.sciencedirect.com/science/article/pii/S2352409X21002042)
reconstructed the order of those slabs and the material removed during
sawing and polishing. The installation used neighbouring slices opened
out like pages, a practice called **bookmatching** (무늬 맞대기).
The studies concern folded layers in one particular stone. They do not
give a universal shape or spacing for marble veins.

### A cut to reason about

Imagine a single sloping band in a small block. Measure depth from the
centre of the saw path and height from the original base. At depth zero
the band crosses at 20 mm. It rises 0.5 mm for every millimetre of depth.
Choose a 2 mm saw cut for this example. Its width is the **kerf**
(톱날이 제거한 폭). Ignore polishing here.

| Face | Depth in the original block | Height of the crossing |
|---|---:|---:|
| First piece | −1 mm | 19.5 mm |
| Second piece | +1 mm | 20.5 mm |
| Second piece after trimming another 4 mm from that face | +5 mm | 22.5 mm |

With the pieces back in their original orientation, the first pair of
faces differs by 1 mm. That difference is expected. Moving either piece
across the room should leave the crossing fixed on that piece. Recutting
the second piece moves the crossing 2 mm on its new face. Opening the pair
like a book changes which way each face is viewed.

This is a deliberately simple band with an exact answer. It helps separate
three mistakes that look similar in a still image.

- **The pattern slides when the piece moves.** Check whether the pattern
  is fixed to the room.
- **The pattern stretches when the cut moves.** Check whether its size was
  tied to the new bounds of each piece.
- **Every cut shows the same face.** Check whether the recipe samples any
  depth at all.

### Artist's choice

For a finished pair seen frontally, place two supplied slab images or
mirror a single image for a deliberate decorative match. That is a useful
and inexpensive result. A single image leaves the hidden interior
underdetermined. If an artist wants a plausible continuation, label it
as an interpretation.

For repeated cuts, try one pattern in the original block with scale and
orientation chosen by the maker. A bent band is enough to test the
relationship. Simulating geological formation adds no evidence to this
edit. Use two unrelated blocks of the same stone as a control. Matching
material names alone should never force matching markings.

**Next comparison** — [Keep the block in the authoring file](workflows.md#procedural-marble).
Compare the crossings before shading. Then judge whether the difference
is worth preserving at play distance.

## Wood

**The artist decides whether the piece is solid.** A walnut label and
the outer dimensions cannot tell us whether to expose end grain, a core
under veneer or an applied edge strip.

### Evidence

The USDA Forest Products Laboratory's [Wood Handbook, chapter 3, planes
of section](https://www.fpl.fs.usda.gov/documnts/fplgtr/fpl_gtr282.pdf#page=78)
distinguishes three views through the same structure. A transverse cut
(횡단면) crosses the grain. Radial (방사단면) and tangential (접선단면)
cuts both run lengthwise, respectively through the radius and tangent
to a growth layer. Grain direction alone leaves the position and curvature
of the growth layers undetermined.

[Liu et al. (2016), figure 2](https://www.cs.cornell.edu/projects/wood/simulating_the_structure_and_texture_of_solid_wood.pdf#page=2)
compare a carved block and a veneered one. Their model represents rings,
pores, rays and growth distortion throughout the wood. It can derive fibre
direction from the same distortions. This is a rendering precedent. It
does not imply that an artist needs to expose every anatomical parameter.

[Marschner et al. (2005)](https://www.cs.cornell.edu/~srm/publications/SG05-wood.html)
measured samples of finished wood. A distinctive moving highlight comes
from light scattered by fibres beneath the surface. A painted streak can
stay in the right place on the object and still respond incorrectly when
the light moves.

### The smallest useful approximation

Take the scale of [Cinder 4's top](ledger.md#via-evidence), 146 mm square
and 7 mm thick. The 42 mm interval controls how often the image repeats.
The drawing provides no measured ring spacing, log centre or cutting
history. Consider a separate board of those dimensions for the following
comparison.

| Artist's intention | Start with | Where it fails |
|---|---|---|
| Walnut veneer with a finished edge | A supplied image for the face and a chosen edge treatment | A cut deeper than the veneer needs a decision about the core. |
| Solid board with a straight crosscut | Long grain at a fixed scale and a separate end-grain image | A named ring may stop at the corner. An oblique cut or a rounded return exposes the mismatch. |
| Solid board with repeated carving | One pattern through the stock, with a chosen ring orientation and offset | Simple regular rings can look mechanical. A colour pattern alone cannot reproduce the moving fibre highlight. |

First trim the board across the grain. Then angle the cut, rotate the
finished board and restore it. Track a recognisable band over the corner
in unlit colour. Its location in the surviving wood should stay fixed.
Its apparent width on an oblique face can change with the cut. Scale in
the stock and apparent spacing on every face are different tests.

Next hold the geometry and mapping fixed and move a light. A stationary
painted glint points to the image. A highlight moving in the wrong direction
calls for investigating the material and renderer. Preserve the simple
image if the edge is too small to read in play.

**Next comparison** — [Supplied walnut](workflows.md#supplied-walnut)
against the same coordinate technique as the marble. Judge the artwork
and the extra editing work independently.

## Glass

**A coloured coating and a coloured body make different predictions.**
Thickening the base of an empty bottle is a way to distinguish them.

### Evidence

SCHOTT's [BG39 data sheet, page 15](https://www.schott.com/-/media/project/onex/products/o/optical-filter-glass/downloads/schott-datasheet-collection-filter-en_112019.pdf?rev=766d730fb2ac41fd82165f3f74ee7ae3#page=15)
gives guaranteed bounds at a reference thickness of 1 mm for a coloured
optical filter. **Internal transmittance** (내부 투과율) concerns the
fraction of light that travels through the material, excluding losses at
the surfaces. For the same homogeneous glass at a fixed wavelength,
[SCHOTT's conversion on page 2](https://www.schott.com/-/media/project/onex/products/o/optical-filter-glass/downloads/schott-datasheet-collection-filter-en_112019.pdf?rev=766d730fb2ac41fd82165f3f74ee7ae3#page=2)
raises that fraction to the ratio of the new path length to the reference
length. Doubling the path squares the fraction.

| Wavelength | 1 mm, manufacturer bound | 2 mm, calculated bound |
|---|---:|---:|
| 514 nm | At least 93% | At least 86.49% |
| 633 nm | At most 30% | At most 9% |

These are bounds for two wavelengths in a filter glass. They illustrate
why the colour can change with depth. They cannot be used as two display
colour channels or as measured values for a perfume bottle.

### What to isolate

[Reflection and refraction](https://www.pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission)
depend on the interface, angle and refractive indices. [Absorption
(흡수)](https://www.pbr-book.org/4ed/Volume_Scattering/Volume_Scattering_Processes)
acts along the path inside the glass. A curved wall bends the ray. The
length through glass can differ from a perpendicular thickness measurement.
In an empty bottle the air gap between walls contributes no glass thickness.

| One change | Hold fixed | What it helps distinguish |
|---|---|---|
| Raise the inner floor to thicken the base | Outer shape, glass properties, camera, lighting and background | More glass along some paths versus a tint painted at the base |
| Move the camera | Shape, material and light | View-dependent reflections and distortion versus a fixed highlight |
| Roughen the outside | Glass body and dimensions | A frosted interface versus a cloudy interior |
| Replace the body tint with a surface tint | Silhouette and one chosen reference view | Whether the simpler finish remains adequate from a second view |

Use a plain tint for a small distant bottle if it reads correctly. For a
close view, compare a transmitting surface and a volume with the same outer
shape. A thickness image can approximate the path in a real-time renderer.
It can fail at a curved base, a grazing angle or two overlapping walls.
Keep the source dimensions and the host's lighting separate from any
artist-painted correction.

**Next comparison** — [Glass delivery](workflows.md#glass-in-a-viewer).
Check that the viewer reads the intended material before judging the
geometry or painting stronger colour into the source.

## What this changes for the study

The common question for wood and marble is **where a surviving point was
in the uncut piece**. A finished prop may only need the resulting image.
The artist making another cut needs the source of that relationship. For
glass the useful inputs are the boundary, scale and intended optical
behaviour. A general pattern generator would not answer that question.

These are reasons to compare existing workflows. They establish neither
the amount of work saved nor a need for a shared Via facility.
