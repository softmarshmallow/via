# Moss 001 wall material input

Created using [Moss 001 from ambientCG](https://ambientcg.com/a/Moss001), released under the [Creative Commons CC0 1.0 Universal Public Domain Dedication](https://creativecommons.org/publicdomain/zero/1.0/). See the [ambientCG license](https://docs.ambientcg.com/license/) for redistribution rights. The publisher identifies the 45 × 45 cm surface as a photogrammetry capture. Species identity is unspecified. The alternative Moss 003 is catalogued as procedural. [Moss 001 source](https://ambientcg.com/view?id=Moss001) · [Moss 003 technique](https://ambientcg.com/view?id=Moss003).

The source records moss on ground with conspicuous loose needles, fragments and pebbles. The wall tile uses 16 hand-selected moss-rich square patches to avoid obvious ground debris. Small natural substrate flecks remain. The square output is 432 × 432 pixels and maps to approximately 9.49 × 9.49 cm (432/2048 of the vendor's approximate 45 cm tile) with the original source pixel density. The wall photo variants use the same tile and the same UVs. The color map is sRGB and the normal map is tangent-space OpenGL, loaded as Non-Color. Neither ambient occlusion nor displacement is used. The color map retains captured local tonal variation and has no additional AO, color grade or contrast pass.

## Rebuild

Extract the official [2K PNG archive](https://ambientcg.com/get?file=Moss001_2K-PNG.zip). Run `python3 prepare.py /path/to/extracted/maps` with NumPy, Pillow and FFmpeg installed. The two output tiles go to the [stock vegetation materials](../../../../lib/packs/vegetation/materials/). Only the two listed source maps are needed. The 128 × 128 px source patches are placed in a periodic grid at a 108 px step with a 20 px raised cosine crossfade. Identical patch offsets and weights are applied to both maps. The script blends colors in linear RGB, blends normals as signed vectors and renormalizes them, then saves both outputs as 8-bit RGB PNGs.

| SHA-256 | File |
| --- | --- |
| `98809c3f417c7390e633c46088298d0bb2ca2d3dc65b507d3e10be31a73a08b1` | `Moss001_2K-PNG.zip` |
| `2497153412b0c21d160c8ba1f5cc6af24cc280a19e23fbbba7de27a7828409e1` | `Moss001_2K-PNG_Color.png` |
| `fdfa8140203f0d63286452e895de3a92a4997f3a2a0d917c9e6b1ea65bb8b68d` | `Moss001_2K-PNG_NormalGL.png` |
| `c6d21fb2d893f9f3dde1ab010d79dcc652b7713974d378788ba9b8538da9bc65` | `moss001-mat-color.png` |
| `9b78e087f37ca3c1cb32acfdebba9258e57cc7b680e708f5b7dc1ef4622a2ebf` | `moss001-mat-normal-gl.png` |


## Rebuild the optional neutral tile

From the repository root with Pillow 11.3.0 installed, run:

```sh
python3 tools/packgen/moss_tint.py --output /tmp/moss001-mat-neutral.png
```

The recipe reads the prepared colour PNG and converts each texel through
linear relative luminance. It uses no external input. The resulting sRGB
tile preserves the 432 × 432 dimensions and pixel registration of the
natural tile. Use the original prepared normal with either colour tile.

| SHA-256 | File |
| --- | --- |
| `b03d869f99177f01d288e3aa7c74e1632a4c6c9a7c4ef7804736c9c9d100e0f4` | `moss001-mat-neutral.png` |
