# Ivy on a changing wall

Plant one ivy at the foot of a 3.2 m wall. Change the wall and rebuild. All five scenes use the same root, seed (1), plant recipe, cameras and sun. The shoots find connected surfaces without a guide. The finished example uses the optional `ivy` growth profile and four scanned leaves with an adjustable pigment.

For standalone builds use [the public ivy modeller](../../../spec/vegetation.md#climbing-ivy-appearance) with `lib/` on the Python import path. This study uses its full-detail appearance and keeps the wall, growth recipe, controls and cameras here.

## Leaf finish comparison

The two strips show the same 518 leaves on one corner. From left to right:

1. **A · Balanced tissue.** The original fine grain is corrected for its mean brightness. It reveals subtle surface variation and little information about the direction of the leaf.
2. **B · Natural scan.** Four photographed ivy leaves retain the source's yellow-green hue. A neutral exposure factor per blade preserves the brightness changes between fans.
3. **C · Tintable scan (example default).** The same four leaves supply broad tissue variation and the main veins. The plant palette supplies the greens. Follow the pale veins from the base of the large foreground leaf toward its lobes, then look at the same veins on the shaded return of the wall.

![Balanced tissue, natural ivy scan and tintable ivy scan from the close camera](../../../docs/reports/vegetation-climber-finishes-leaf.jpg)

![The same three finishes on the wall from the grazing camera](../../../docs/reports/vegetation-climber-finishes-wall.jpg)

The stock Godot reader rendered all panels at 1280 × 800 with sun azimuth 176° and elevation 43°. The close camera is 0.79 m from its target and the wall camera is 3.74 m from its target. Each panel is an unscaled crop. All three finishes have roughness 0.93. Leaf positions, normals, counts, wood, canopy layout and cameras matched across all finishes. No normal or transmission textures were added. The corner gains about 343 KiB in the exported foliage GLB and keeps its 27,822 plant triangles.

The control sheets add the original matte, the flat control without painted midrib highlights, and the legacy tissue material in their top row. The bottom row is A, B, C. On one fixed foliage-pixel mask, the 3.74 m frames averaged 86.5/255 for the original matte and 67.1/255 for legacy tissue. The three new finishes measured 86.2, 87.2 and 85.6. These are screenshot luma readings after rendering. The fixed-condition study shows close veins and palette differences at wall distance. Leaf overlap still hides some blades in the dense foreground fan. [Close controls](../../../docs/reports/vegetation-climber-finishes-leaf-controls.jpg) · [Wall controls](../../../docs/reports/vegetation-climber-finishes-wall-controls.jpg)

The [four scan specimens, licence and offline recipe](../../../lib/packs/vegetation/materials/ivy029.md) are included with the material pack. The natural atlas keeps the colour of the four mapped specimens. The tintable atlas isolates the light and dark variation across each leaf. Both are opaque and use the modeled silhouette. The [green and copper comparison](../../../docs/reports/vegetation-climber-palettes.jpg) exercises the palette with `--autumn`. Only the exported leaf vertex colours change.

## Appearance comparison

This earlier geometry study uses the matte finish. From left to right:

1. **Baseline.** The original six axes carry a fringe of alternating leaves.
2. **Foliage.** The same wood and contacts carry groups of overlapping leaves separated by exposed stems. Leaf sizes decrease along the reaching tips.
3. **Branched.** The same leaf placement rules dress a tapered leader, thinner laterals and short secondary shoots. Compare the growth above the front corner and the exposed fork on the return.
4. **Final.** On the same branched wood, the blades have rounder shoulders, varying lobe depth, an integrated midrib and a softer fold. The olive and deep green patches have lighter new growth. Whole blades that touch an exclusion are omitted with their stalks.

![Baseline, grouped foliage, secondary branches and finished leaves on one corner](../../../docs/reports/vegetation-climber-study.jpg)

In the bare-stem comparison below, trace the fork from the front onto the shaded return. Both ends of a new branch are checked: it starts at a joint on its recorded parent and tapers toward its own tip. Triangle counts and clearance are measured on the exported asset.

![Original wood and tapered wood with secondary shoots](../../../docs/reports/vegetation-climber-structure.jpg)

At the same near camera, the left view shows the original blades, the middle view shows the finished untextured blades and the right view adds the stock leaf-tissue surface. The texture adds subtle variation within the larger leaves and deepens the shaded masses. Use `--leaf-finish matte` to reproduce the middle view and `--leaf-surface` for the legacy right view, which used roughness 0.80. The controlled finish study above uses the same roughness for all three candidates. Both final treatments have identical positions, normals, UVs and vertex colours.

![Original blades, final matte blades and the optional surface on the same final geometry](../../../docs/reports/vegetation-climber-blade.jpg)

| Corner stage | Stem axes | Leaves | Wood triangles | Foliage triangles |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 6 | 334 | 2,076 | 9,686 |
| Foliage | 6 | 343 | 2,076 | 9,947 |
| Branched | 23 | 518 | 5,548 | 15,022 |
| Final, all finishes | 23 | 518 | 5,548 | 22,274 |

The final corner is a close-view asset with 27,822 plant triangles. These figures count one plant and exclude masonry. Frame time and LOD switching on a target game platform are separate measurements. The [field photographs, biology papers and game art references](../REFERENCES.md#wall-clinging-english-ivy) describe what informed the visual choices.

## Changing the support

These support comparisons use the original matte finish. The left wall is flat. Its right half folds outward through 90 degrees in the second build. Follow the low woody branch from the root to see where the turn happens.

![One flat wall and one folded wall under fixed lighting](../../../docs/reports/vegetation-climber-corner.jpg)

From left to right, a window leaves a route to its lintel, moves into the leader's path, and gives way to a missing panel with a separate wall behind. The changed window leaves the leader below the sill while lateral shoots spread on reachable stone. The detached wall receives no contacts.

![Window, moved window and missing panel](../../../docs/reports/vegetation-climber-window.jpg)

The corner with its foliage removed is placed alongside the dressed mesh in each build. A third placement is rotated for inspection from behind.

![Dressed shoots and exposed wood in the final corner](../../../docs/reports/vegetation-climber-contact.jpg)

## Reproduce

Run from the repository root with Python 3.13. The capture uses the stock reader and [pinned Godot version](../../../engines/godot/GODOT_VERSION). Set `GODOT` to the executable if it is outside the search path.

```sh
cargo build -p via-cli
export VIA_BIN="$PWD/target/debug/via"
python3.13 -B examples/vegetation/climbing_wall/bake.py --out runs/climbing-wall/default
python3.13 -B examples/vegetation/climbing_wall/verify.py runs/climbing-wall/default
python3.13 -B examples/vegetation/climbing_wall/review.py runs/climbing-wall/default --variants corner --views blade grazing
for finish in matte flat-control balanced-tissue scanned tintable; do
    python3.13 -B examples/vegetation/climbing_wall/bake.py --leaf-finish "$finish" --out "runs/climbing-wall/$finish"
    python3.13 -B examples/vegetation/climbing_wall/review.py "runs/climbing-wall/$finish" --variants corner --views blade grazing
done
python3.13 -B examples/vegetation/climbing_wall/bake.py --leaf-surface --out runs/climbing-wall/legacy
python3.13 -B examples/vegetation/climbing_wall/review.py runs/climbing-wall/legacy --variants corner --views blade grazing
```

For the earlier growth study, bake separately with `--stage baseline`, `--stage foliage`, `--stage branched` and `--stage final --leaf-finish matte`. Review the `front` view of each corner.

Each variant writes its world, pack, three GLBs and a `geometry.json` containing inputs, axes, contacts, leaf counts, mesh hashes and bake time. The native frames are in `views/`. Use `--source-only` for a geometry bake or `--autumn` for a different leaf pigment. The library contract is [climbing across a support](../../../spec/vegetation.md#climbing-across-a-support).

## Checks and limits

The root stem radius is 18 mm. Free tips are bounded to 120 mm of path length. The verifier checks branch connectivity, local contact offsets, convex bends, solid masonry and excluded volumes. It measures the actual GLB triangles, including the leaf stalks and the blades. On the five final builds, 971 stem segments and 103,280 plant triangles had zero penetrations beyond 1 mm, forbidden crossings or disconnected branches. Separate required-route probes report the last leader contact on failure.

Identical final inputs reproduced all fifteen GLBs byte for byte. Reordering the faces preserved axes and contacts. Across the five builds, changing to autumn pigment or applying the leaf-tissue material preserved the wood. The finished descriptors and mesh files occupied 1.08–3.37 MB per untextured variant on the review build.

The support consists of authored rectangular faces. Shoots can traverse coplanar seams and exposed convex folds. A shoot can stop at an inside corner or an inaccessible destination.
