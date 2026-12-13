# Climbing plants on authored supports

The optional vegetation library implements the [surface-clinging contract](../../spec/vegetation.md#climbing-across-a-support). The [five wall builds](../../examples/vegetation/climbing_wall/README.md) show the first deliverable. The pole study below remains a proposal.

## The authoring promise

Plant one climber at the foot of a support. Fold part of the wall through a right angle and bake again. Shoots that reach the connected edge can continue on the adjoining face. Moving an opening or removing a face changes where a shoot can attach. The author supplies the changed support once and can keep the planting recipe.

The first deliverable is a surface-clinging plant. A stem twining around a narrow support is a second, separately judged deliverable. Boston ivy attaches with adhesive disks; English ivy uses adventitious roots. Both inform a surface attachment approximation at this scale. Morning glories illustrate stem twining and the influence of support diameter. Species, fine attachment organs and elapsed growth time can remain choices of an appearance or specialist model. [University of Michigan climbing mechanisms](https://climbers.lsa.umich.edu/parthenocissus-tricuspidata/) · [Study of stem twiners](https://pmc.ncbi.nlm.nih.gov/articles/PMC5696393/)

## Ownership and interface

- **Vegetation growth library.** Add an opt-in construction path alongside the existing single-face, explicitly guided `vine()`. Keep its existing signature and results. Build on the parented `Axis`, `Attachment`, `Face`, triangle queries and obstruction checks where they fit. Plant paths are shapes; their branch relationships and support adjacency are ordinary topology. A second independent domain requiring the same support operation would justify revisiting its ownership.
- **Author inputs.** A named support in local Z-up metres, a root on its exposed surface and a seed should give a usable specimen. The support describes eligible faces, their connectivity and solid or forbidden regions. Height and spread have defaults. An optional preferred direction or guide steers eligible choices. World placement, openings to keep clear and deliberate trained shapes belong to the author. Specify the support once for many plants.
- **Outputs.** Parented stem paths with radii and stable branch IDs, plus a correspondence between stem positions and contacts on named supports. Mark supported and free spans explicitly. Contact records describe the receiving side, position and normal in the common local frame. A failed root identifies the plant and support. A natural shoot ending at an edge is a valid outcome. A required route that cannot reach its target returns a diagnostic.
- **Appearance and delivery.** One simple stock leaf-and-stem treatment makes the public example usable out of the box. A second appearance can consume exactly the same paths and contacts. Only visible geometry and ordinary pack placement are required to open the baked example in a reader. The host can retain its own wind, materials and runtime. There is no change proposed to the world format, core, or reader protocol.

## V1 geometry

Start with a named set of oriented bounded planar faces. Discover shared full edges on matching boundaries in the supplied support. Point contact alone is not a traversable seam. Subdivide a long edge at an actual shared interval or reject the ambiguous join with a diagnostic. A reusable support definition can declare a seam explicitly when asset boundaries duplicate vertices. A wall with a window is a set of faces around an opening. Curved masonry can be tested with connected facets. General topology recovery from arbitrary render triangles is outside the first slice.

At each growth step, favour continuing the current heading and an upward tendency in the surface tangent plane. Local seeded branching supplies variation. At a connected edge, transport the heading into the next face. Keep the whole thick stem outside the solid through the turn, including the bend around a convex edge. Respect exclusions and solid blockers separately from eligibility for attachment. Limiting eligible faces alone cannot prevent a free tip passing through nearby stone. Never jump to the nearest back face, a parallel wall or the far side of an opening. If the edge is open, stop or emit a bounded free tip from the last good contact; the same clearance rule applies to the tip. A boxed-in valid root can produce a stopped specimen. A soft guide steers only among valid candidates. Only reached joints can spawn branches. Use per-branch keyed randomness, bounded length and branch counts, and stable IDs to break ties. Validate roots on the intended face, ambiguous seams and invalid support geometry before emitting a specimen.

## Conformance and public examples

Use a plain freestanding masonry wall and a separate slender pole on neutral ground. Reference the [garden's paired field photographs](../../examples/vegetation/REFERENCES.md). Keep plant origin, seed, scale, camera poses, light and appearance fixed within each geometry comparison. Capture a three-quarter view, a grazing close-up and a stems-only view. Expose the seeds, input geometry and measurements alongside the images.

| Fixture | Controlled edit | Evidence required |
|---|---|---|
| Flat wall → convex corner | Fold only the far half about its shared edge. Choose a published seed whose shoot reaches that edge without a guide. | At least one rooted continuous shoot reaches the second face; contact IDs change at the seam; the stem radius clears the masonry through the bend. The side view shows the stem following both surfaces. |
| Window and missing wall | Move an opening across the previous route; remove an adjacent support panel; place an unconnected plate just behind it. | Supported spans stay on eligible faces. A shoot can grow along the reveal, take another outward route, or end. No stem shortcuts the opening or attaches across the gap. A required guide across a blocked opening produces an identified failure. |
| Rebuild and interchange | Repeat a clean bake; reorder face declarations; change only leaf appearance; put a second copy of the baked plant and support at a rotated placement. | Identical inputs reproduce the exported geometry. Reordering stable faces preserves the path and contacts. Appearance preserves the skeleton. Both placements fit from front and reverse in the stock reader. Existing guided-vine tests continue to pass. |
| Separate twining study | Keep the same root and seed. Tilt a slender pole, then remove it or replace it with one beyond the profile's supported diameter. | The stem winds consistently around the actual tilted axis with clearance for its radius. With no reachable, suitable pole it makes no unsupported helix. A surface-clinging specimen on the same pole has no imposed turns. |

For the wall fixtures, state stem radius, modelling tolerance and maximum free-tip length in metres before accepting images. Independently measure stem segments and the emitted wood mesh against support geometry, not only the sampled contact points. Measure maximum clearance error, penetrations, forbidden crossings, unexpected host switches and disconnected branches. Any penetration beyond the stated tolerance, a forbidden crossing or an unsupported jump fails the fixture. Record generation time, geometry counts and pack size. Use the native views to judge readability, leaf scale, contact shadows and seams.

## Sequence and decision points

1. Add the first wall contract and a failing corner case beside the existing growth tests. Record the requests as not shown until their demonstrations pass.
2. Implement surface traversal, bounded free tips and exclusions in the vegetation library. Add failure cases for disconnected near surfaces, thin obstructions, invalid roots and ambiguous seams. Re-run the existing garden and single-face fixtures.
3. Bake the generic corner and window fixtures as ordinary pack assets. Run the focused tests and a clean example build; capture and inspect the fixed native views. Publish the commands, metrics and limitations. Mark only the surface-clinging request held when both source checks and visual review pass.
4. Prototype twining against a straight, tiltable pole in the example. Propose a separate library behaviour only after the pole edit and removal controls demonstrate a useful default. Angular advance, preferred handedness and acceptable support diameter belong to this profile. Full attachment-force simulation, light-seeking and runtime growth are separate questions.

A consumer can pilot the baked result with its own supports and appearance after the wall examples pass. Consumer migration and artistic sign-off have their own acceptance gates.
