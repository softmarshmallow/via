# Appearance 18 · Material regeneration before and after

**Three edits, 12.93 s to 1.10 s.** The sum of the three Via medians
fell by 91.5%. The ordinary edits took 0.46 s together. These are local
measurements of the material commands on the [same plaque](README.md).
They exclude game builds, frame rendering, agent work and human review.

![Material times with the same close view and border crops from both versions in Godot](speed.png)

| Edit | Ordinary | Via before | Via after | Speedup | Via after / ordinary |
|---|---:|---:|---:|---:|---:|
| Replace walnut with ash | 0.151 s | 4.245 s | 0.354 s | 12.0× | 2.34× |
| Protect at least 7 mm | 0.149 s | 4.287 s | 0.369 s | 11.6× | 2.48× |
| Undo only the border change | 0.161 s | 4.395 s | 0.379 s | 11.6× | 2.36× |

The [original trial](README.md#method) recorded 4.13–4.19 s with
Appearance. The table above uses **fresh runs of all three routes**.
The unmodified Via build took 27.3–28.8 times as long as the ordinary
scripts in this comparison. [Individual timings and file hashes](timings.json)
include every run, including the slowest undo at 5.47 s.

## Where the time went

Each edit requested a complete transfer of coordinates, distance and
directional visibility over 320 × 240 cells. The previous writer handled
each centre as an independent point. It rechecked the same directions,
projected the same cover, computed exact fractions and constructed three
answers 76,800 times. The [profile and package comparison](verification.json)
records the call counts. In a separate profile of the border edit, visibility
alone accounted for about 54% of the instrumented transfer time.
The ordinary scripts only modify the colour or roughness they need.

The [transfer](../../../../lib/appearance/transfer.py) now validates the
request through the point queries once, then [evaluates rows](../../../../lib/appearance/_rows.py).
Coordinates advance in exact increments. Each projected cover blocks a
closed interval on each row. Overlaps on one path count once. A bounded
cache reuses identical distances during one write. The writer packs
whole rows. It still writes every centre to the CSV and all three RGB16
images. Explicit probes keep their own coordinates and precision.
Nothing carries over between writes. The SDK, file formats, drawing,
independent material and runtime loader are unchanged.

| Median by command | Writer before | Writer after | Independent reader after |
|---|---:|---:|---:|
| Ash | 4.070 s | 0.180 s | 0.174 s |
| Wider border | 4.110 s | 0.184 s | 0.181 s |
| Undo | 4.218 s | 0.191 s | 0.186 s |

The **writer alone improved 22.0–22.6×**. The reader now takes about
half the time. It starts a second Python process, checks the
3,050,547-byte handoff, reads the entire sample table and builds the
material independently. The ordinary scripts run in a single process.
Keep that route available for simple edits. Each total above is the
median of per-run sums. Command medians need not add to that total.

**A second drawing.** The [two cut ends](../08/produce.py) preserve the
3 mm saw loss and include five direct probes at each resolution.
Writing both grids (160 × 120 and 320 × 240) took 6.189 s before and
0.218 s after, a 28.3× speedup. All 14 files matched. This measures
the writer only, with one warm-up and four alternating timed pairs.
The [record](verification.json) includes the output hashes.

## Checks on the result

- [70/70 named vectors](vectors.json) in 126 installed tests, zero skips.
  Both installations used the same four fixture digests and vector assignments.
  The four CLI cases and ten fixture checks passed separately.
- The broader Python run passed 1,469 checks and skipped two that
  require the installed Craft package. Both passed on the isolated wheel.
  All 22 distribution tests and the repository checks passed.
- The new [work check](../../../../lib/appearance/test_transfer.py) failed
  first with 769 calls to each query on 32 × 24 cells and one probe.
  The new path uses two per quantity. [Rounding checks](../../../../lib/appearance/test_sampling.py)
  cover exact half steps, adjacent fractions, negative strides and
  out-of-range values. Late failures leave no destination.
- Two versions of the installed writer matched all 1,355 output files
  for 240 further grids with rotated axes, partial channel sets, off-grid
  probes and overlapping covers. Ten invalid or unresolved requests
  returned the same reasons and outcomes.
- All eight handoff files and four game files matched per edit across Via
  versions, including the restores. The [Godot readback](readback.json)
  checked ten builds including the original walnut. It compared the two
  loaded maps against the glTF bindings and found **zero changed pixels
  in 15/15 paired frames**. Undo restored all five views in every route.
- At 7 mm, the nearest glossy cell was 7.071 mm away for both Via builds
  and 7.018 mm for ordinary. Both satisfied the requested minimum. The
  eight extra matte cells in Via still changed four pixels at play distance
  compared with ordinary. No picture or metal pixels changed in the ash edit.

## Repeat the timing

Use separate environments for the two development wheels. The [timing
record](timings.json) identifies them by input fingerprint. Give both
Pillow and use a third Python with NumPy and Pillow and no Via installed.
Run from the checkout with a fresh destination.

```sh
"$PLAIN" -IB docs/reports/appearance/18/speed.py "$BEFORE" "$AFTER" "$OUT"
```

The [driver](speed.py) checks the drawing, independent reader and original
art for byte equality before running. Each edit gets one warm-up and six
timed runs per route, covering all six orderings. Each command starts
a new interpreter and writes to a fresh folder. File comparisons take
place outside the timer. Undo rebuilds from source. The measurements
used Python 3.12.12, NumPy 2.5.5 and Pillow 13.0.0 on an Apple M4 Pro.
The separate captures used Godot 4.7.2 Compatibility. Performance on other
machines can vary. The owner [accepted the sequence](README.md#owner-assessment)
and closed milestone 18 without ranking the workflows.
