# 08 · Taking two timber sections into a studio material

**20 December 2026 · 11/11 transfer vectors passed.** The [installed SDK](../../../sdk-workflow.md#hand-off-data-to-a-material-artist)
delivered two sets of images. The existing [Blender material](../a8/consumer/studio.py)
read only the four PNGs at each resolution. It supplied its own rings,
colours and satin-to-gloss response. No Via code ran inside Blender.

## How much space stays protected?

The studio wants at least 3 mm around a 100 × 60 mm plate on a
160 × 120 mm face. The finish can extend into the margin if it only
compares each cell's centre with 3 mm. The whole cell must clear it.
We measured the actual roughness going into the material.

| Per face | 160 × 120 | 320 × 240 |
|---|---:|---:|
| Cell width and height | 1 mm | 0.5 mm |
| Gloss cells intruding with a bare 3 mm test | 4 | 20 |
| Minimum safe cutoff, approximately | 3.708107 mm | 3.354553 mm |
| Cutoff used in Blender, rounded up | 3.71 mm | 3.36 mm |
| Gloss cells intruding with the guard | **0** | **0** |
| Extra satin beyond the ideal rounded margin | 335.73 mm² | 168.73 mm² |

The finer cells are a quarter of the area. The count of intruding
cells alone does not measure the area of the leak. The guarded test
also rejected gloss on cells just touching the closed protected set.
The extra satin per face fell by about half at the higher resolution.

At (52.11, 32.11) mm, the actual corner distance is 2.984 mm.
The two nearest readings were 3.536 and 3.182 mm. The guard preserved
satin at both resolutions. At (53.85, 0.18) mm, the coarse grid still
protected the surface and the fine grid allowed gloss.

**An exact edge needs geometry.** X = 53 and 53.0004 mm at Y = 0 fall
in one 1× cell but have opposite answers. The sampled export was held.
At the cover's edge (24, 42.125) mm the direct open fraction was 0.25
while both grids read about 0.500008. At (72, 44.125) mm Blender chose
the lower cell on face A at both resolutions, differing from Via's
higher-index tie rule. The minimum guard covers either nearest cell.
It cannot establish exact visibility.

## Independent readback

The [drawing](produce.py) uses the same three direct measurements as
the SDK example. Each grid includes CSV codes, 16-bit RGB PNGs, direct
probes, a registration record and a plain-text guide. The [studio](../a8/consumer/README.md)
reads original timber XYZ, open fraction and signed distance. It uses
0.73 roughness on protected areas and blends towards 0.24 elsewhere.
The [audit](check.py) reads the studio's 32-bit linear render results
and independently projects the three shadows and four plate edges.
It reads neither the SDK nor the producer's numbers.

| Maximum absolute error at cell centres | 1× | 2× | Limit |
|---|---:|---:|---:|
| Any timber coordinate, mm | 0.001191 | 0.001206 | 0.0015 |
| Signed distance, mm | 0.000763 | 0.000765 | 0.001 |
| Open fraction | 0.00000763 | 0.00000763 | 0.000008 |
| Studio roughness | 0.00000372 | 0.00000372 | 0.000006 |

The [measured results](measurements.json) cover 96,000 centres per face,
192,000 shader evaluations across both faces, plus 12 off-centre probes
per face per resolution. The two cuts are 3 mm apart in the timber.
Both materials recovered 2.999924 mm. The two packed scenes also
reopened with script execution disabled. Each embedded PNG matched
its source bytes. The 2× scene used the studio's saved graph. For 1×
we swapped the four images and changed both cutoff nodes to 3.71.

This is a scripted tool comparison on macOS ARM64, Python 3.12 and
Blender 5.3 Cycles CPU. Other applications, filtering, mipmaps,
independent human use and game delivery remain unverified.

## Reproduce

From the checkout root, select a Python environment containing the
[development wheel](../../../distribution.md#local-wheel-development).
Use a fresh output folder. Set `blender` for your installation.

```sh
out=$(mktemp -d)
blender=/Applications/Blender.app/Contents/MacOS/Blender
python -IB docs/reports/appearance/08/produce.py "$out/feed"
"$blender" --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python docs/reports/appearance/a8/consumer/studio.py -- "$out/feed" "$out/studio"
python -IB docs/reports/appearance/08/check.py "$out/studio"
```

Open `studio/studio.blend` for the packed 2× material or read
`studio/measurements.json`. The [vector suites](../../../appearance/plan.md#offline-studio-handoff)
also test failed transfers and compare the table with every scalar PNG code.
