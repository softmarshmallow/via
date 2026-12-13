# Bark, leaf, grass and moss surfaces

These surface textures work on ordinary UV-mapped geometry. A material can
be selected without a species, a skeleton, or a procedural plant. The ridged
bark, generic leaf tissue and leaf sprays are original to Via. Their [offline authoring recipe](../../../../tools/packgen/plant_materials.py)
ships alongside the baked PNGs.

| File | Where it fits | How to bind it |
| --- | --- | --- |
| [Natural oak bark](natural-oak-bark.png) | Full-colour scan for trunks, branches and exposed roots. | Sample as sRGB with a white base-colour factor. Repeat once across 1 m in U and along 2 m in V. |
| [Natural oak bark normal](natural-oak-bark-normal.png) | Scan relief matching the full-colour tile. | Bind as a linear, tangent-space normal (+Y, glTF convention) using the same UVs. The reference strength is 0.55. |
| [Ridged bark](ridged-bark.png) | Grayscale bark with long, broken furrows for trunks, branches and exposed roots. | Repeat in U and V, run V along the growth axis, and set the hue with the material base-colour factor. White shows the source values. |
| [Bark normal](ridged-bark-normal.png) | Shallow ridges and furrows matching the bark colour tile. | Bind as a linear, tangent-space normal (+Y, glTF convention) with the same repeating UVs as the colour. The reference material uses strength 0.55. |
| [Leaf surface](leaf-surface.png) | The interior of an opaque leaf or a sheet of arbitrary outline. | Repeat the grayscale RGB in both directions and tint it with a base-colour factor or vertex colour. The mesh owns the outline. |
| [Ivy natural colour](ivy029-color.png) | Four scanned palmate leaves on opaque blade meshes. | Use a neutral factor for source colour and put each blade in a single quadrant. |
| [Ivy tintable tissue](ivy029-neutral.png) | The same four specimens with neutral tissue and vein values. | Set the pigment in linear space on the blade. For UV landmarks and measured luminance, see the [source receipt](ivy029.md). |
| [Meadow blade](meadow-blade.png) | Neutral, opaque tissue for a grass blade with a mesh outline. | Clamp one tile across the width, tip at V = 0 and root at V = 1. Tint in linear space with vertex colour or a base-colour factor. |
| [Moss mat colour](moss001-mat-color.png) and [normal](moss001-mat-normal-gl.png) | Surface of a creeping mat, from the same ambientCG Moss 001 scan. | Repeat every 9.49 cm. Colour is sRGB, normal is linear OpenGL +Y. Stock roughness is 0.95 and normal strength is 0.65. The receiving asset or shader supplies the colony mask. |
| [Moss mat neutral colour](moss001-mat-neutral.png) | Same mat with its per-texel relative luminance prepared for tinting. | Sample as sRGB and multiply by a linear base-colour factor. Keep the same repeat, normal texture and roughness as the natural mat. |
| [Leaf sprays](leaf-sprays.png) | Thin, double-sided cards that each represent a leafy shoot. | Pick one of four tiles in the 2 × 2 atlas. RGB supplies local value, alpha cuts the silhouette. Use a tint and clamp the atlas edges. |

Use sRGB sampling for colour. Treat alpha as linear coverage and enable
mipmaps when displaying the sprays at a distance. Each exported GLB embeds
the textures its materials use. The [material study](../../../../examples/vegetation/README.md#bark-and-leaf-materials)
includes swatches and a full tree with the same bark and spray materials.

The bark pairs represent surface finishes. Apply them to geometry of any
species and keep the repeat size in world units as branches narrow. The
natural oak profile has roughness 0.92 and uses the scan's baked colour at
neutral white. The ridged bark profile uses roughness 0.92, and its grayscale
tile supplies value variation while the sRGB tint supplies hue. The ridged
bark reference uses `#FFF1D8` for warm gray-brown bark.
The normal carries relief as the lighting changes. Tint only the base
colour. A zero normal strength gives a flat surface response. A host that
needs a cheaper distant material can omit the normal binding entirely.
Ridged bark repeats every 0.65 m in U and 1.02 m in V.
Smooth saplings, peeling bark and deep cork call for their own materials.

DICE's *Star Wars Battlefront* tree breakdown pairs a tiling trunk with a
uniquely textured base. SpeedTree documents separate circumference and
length mappings for branches. Both are useful ways to extend the default
for a hero tree. [DICE tree breakdown](https://media.gdcvault.com/gdc2016/Presentations/Brown_Kenneth_Hamilton_Andrew_PhotogrammetryStarWars.pdf#page=106),
[SpeedTree branch UVs](https://docs.unity.com/en-us/speedtree-modeler/10/branch-generator-properties).

To reproduce the baked files in a separate directory, use Python with Pillow installed:

```sh
python3 tools/packgen/plant_materials.py --output /tmp/plant-materials
```

## Meadow blade provenance

The [offline recipe](../../../../tools/packgen/meadow_blade.py) is original
to Via and uses only the Python standard library. The 64 × 256 sRGB RGB
tile contains a soft midrib and four pairs of longitudinal veins. It uses
no external images, alpha, baked lighting or shadows. The stock
`MEADOW_BLADE` binding is double-sided with roughness 0.80.

```sh
python3 tools/packgen/meadow_blade.py --output /tmp/meadow-blade.png
```

## Natural oak bark provenance

Charlotte Baglioni's [Jolcham Oak Bark 01](https://polyhaven.com/a/jolcham_oak_bark_01)
(`jolcham_oak_bark_01`) is distributed by [Poly Haven under CC0 1.0](https://polyhaven.com/license).
The pack ships both tiles at their source dimensions of 1024 × 2048.
Consumers can use the PNGs directly with no external downloads or Python
image libraries. The author's OpenGL normal convention is preserved.

Poly Haven's [file listing](https://api.polyhaven.com/files/jolcham_oak_bark_01)
identifies the following inputs. Each downloaded source matched the listed
length and MD5.

| Source | API MD5 | Source SHA-256 |
| --- | --- | --- |
| [1K Diffuse JPEG](https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/jolcham_oak_bark_01/jolcham_oak_bark_01_diff_1k.jpg) | `a74acddb27c17674d94498c1be7f0495` | `08c26b3ea38718dfc3902d0889ac06e2ce0ae9cddb31d8988723eee1780a71c8` |
| [1K OpenGL normal PNG](https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/jolcham_oak_bark_01/jolcham_oak_bark_01_nor_gl_1k.png) | `26b8214dd4dd93cf2b30d7267a584625` | `0b054cfd8db2cf6a4821877587ac79868e149fa0a0d3731c9208b6fd8188633e` |

The diffuse tile preserves the decoded JPEG pixels. The normal tile keeps
the high byte of each 16-bit RGB sample. Neither tile is resampled. The
PNG encoder receives only the pixel buffers, so source file metadata
does not affect colour or normal sampling. Reproduce the tiles in a
separate directory with those two sources and Pillow 11.3.0:

```python
from PIL import Image

for source, output in (
    ("jolcham_oak_bark_01_diff_1k.jpg", "natural-oak-bark.png"),
    ("jolcham_oak_bark_01_nor_gl_1k.png", "natural-oak-bark-normal.png"),
):
    with Image.open(source) as image:
        rgb = image.convert("RGB")
        Image.frombytes("RGB", rgb.size, rgb.tobytes()).save(output, optimize=True)
```

Encoded PNG hashes identify the shipped files. Different decoder or zlib
versions may affect the encoded bytes.

| Pack tile | Bytes | SHA-256 |
| --- | ---: | --- |
| `natural-oak-bark.png` | 4,213,814 | `a17d38a5b580ec910ea61c37aad18beff30d49267341b8c67bdebbe49c17042a` |
| `natural-oak-bark-normal.png` | 5,040,809 | `78e209973221dc9dbc83221d5f14aaf31698fa617b654282ae816a62e6a9f518` |

The moss colour and +Y normal are derived from [ambientCG Moss 001](https://ambientcg.com/a/Moss001), distributed under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The [moss preparation record](../../../../examples/vegetation/assets/moss-wall/README.md) includes the CC0 license, original scan dimensions, crop procedure and file hashes.


The natural moss colour is the default. Pass `moss_tint="#A5BB69"` to
`bind_vegetation_materials(mesh, MOSS_SURFACE, ...)` to use the neutral tile
and apply an sRGB tint. A host implementing its own material can multiply
the neutral texture by the tint in linear space using the same
`moss_tint_factor` conversion. Both modes use the same UVs and normal map.

The [neutral tile recipe](../../../../tools/packgen/moss_tint.py) reads the
shipped natural colour PNG, decodes sRGB, computes relative luminance in
linear RGB with weights 0.2126, 0.7152 and 0.0722, then encodes each value
as an sRGB RGB texel. The neutral tile inherits the source's CC0 status.
