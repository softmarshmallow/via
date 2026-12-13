# Native moss wall

Run from the Via root with Python 3 and Godot 4.7:

```sh
python3 examples/vegetation/moss_wall_native/run.py
```

The launcher copies the stock natural color, neutral color and normal tiles into the local Godot project, imports its baked assets, and opens the walking-distance camera. Set `GODOT_BIN` to select a specific executable. Blender is needed only to rebuild the fixture.

| Control | Action |
| --- | --- |
| 1 / 2 | Restore the original 3.91 m or 0.32 m camera |
| Drag left mouse / scroll | Orbit the point of interest / change distance |
| G | Travel along the exposed course for three seconds |
| T | Toggle sparse edge shoots |
| C | Cycle Natural, Dry straw and Teal |
| M / P | Toggle the whole moss layer / iron patina independently |
| Esc | Close the viewer |

## Receiving surface

The surface-only default uses the existing wall mesh. A single atlas holds occupancy and local density on both the stone face and the projecting course. R/G store occupancy and B/A store the corresponding density weighted by occupancy. The shader divides by coverage after filtering. The input is imported as linear data with alpha border repair disabled. The native material blends sandstone with the [stock moss scan](../../../lib/packs/vegetation/materials/README.md) at a 9.49 cm repeat. Artist-controlled and independent, the patina sits under the moss. Gaps, the window opening and the protected inscription area remain legible. The viewer uses the wall's own coordinates and coverage. Each new receiver needs its own mapping. The course mask uses a padded atlas and the ray hits on the projecting stones. Small overlapping patches taper toward bare stone. A bake check samples one uninterrupted stone in the fixed close view and rejects a straight cutoff.

Optional shoots use one instanced mesh anchored on the exposed course. Interactive surface-only viewing leaves that mesh unallocated until first use. The generator checks that the anchors hit stone and clear both exclusions. All variants use the same seed (173), wall, underlying colony footprints, camera poses and light. The [offline material study](../MOSS_STUDY.md#close-range-wall-moss) records the high-detail reference and its triangle counts.

The [tint comparison](../../../docs/reports/vegetation-moss-tints.jpg) uses Natural, Dry straw (`#D5B376`) and Teal (`#77BDB2`). Natural uses the original color scan and shoot palette. A custom tint multiplies the neutral scan by the linear RGB equivalent of the supplied sRGB color. It also colors the optional shoots while retaining their stem, leaf and instance shading. Both paths share the normal tile, surface coverage and shoot placements. Patina remains independently controllable.

## Viewing scale

![Before at left and after at right, at walking distance above and hand distance below](../../../docs/reports/vegetation-moss-scale.jpg)

The 9.49 cm scan repeats visibly across broad patches on this wall. The bake now records a unique density for each surface region. Neighbouring occupied samples give broad patches a thicker middle and a thinner fringe. Seeded, warped fields supply smaller clumps. The density controls pigment and shallow shading relief. Optional shoots keep their original placement.

The Godot material measures how much screen space a scan repeat occupies and how many scan texels fall inside a pixel. As the camera pulls back it blends toward the average pigment, retaining some fine leaf contrast and changing the normal response continuously. Moving up to the moss reveals the original scan. Natural, straw and custom tints use the same rule.

The receiving asset owns the density field. The screen-space blend belongs to this example's renderer. A user of the portable vegetation pack still receives ordinary PBR textures, scale and optional tint. A material for another receiver can reuse the approach with its own distribution and lighting. See [Via's engine boundary](../../../docs/doctrine.md).

## Earlier geometry and timing comparison

![Matched wall from walking distance above and close up below](../../../docs/reports/vegetation-moss-native.jpg)

The left column uses only the receiving material. The right column adds 58 instanced edge tufts. From 3.91 m both views retain the colony outline. At 0.32 m the scan supplies most of the visible leaf detail. The raised shoots contribute most where a course breaks the silhouette in the [grazing pass](../../../docs/reports/vegetation-moss-native.mp4). Keep the material as the default and enable the optional geometry for exposed edges that the player can approach. The scan UV follows each stone around its upper and lower bevel at the same physical scale.

| Variant | Added moss triangles | Visible draws, play / near | Median viewport GPU time, play / near |
| --- | ---: | --- | --- |
| Surface only | 0 | 6 / 4 | 0.602 / 0.678 ms |
| Surface and edge tufts | 2,610 (58 × 45) | 7 / 5 | 0.775 / 0.567 ms |

Measurements are from Godot 4.7.2 Forward+, Vulkan on an Apple M4 Pro at 960 × 700, with 480 valid GPU samples per state at each camera. Player-view GPU p95 was 2.033 / 2.550 ms for surface / tufts. These viewport times are specific to this receiver and machine. Shadow counters matched. The Metal captures used the same hardware and asset hashes. Metal returned zero for its viewport GPU timestamp query. The two tested inset regions inside the opening and inscription had zero changed pixels when toggling moss or patina. The natural boulder below checks the surface treatment on a second receiver. These draw counts and GPU times apply to the masonry.

## Natural boulder

Run the boulder scene from the Via root:

```sh
python3 examples/vegetation/moss_wall_native/run.py res://rock/review.tscn
```

Press **M** to toggle moss, **1** for the whole boulder, **2** for the close view, and **C** to cycle the three tints. To capture the four matched views, append `-- --capture=/tmp/via-moss-boulder`. Both states use the same indexed stone, light and cameras.

![Bare and mossy boulder at two viewing distances](../../../docs/reports/vegetation-moss-boulder.jpg)

The first row shows the whole stone and the second row shows the shoulder. Bare stone is on the left. The boulder comes from the [detached stone generator](../../rock/clasts.py). The prepared GLB carries the extent and density of the colony over the crown and down one face. The rock material projects the same 9.49 cm colour and normal tiles in three local directions and blends them around the shoulder. Only the receiving material changes when moss is toggled.

To regenerate the receiver, run the following with NumPy installed. The default colony seed is 41. A different seed changes the coverage and density on the same stone.

```sh
PYTHONPATH=.:lib:examples/rock python3 examples/vegetation/moss_wall_native/rock/prepare.py
```

## Capture and measure

From the Via root, pass absolute output directories through the launcher:

```sh
python3 examples/vegetation/moss_wall_native/run.py -- --capture=/tmp/via-moss-frames --path-frames=96 --verify-patina=1
python3 examples/vegetation/moss_wall_native/run.py --rendering-driver vulkan --disable-vsync -- --benchmark=/tmp/via-moss-cost --cycles=2 --warmup=100 --samples=120
```

Add `--moss-tint='#D5B376'` after the launcher’s `--` to start with a custom sRGB tint in the viewer or use it for an entire capture or benchmark. Omit the option to start with Natural.

Capture writes both states at each fixed view, matching frames along the grazing path, and a JSON receipt. The optional layer check writes bare stone, patina alone and patina with moss. The benchmark samples the native viewport after warmup in surface / tufts / tufts / surface order. Both variants get prewarmed. The JSON preserves per-pass renderer counters, positive CPU and GPU timing samples, hardware, poses and input hashes. A driver with no positive GPU timestamps reports timing unavailable. Recreating the shot in another renderer can change its colour response.

Rebuild the checked-in wall, mask and anchors if the source fixture changes:

```sh
blender --background --factory-startup --python-exit-code 1 --python examples/vegetation/moss_wall_native/prepare.py
```

The [geometry receipt](generated/receipt.json) gives the seed, dimensions, counts and SHA-256 values. The build's open [generated-mesh budget question](../../../spec/build.md#open) concerns how to distribute generated triangles across chunks. This native example measures a single receiver directly.

The [meadow scene](meadow/README.md) reuses the boulder beside a dirt path and compares the ground and grass under the same broad pigment changes.
