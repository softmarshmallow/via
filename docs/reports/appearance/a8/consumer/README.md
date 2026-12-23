# V2 · Two fresh cuts in an outside material

[Rebuild the editable scene](#replay-from-the-via-root), open
`target/a8-consumer/studio.blend` in Blender 5.3 and press F12.
The four 2× data images are packed. The file uses ordinary nodes and contains
no scripts. It reopened with script execution disabled and reproduced all
484,000 RGB pixels of the original render.

![Two cuts with the same protected rectangle under a strip light](studio.webp)

**What transferred.** A different agent took a written description and
numeric tables plus four data images per resolution. No producer colour,
shader, finished image or Via import entered either material. The studio
chose eccentric rings, a satin field and gloss on exposed areas outside
a 3 mm margin. The two freshly cut sections are 3 mm apart in the blank.
Their display positions are arbitrary. The highlight depends on the lamp.

**Limit.** This was a scripted rehearsal of an artist workflow. The file
makes the graph inspectable without writing code. No independent human
tried the instructions, and no artist time, game delivery, arbitrary
geometry, automatic recut or alternative application's filters were tested.

## Try the handoff in the Shader Editor

1. Select Face A or Face B. Keep the supplied **Cut** UV map. On a new
   160 × 120 mm face, map the lower left to (0,0) and the upper right to
   (1,1). Local x runs right from −80 to +80 mm and y runs up from −60 to
   +60 mm. The centre is (0,0) mm. The PNG starts at the top. Blender
   handles the row order with no manual flip.
2. In each material use one UV Map node and three Image Texture nodes.
   Choose **Non-Color**, **Closest**, **Extend**. Use end-a or end-b for
   that face. Share visibility and distance. Keep all four files at the
   same density, 160 × 120 or 320 × 240. Do not convert the 16-bit RGB
   inputs to display colours or resave them as 8-bit images.
3. Decode the end image using Vector Math → Multiply Add. Multiply RGB
   by (100,160,120) and add (0,−80,−60). The result is stock (X,Y,Z)
   in mm. X follows the blank, Y runs right and Z up on either section.
   X is 24.5 on A and 27.5 on B. Connect this output to your grain.
   In our example the two Dot Product nodes and offsets place the ring
   centre at (−11 − 0.28X, −8 + 0.09X) in YZ. The radius drives a
   6 mm period. Change the two mix colours to replace the finish.
4. Use Separate Color → Red on each scalar image. Visibility is already
   the open fraction from 0 to 1. Multiply distance by 100 and add −40
   for signed mm, negative inside, zero on the outline. This encoding
   can carry −40 to +60 mm. Use **Greater Than** with 3.71 at 1× or
   3.36 at 2× in both materials. Multiply that result by visibility.
   Multiply Add with −0.49 and 0.73 feeds Principled Roughness. A clear
   exposed point reads 0.24 and every protected point reads 0.73.
5. To replace a cut, load its newly registered end image. To change
   resolution, swap all four images and adjust the two margin nodes.
   The test needed four file choices per density, a shared UV convention,
   these unit conversions and no repaint. A final face can instead use
   a finished end image if the studio needs no editable depth or gloss.

## What survived measurement

The cover occupies x = [−20,24] mm across the full depth at a 500 mm
gap. The three x offsets are −48, −24 and 0 mm with weights 1, 2 and 1.
Edges block. The reference projects three intervals back onto the plane.
This finite fraction says nothing about actual moisture. The distance
reference checks all four segments of the closed rectangle
[−50,50] × [−30,30] mm. An open line lacks this sign. Missing blockers
or a missing stock mapping cannot be inferred from a picture.

[The numeric check](check.py) evaluates the studio finish directly on the
CSV values. [The Blender replay](studio.py) separately loads only PNGs
and taps the actual node wires into emission, using 32-bit linear EXRs.
The scripts compare both with the same physical construction at every
cell centre and 28 named probes per density. Cell (i,j) starts from the
lower left at (−80 + (i+½)/p, −60 + (j+½)/p) mm for p pixels/mm.
The direct CSV route and its finish differed by at most 7.11 × 10⁻¹⁵.

| Maximum absolute error against centre references | 1 pixel/mm | 2 pixels/mm |
|---|---:|---:|
| Source cells / evaluated faces × cells | 19,200 / 38,400 | 76,800 / 153,600 |
| Any stock component, mm | 0.001191 | 0.001206 |
| Signed distance, mm | 0.000763 | 0.000765 |
| Open fraction | 0.00000763 | 0.00000763 |
| Roughness | 0.00000372 | 0.00000372 |
| Linear base colour component | 0.000501 | 0.000513 |

Both read the stock gap as 2.999924 mm. Rounding to 16 bits alone
allows half a code step, e.g. 160/(2 × 65535) mm along Y. The local
checks allow 0.0015 mm per stock component, 0.001 mm for distance,
0.00001 for visibility, 0.000006 for roughness and 0.0015 per linear
colour component. These are trial checks for this encoding and shader.

### Where a sampled answer changes the decision

Twelve additional physical points were queried in Blender at both densities
on both faces, including exact ties. [Measurements](measurements.json)
list these observations. The error arrays follow X, Y, Z, open fraction,
distance, roughness, linear R, G, B. The nearest centre may fall on either
side of a tie.

- Exact distances at (0,0), (50,0), (53,0) mm are −30, 0, +3 mm.
  The 1× map reads approximately −29.5, +0.5, +3.5 and the 2× map
  −29.75, +0.25, +3.25. More bits alone cannot restore the boundary.
- At (52.11,32.11) mm the true gap is 2.984 mm. The nearest cells
  report 3.536 and 3.182 mm. Testing only for distance above 3 would
  permit gloss in **4 and 20 cells** overlapping the protected interior
  of the margin. These counts come from applying that test to the
  measured distance and checking each square's nearest point.
- Add half a cell diagonal and the decoding tolerance to 3 mm, then
  round upward to hundredths. The 3.71 / 3.36 thresholds had **zero**
  intrusions and left **335.73 / 168.73 mm²** extra satin per face
  compared with the ideal rounded rectangle. At (53.85,0.18) mm
  the coarse map keeps satin and the finer one permits gloss.
- At (24,42.125) mm the exact inclusive fraction is 0.25. Both nearest
  lookups returned 0.500008. Use geometry for an exact blocker edge.
  Neither this protection bound nor these samples cover filtered mips.

## Replay from the Via root

Use Python 3 with NumPy and Blender 5.3. The local run used NumPy 2.0.2
and Cycles CPU. Two batches of six diagnostic renders took about 0.05 s
and 0.07 s once loaded. The studio view took about 2.8 s. The camera
is orthographic, 344 mm wide, with a 320 × 26 mm area lamp at (0,50,200)
mm, seed 0, 24 samples and 1100 × 440 output. The preview above is WebP.
Only the EXRs were used for numeric shader checks.

```sh
python3 -B docs/reports/appearance/a8/feed/generate.py
mkdir -p target/a8-consumer
HOME="$PWD/target/a8-consumer" TMPDIR="$PWD/target/a8-consumer" \
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
  --python-exit-code 1 --python docs/reports/appearance/a8/consumer/studio.py \
  -- target/a8-feed target/a8-consumer
python3 -B docs/reports/appearance/a8/consumer/check.py target/a8-feed target/a8-consumer
```
