# A8 · What can an appearance calculation establish?

**18 December 2026 · Primary-source study for [decision 02](rfc.md#decision-02--how-far-should-via-go) · Later decision in [R87](rfc.md#ratified-scope)**

A studio wants its own stone shader to respond when a builder raises a
canopy. The answer it can check is **which of the chosen paths to the sky
are open at each point**. It can use that answer for fresh rain, keep
yesterday's spill and leave the compass clean. Those are three decisions
with different sources of evidence.

[Ledger](ledger.md) · [Visual comparisons](synthesis.md) · [Removal tests](authoring.md) · [Game delivery](delivery.md)

## Classify the claim before the material

Graphics research gives us two useful starting points.
[Wong, Ng and Heng](https://ttwong12.github.io/papers/imperfct/imperfct.html)
use geometric information and artistic controls to vary the tendency for
surface imperfections, then add irregular detail. [Lu and colleagues](https://graphics.cs.yale.edu/publications/context-aware-textures)
relate observed texture changes to context and transfer them to other
objects. Their examples include mechanical, chemical and biological changes.
An effect can have a physical cause and still use an artist's approximation.

We use **two questions**. Which phenomenon changes the object? What kind
of evidence supports this particular output? The following distinctions
are our synthesis for Via. They are neither a universal academic taxonomy
nor a ranking of visual quality. A painted patch can be the best answer.

| Kind of claim | Example | How to judge it |
|---|---|---|
| Declared or observed input | The artist marks a past installation. A photograph records this particular panel. | Trace the source, time and registration. An omitted history is unknown. An explicit clean panel is a choice. |
| Geometric result (기하량) | A ray intersects a supplied triangle. A footprint transforms into a panel's coordinates. | Check units, frames, selected surfaces, boundary conventions and numerical tolerance against a known construction. |
| Numerical estimate (수치 추정) | Curvature fitted over a neighbourhood, or visibility estimated from sampled directions. | State the target quantity and sampling rule. Change mesh density or sample count and compare against a reference. |
| Physical or empirical model (물리·경험 모델) | A prediction of absorbed moisture or a relationship fitted to measured rain. | Specify units, material, initial and boundary conditions, calibration range and independent observations with errors. |
| Artistic approximation (시각적 근사) | Darken exposed areas, scuff a chosen ring or leave moss out of lettering. | Judge the intended edit at viewing distance. Check exclusions, stability and ease of correction. A value of 0.6 may simply mean a blend weight. |

A deterministic formula can fall into any of the last four rows. A
finite weighted sum can be exact for its stated directions and a poor
estimate of the actual weather. The difference matters when someone
else uses the result for a purpose we did not anticipate.

## One calculation with three meanings

In [A6](authoring.md#can-via-already-supply-the-placement-facts) the build
gave positions, rotations and box dimensions. The author identified the
pairs of pads and covers, the receiving faces, image mapping and direction
weights. Each rectangular cover spanned its pad's depth.

1. **Geometry.** From a point on the pad, look toward the cover. For a
   vertical gap of *h*, test horizontal offsets of −0.096*h*, −0.048*h*
   and zero in the drawing's local frame. Raising the gap from 2.50 to
   3.75 m changes the offsets from (−240, −120, 0) to (−360, −180, 0) mm.
2. **Conditional result.** Sum the weights of the open paths and divide
   by four. The weights are 1, 2 and 1. Blocking only the middle path
   leaves 0.5 open. This is a dimensionless fraction of the declared
   directions by weight. It says nothing about millimetres of rain.
3. **Finish.** The study darkened exposed stone, retained the spill source
   and protected the compass. A studio could use the fraction to change
   roughness alone. That alternative has yet to be tested.

**What we checked.** Three projected rectangles reproduced all ten masks.
After the slide, lifting the cover kept average exposure at 50% while
69,120 colour pixels changed. Removing the spill changed 106,398 pixels
with the same placement build ID. All 25,448 compass pixels stayed fixed.
A single average loses location. Current placement loses the distinction
between the two histories. Agreement between calculations checks the
projection on these boxes. No rainfall was measured.

## Physical mechanisms and practical limits

Each comparison below connects a primary source to an edit. The last
column describes the work needed to support a stronger claim. These are
proposed checks unless a linked Via study records the result. The papers
supply evidence and methods. We did not reproduce their experiments.

### Construction, shape and visibility

| Phenomenon and primary evidence | What the artist and construction can supply | Cost and useful check |
|---|---|---|
| **Sections through a solid.** [Liu et al.](https://www.cs.cornell.edu/projects/wood/) model growth rings, pores, rays and fibre orientation in wood. [Serial marble panels from one block](https://www.sciencedirect.com/science/article/pii/S0191814114001448) let researchers reconstruct folded bands in three dimensions. | Choose the timber or stone, orientation and scale. A cut samples that chosen interior. One face photograph leaves many possible interiors. In [walnut](walnut.md#updating-just-the-end) a fresh end image worked well for a fixed cut. [Marble](marble.md#a-fresh-cut) showed why another cut can favour a solid. | Retain the original stock frame through a turn and account for the saw width. Compare adjacent sections after a second cut. Supplying the interior is extra work for a final beam. |
| **Shape and curvature (곡률).** [Rusinkiewicz](https://pixl.cs.princeton.edu/pubs/Rusinkiewicz_2004_ECA/curvpaper.pdf) estimates bending from sampled triangle meshes. A face orientation and curvature over a region answer different questions. | A known joint, distance to a selected rim or face normal can locate detail. A rounded edge may remain pristine. [The dial](metal.md#moving-the-contact-path) admits different rub paths. | Direct dimensions are cheap when the drawing has them. A mesh estimate needs a physical neighbourhood and treatment of seams. Compare a plane and a cylinder at two mesh densities before using it for edge accents. |
| **Occlusion (차폐).** [Woop et al.](https://jcgt.org/published/0002/01/05/paper.pdf) address ray hits at triangle boundaries. [McGuire](https://research.nvidia.com/publication/2010-06_ambient-occlusion-volumes) aggregates visibility for ambient shading. | Declare which surfaces block and from which directions. Ambient light, a sun shadow and slanted rain weight different directions. [The ledge](ledges.md#rain-and-shade) separates them. | Rectangle projection sufficed on the pads. General tests grow with receiver samples and directions. Check seams, thin or open roofs, self-intersections and misses before promising arbitrary geometry. |
| **Folding and residual deformation.** [Irawan and Marschner](https://www.cs.cornell.edu/~srm/publications/TOG12-cloth.html) relate measured cloth reflection to weave and fibres. [Gong et al.](https://drhewang.com/pages/PersistentWrinkles.html) model persistent wrinkles. [Bovine leather measurements](https://scijournals.onlinelibrary.wiley.com/doi/10.1002/jsfa.7392) show differences in fibre packing. | A rest surface carries [woven threads](fabric.md#across-a-fold) or a saved scratch through a bend. A current bend can guide a colour change on [leather](leather.md#inside-and-outside-the-bend). Cloth results alone cannot predict leather colour or a permanent crease. | Keep correspondence to the flat piece. Unbend and compare moving detail with retained marks. Predicting permanent change also requires loading history and a material model. |

### Contact, damage and coatings

| Phenomenon and primary evidence | What the artist and construction can supply | Cost and useful check |
|---|---|---|
| **Human contact and wear (마모).** [ContactDB](https://contactdb.cc.gatech.edu/index.html) measured hand contact for particular tasks. [Archard and Hirst](https://doi.org/10.1098/rspa.1956.0144) tested unlubricated sliding pairs. [Aghababaei et al.](https://www.nature.com/articles/ncomms11816) modelled smoothing versus debris formation. | A prior plate can locate a protected patch. Handling, force, sliding and duration require other evidence. [The radio](authoring.md) kept the same mark with a traced decal or saved back faces. | A stored outline is enough for a flat seat. Compare moving before and after use at an identical destination. Predicting actual lost material needs measured contact conditions and wear data for the pair. |
| **Cracks, chips and separation (박리).** [Bosco et al.](https://research.tue.nl/en/publications/moisture-induced-cracking-in-a-flexural-bilayer-with-application-/) analyse cracking and detachment in a coated layer. [Porcelain glaze measurements](https://www.jstage.jst.go.jp/article/jcersj1950/85/986/85_986_487/_article/-char/en) relate stress to fine cracks. [Lefebvre and Neyret](https://www-evasion.imag.fr/Publications/2002/LN02/bark.pdf) model growing bark for graphics. | Declare the layer order and damage. A scratch may cross only the [lacquer](chest.md), while a [broken rim](ceramics.md#what-the-rim-loses) or [peeled bark](bark.md#under-a-loose-edge) changes the outline. Similar patterns have different causes. | First compare a colour mask with a changed silhouette at play distance. A fracture prediction adds material properties, stresses and loading. A drawn chip needs none of those measurements. |
| **Patina and corrosion (부식).** [Goidanich et al.](https://pubmed.ncbi.nlm.nih.gov/22051551/) compared copper and brasses at different sites. [Dorsey and Hanrahan](https://graphics.cs.yale.edu/publications/modeling-and-rendering-metallic-patinas) control coating, erosion and polishing for graphics. | The artist chooses alloy, finish, exposure story and cleaning on [metal](metal.md#wear-and-oxidation). A bright rubbed spot can coexist with a dull coating. | Preserve separate polishing and oxidation choices. An age or corrosion-rate claim requires environment, time and evidence for that alloy and treatment. |

### Exposure, transport and growth

| Phenomenon and primary evidence | What the artist and construction can supply | Cost and useful check |
|---|---|---|
| **Wind-driven rain.** [Ge, Chiu and Stathopoulos](https://spectrum.library.concordia.ca/id/eprint/986029/) measured façade wetting with a retractable overhang. Wind speed and direction affected protection. | A builder can choose incoming directions for the [platform](authoring.md#removing-the-shelter-calculation). Façade observations do not calibrate a horizontal pad. | Declare weights and vary height as well as position. To report collected water, compare with measurements for the actual orientation and weather. |
| **Runoff and deposits (표면 유출·퇴적).** [Dorsey, Pedersen and Hanrahan](https://graphics.cs.yale.edu/sites/default/files/dorsey_flow.pdf) model transport, washing and staining. [Hsu and Wong](https://ttwong12.github.io/papers/dust/dust.html) use inclination and other cues for visual dust. | Downhill direction can suggest a route. Supply, absorption and the transported material influence whether a streak cleans or stains. [Ledge streaks](ledges.md#rain-and-shade) were chosen. | A painted path costs little. A transport model must handle incoming and lost material, pooling and time. Test a dry source and a closed basin. |
| **Moisture retention.** [Künzel](https://www.ibp.fraunhofer.de/content/dam/ibp/en/documents/Publikationen/Dissertationen/hk_dissertation_etcm45-30731.pdf) models heat and moisture transport with material properties and changing conditions. | The same shelter can cover dry stone or yesterday's saturated stone. The [entrance](entrance.md#shift-the-overhang) separates old stains from the latest shower. | A chosen dampness mask serves the picture. Predicting moisture needs initial water content, storage, transport and drying over time. Compare differently wetted samples under identical present cover. |
| **Moss coverage.** [Building substrate experiments](https://www.sciencedirect.com/science/article/pii/S0360132320300664) identified water retention and distribution as limits. [Stone and mortar observations](https://www.tandfonline.com/doi/full/10.1080/00393630.2021.1892430) also show moss can alter moisture behaviour. | [Oak grooves](bark.md#which-grooves-stay-bare) and [carved letters](ledges.md#protecting-the-inscription) can guide or exclude an artistic patch. Shelter alone cannot establish occupancy. | Keep approved patches when the roof moves. Estimating growth would require site observations and elapsed time. A protected inscription remains an artistic requirement. |

### Light and delivery

[Schott's optical glass data](https://www.schott.com/-/media/project/onex/products/o/optical-filter-glass/downloads/schott-datasheet-collection-filter-en_112019.pdf?rev=766d730fb2ac41fd82165f3f74ee7ae3#page=2)
describe internal transmittance (내부 투과율). At one wavelength, doubling
a uniform absorbing path squares its internal transmittance. This excludes
the interfaces. [Walter et al.](https://www.cs.cornell.edu/~srm/publications/EGSR07-btdf.pdf)
compare measurements and a model for rough refraction. Construction can
supply a [thicker glass base](glass.md#changing-the-base). The actual path
depends on the incoming ray and interfaces. A colour baked from one view
will need a second view and light to reveal its limits.

[A7](delivery.md#two-placements) checked opaque colour images in Godot.
It did not test glass, a custom studio shader or delivery of a separate
condition map. Lighting, sampling and the cost of distinct finishes still
need checking for the intended game.

## What this changes for Via

A useful candidate for independent reuse is a reproducible **spatial
answer** with a stated meaning. An artist could discard every Via colour
choice and keep that answer. A second artist could discard the calculation
and keep a supplied finish. Both paths matter.

Before treating such an answer as maintained, compare a second consumer
using its own finish with the plain drawing, image or local calculation.
Change scale, placement and history independently. Check whether the
consumer can reproduce the meaning, what repairs return on removal and
what reaches the game. A published method alone settles none of those
product questions. See the [responsibility matrix](rfc.md#decision-matrix).
