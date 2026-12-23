# A3 · Paint and lacquer on a walnut chest

[Appearance ledger](ledger.md) · [Research plan](plan.md) · [Brass plate workflow](workflows.md#a-brass-plate-on-finished-wood)

*Selected views are included here. The full comparison sheets remain in the local study.*

**Visual study for review · 2026-12-18.** Move the ring pull from left
to right. Should the panel still show where it was? The artist decides
whether the fitting was ever installed. The old plate can supply an
outline if it sheltered the finish.

## Moving the brass pull

The top row changes the design before drilling. The bottom row assumes
the chest faded with the plate in place, then someone moved the pull.
Follow the shadow, the two holes and the little scrape below the ring.

![Blue paint with a 104 mm design change and the same move after use](../reports/appearance/chest-move.webp)

- **Artist.** Choose the finish, where damage occurs, what can fade and
  whether there was a previous installation. The two holes and the rub
  are explicit details of that history.
- **Model.** The 17 pieces of the fitting move 104 mm together. The old
  flat seat provides a 256-point boundary, about 78 × 46 mm. Only the
  backplate covers that shape. The dangling ring can touch the panel
  below it without protecting everything inside the ring.
- **Renderer.** The brass reflects its surroundings and casts a shadow
  at its current location. A shaded spot today tells us nothing about
  where a plate sat while the chest faded.

## The same position with different histories

All three columns use the same aged chest with the pull on the right.
On the left, it was first installed after the woodwork had aged.
The centre uses a soft oval for earlier protection. The right uses
the old plate boundary. Both add the same screw marks and rub.

![First installation on an aged panel, soft oval and plate outline on each finish](../reports/appearance/chest-masks.webp)

The oval takes a centre, two radii and a soft edge. It misses the pointed
ends. The other version reuses this particular flat plate's outline at
the old position and adds an uneven margin. It has a narrower, darker
rim, so the comparison also changes edge treatment. The oval was made
procedurally. A hand-painted decal could follow the outline just as
closely. Its authoring time remains unknown.

With either history in place, moving the current pull takes one horizontal
offset. The patch stays put. Restoring that offset needed no repainting.
Changing the earlier installation would also require moving the old
screw marks and rub. The study does not recover history from an imported
mesh or keep a record of edits automatically.

## Three finishes

| Museum photograph | What informed the study | Where the render differs |
|---|---|---|
| [Shaker blanket chest, The Met](https://www.metmuseum.org/art/collection/search/1996) | Muted blue across broad boards. The museum describes paint coats of slightly different tints. | The new blue is stronger, and the cream undercoat makes the chips easier to see. |
| [Storage case, The Met](https://www.metmuseum.org/art/collection/search/40272) | Handling reveals black under red on this example of Negoro lacquer. | The render has more uniform wear at the edges. It omits the cloth and deeper foundation of the example. |
| [Writing box, Cleveland Museum of Art](https://www.clevelandart.org/art/1969.124) | Gold decoration against glossy black. | The leaves and sun are original. The choice of a red undercoat belongs to this study. |
| [Korean inkstone box, The Met](https://www.metmuseum.org/art/collection/search/910552) | Red lacquer next to contrasting brass fittings. | The moving ring and its previous location are invented for this chest. |

The [Canadian Conservation Institute](https://www.canada.ca/en/conservation-institute/services/conservation-preservation-publications/canadian-conservation-institute-notes/care-furniture-finishes.html)
discusses changes in paint colour under light and loss of paint films.
The amount of fading and damage here is a visual choice. These
photographs show different objects under different lights. They supply
no evidence that a museum fitting was moved.

## Scratches and chips

Read each row across the same 114 mm view. The scratch changes colour,
roughness (거칠기) and local reflections. The next mark exposes the
undercoat (하도층). The deepest break reveals horizontal walnut grain.
On the black chest the gold leaf pattern breaks with the top coat.

![Intact, scratched, exposed undercoat and exposed wood in three finishes](../reports/appearance/chest-layers.webp)

A rounded edge is one possible place for wear. Compare the chipped lid
with the thin blue strip beneath the damaged lower rail. The artist
excluded that strip from both fading and chipping.

![Three chipped lid edges and a deliberately spared blue strip](../reports/appearance/chest-edges.webp)

## At small size

![Plain and layered new paint, then a soft oval and the original plate shape at 288 pixels](../reports/appearance/chest-distance.webp)

At 288 × 180 I would keep the plain blue for an intact background prop.
Its base colour and roughness match the starting values of the layered
material. Both worn versions suggest a move. I would keep the old
outline for a close inspection where matching the brass matters.
These are small studio renders. Game delivery and an independent second
object remain open.

## Scope and checks

- One original chest with a 378 mm lid and a 360 mm front. Blender 5.3,
  Cycles CPU, Open Shading Language, five fixed area lights, render seed
  213 and 12 samples per pixel. The front fitting views span 218 mm.
  Forty-six images are 960 × 600 and four are 288 × 180.
- Reopened the 50 scenes, checked the shared panel, plate boundary, camera
  and movement of all 17 pieces. Reversing the offset on the new and
  worn blue chest reproduced both initial front views pixel for pixel.
  Four further renders matched, including plain blue at small size.
  A blue front view took about 4–8 seconds in this run with concurrent
  work. This is a local render time, with no measurement of artist time.
- The chips, wood and old holes use surface shading. The board silhouette
  remains intact. The photos serve as visual references only. The plates
  in this repository contain original renders. No shared facility, asset
  format or example changed.
