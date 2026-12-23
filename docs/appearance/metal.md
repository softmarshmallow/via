# A3 · Metal in use

[Research plan](plan.md) · [History and use](ledger.md#10-history-and-use) · [A brass plate on finished wood](workflows.md#a-brass-plate-on-finished-wood)

*The photographs are linked at their sources. The side-by-side reference sheets remain in the local study.*

**Material study for visual review · 2026-12-18.** On a bronze dial, rubbing
the raised letter E can expose bright metal while the space around it stays
green. Can we see what changed when we vary the surface layer and the
handling separately?

## Four metals

Read each row from left to right. A museum photograph shows the reference
surface. The next three pictures show an original compass dial with a
fresh finish, an aged finish and the aged finish after rubbing. The same
84 mm dial, camera and six lights serve all four metals.

**[Brass salver, 1100s](https://www.clevelandart.org/art/1980.179).**
The engraved salver has a muted gold surface. The dial has a warmer
yellow cast, especially along the rim. Small green patches interrupt
the brown tarnish.

**[Bronze mirror, Goryeo Korea, 1100s](https://www.clevelandart.org/art/1932.12).**
Look at the subdued green on the back of the mirror. The dial has a
more varied blue-green patina (녹청). The bright scale marks on the right
show where rubbing breaks through it.

**[Iron sword guard, about 1615–1868](https://www.clevelandart.org/art/1919.459).**
The guard has a dark, pitted surface. I made the red-brown rust patches
more conspicuous on the dial. The lower rim catches a sharp grey highlight
where the rubbing reaches the iron.

**[Silver tetradrachm, 297–281 BCE](https://www.clevelandart.org/art/1917.984.b).**
The coin has bright raised details against a dull grey field. The dial
has a more reflective rim and darker tarnish. The
[Canadian Conservation Institute](https://www.canada.ca/en/conservation-institute/services/conservation-preservation-publications/canadian-conservation-institute-notes/care-silver.html)
identifies silver sulphide (황화은) as the main component of ordinary
dark silver tarnish.

All four photographs are square crops of Cleveland Museum of Art
open access images (CC0). The original objects differ in size, lighting,
shape and history. Their appearance guided the colour and texture choices.
The render materials contain no photographs.

## Wear and oxidation

Compare the first two columns to see **abrasion (마모)** on bare metal.
Compare the last two to see the same rubbing path after the surface
has changed. The third column isolates the surface layer without rubbing.

The scratches on fresh bronze are easiest to see on the east point of
the star. Rubbing the aged bronze makes the letter and scale stand out
even at a distance. The low channel between the two ridges remains dark.

On silver, the polished rim was already bright. Look just inside the rim
for the narrow scratches and change in the reflection. See the
[whole dial in all four states](../reports/appearance/metal-states.webp)
to judge how much of that survives at a smaller size.

The [Canadian Conservation Institute’s metal examples](https://www.canada.ca/en/conservation-institute/services/care-objects/metals/basic-care-recognizing-metals-corrosion-products.html)
show several possible colours for copper alloys and iron. The study
uses different appearances for rust, patina and tarnish. None of the
settings represents a measured exposure time or identifies a particular
corrosion product from its colour.

## Moving the contact path

![The same bronze and iron dials rubbed on the left, left untouched and rubbed on the right](../reports/appearance/metal-contact.webp)

The **artist** chooses which side gets handled. The **shape** supplies
the heights and positions of the points, lettering and rim. For this dial
I used those measurements to favour the raised surfaces inside the chosen
area. Both sides have the same ridges. The shape alone cannot tell us
which hand reached them.

The **renderer** turns the changes in colour, metalness, roughness and
small surface slopes into reflections. Scratches and pits affect shading.
The mesh keeps its original silhouette. For one fixed prop, a painted
mark can already preserve a chosen grip. Nothing in this comparison
requires a shared wear tool.

## Review file

The local Blender 5.3 study uses Cycles on the CPU with Open Shading
Language. Each metal has nine combinations of three surface treatments
and three levels of rubbing, a left-contact comparison and four close
views. The gallery lets the viewer drag a dividing line across two renders.

Reopening the file verified the material assignments for all 56 scenes.
The rubbed bronze view reproduced the same pixels. Game rendering,
material export, physical metal loss and the cost of editing a painted
alternative remain open.
