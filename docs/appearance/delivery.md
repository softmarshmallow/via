# A7 · What reaches Godot

**18 December 2026 · Runtime study for review**

[Ratified scope](rfc.md#ratified-scope) · [Authoring and placement](authoring.md) ·
[Input inventory](../reports/appearance/a5-a7/inputs.csv) · [Image differences](../reports/appearance/a5-a7/pixels.csv) · [Frame measurements](../reports/appearance/a5-a7/frames.csv)

The printed dial, plate lettering and earlier mounting patch survived a
normal Via pack. The first loss of all three occurred in the separate
static world export. A second loss occurred at a distance, where fine
lettering became difficult to read even with the images present.

![Godot captures of the radio imported directly, read from a Via pack and read from the static world GLB](../reports/appearance/a5-a7/delivery.webp)

## Three routes in the same player

1. **Direct.** Godot's GLTFDocument read the original model at runtime.
2. **Via pack.** A world placed that same file with its origin pivot at
   the centre and a 180° facing to align the two coordinate systems.
   The unmodified [Godot loader](../../engines/godot/addons/via_loader/loader.gd)
   read the checked build with the source pack present. We inspected the
   actual instance count, surface data, texture bytes and rendered frame.
3. **Static world GLB.** Via's [scene exporter](../../engines/gltf/export.py)
   wrote the build to one GLB. Godot read this through the same direct
   path. The [documented export](../../spec/build.md#153-gltf-export-the-second-reader-enginesgltf)
   keeps material factors and omits placed-model texture bindings and
   texture coordinates. Inspection found no images in those seven exports.

The seven configurations were three versions of the radio, the dry,
initial and shifted pairs of tiles, and Kenney's unmodified
`building-door-window.glb` with its external `Textures/colormap.png`.
The last uses the kit's native units. See the [source record](../../ASSETS.md#optional-models)
for Kenney Modular Buildings 2.1, CC0. In a separate negative control,
removing the PNG from a copy produced `pack.missing_file` naming that URI.

![Godot comparison of the two platform finishes and the externally supplied building and image](../reports/appearance/a5-a7/gallery.webp)

**What matched.** Each direct and pack pair had the same surface counts,
vertex and UV counts, base colour, metallic and roughness factors, and
SHA-256 hashes of the decoded RGB images. The hashes also matched the
source PNGs. No loader diagnostics were returned. These comparisons
cover opaque colour textures only.

Run B and reverse-order run C each cover 17 matched direct and pack
views, including three radio details. On each of the 34 pairs, at most
five of 614,400 screen pixels differed by more than four levels in any
8-bit RGB channel. The largest channel difference was 37. Repeating
the very same route also produced small differences. The four-level
count makes the comparison inspectable. It is no perceptual threshold
or guarantee of exact frames.

## What remains visible

![The mounted plate with and without a past installation, plus a plain control at detail and play distance](../reports/appearance/a5-a7/distance.webp)

The three radios share positions and normals. The first two share UVs.
Switching the old plate mark on in the pack changed 4,464 screen pixels
in the close view and 308 in the play view in run B, using the same
four-level count. At about 2.42 m the change fits inside 27 × 14 pixels.
The dark patch is visible. Reading the former plate shape or the dial
needs a closer look. A plain finish keeps the silhouette at lower cost
if the job only calls for recognising a radio. No players were surveyed.

## Two placements

The two tiled pads share a drawing. Copying the first finished asset
twice also copies its shelter. The other pad then looks dry in the wrong
place. The first alternative uses two asset IDs with their own baked
images. The other binds both surfaces in one model.

![Two placed pads sharing the wrong finish, separate finishes, a shift of A and the corresponding standalone reference](../reports/appearance/a5-a7/tile.webp)

The two instances sit at X −1.08 and +1.08 m, with Via bearings of 180°
and 0°. Correcting B changed 73,515 close-view pixels on the right and
zero on the left. Moving A's cover 520 mm and selecting its replacement
finish changed 50,905 pixels on the left and zero on the right. The
right asset file stayed identical. The two placed versions differed from
their single-model references at 37 pixels each above the same threshold.
These are separate builds using prepared finishes. There is no automatic
rebake on a roof edit or test of live streaming here.

## Costs

The first numeric column includes the model files and any external PNG.
The next is the increase in Godot's texture memory counter over the empty
inspection stage. Draws are totals for the close view including the
floor and shadow passes. The two timings are median milliseconds between
completed draw signals in runs B and C for the **Via pack** route.

| Case | Source bytes | Texture counter Δ bytes | Draws | B / C ms |
|---|---:|---:|---:|---:|
| Radio, after use | 1,677,908 | 5,238,654 | 19 | 1.21 / 1.42 |
| Radio, before use | 1,673,728 | 5,238,654 | 19 | 1.28 / 1.70 |
| Radio, no images | 782,556 | 0 | 19 | 0.98 / 1.42 |
| Dry pair, one model and one image | 386,308 | 1,474,518 | 13 | 1.12 / 0.63 |
| Weathered pair, one model and two images | 1,089,784 | 2,949,036 | 13 | 1.04 / 1.39 |
| Two instances sharing A, wrong shelter | 526,268 | 1,474,518 | 9 | 1.10 / 0.94 |
| Two instances with A and B | 1,090,724 | 2,949,036 | 17 | 1.08 / 1.14 |
| Kenney model and supplied PNG | 12,801 | 1,048,575 | 5 | 0.93 / 0.63 |

The two wet finishes cost one more 768 × 480 texture than copying A.
Grouping the pair saved four draws here but couples the placements.
Adding the old plate patch to an existing 1,504 × 800 radio image added
4,180 compressed bytes and no additional texture allocation. The
512 × 208 plate stays unchanged. The outside PNG is 512 × 512.
File size, renderer counters and physical device residency differ.

The direct used radio took 1.47 / 1.39 ms against 1.21 / 1.42 ms through
the pack. The ordering reversed. The Via buffer counter rose 715,420
bytes over the empty stage against 453,216 direct. Both include the
resources retained by each route. These short runs support no speed
ranking or game budget.

## Reproduction and limits

- The study used the local Via 0.1.0 release executable, checked-in
  loader and exporter at `7654dd8`, Godot 4.7.2 Compatibility (OpenGL 3),
  Apple M4 Pro and macOS. No shared code changed. The test used an
  isolated Godot project. It did not produce a shipped game build.
- For each of seven single models and three two-instance configurations,
  run `via pack accept` on the scratch pack, `via pack check`, `via build`
  and `via check`. Separate stores with one and three threads gave the
  same 15 files byte for byte per configuration. The normal build still
  requires its pack. The [inventory](../reports/appearance/a5-a7/inputs.csv)
  separates source bytes from build bytes.
- Use the same 960 × 640 camera, 36° vertical field of view, lighting
  and exposure per comparison. Hide each generated ground and use the
  same stage plane. Move the camera 3.7 times farther from its target
  for the play view. Screen counts use full captures before cropping.
- Run the 57 views in each of two job orders. After 24 warm frames,
  measure 72 draw intervals per view with vertical sync disabled, then
  capture the frame. The total is 8,208 intervals. The frame table
  includes the 95th percentile and buffer counters. The image table
  labels direct versus pack, direct versus preview, repeat and edit
  comparisons separately. Timings exclude import and image capture.
- This is a stationary inspection in a running player. One machine,
  a few opaque static props and two placements leave animated assets,
  transmission, normal maps, large populations, other renderers and
  packaged deployment open.
