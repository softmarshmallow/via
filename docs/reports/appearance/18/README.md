# Appearance 18 · The same edit through a coding agent

**3/3 pairs delivered and verified · Accepted by the owner on 20 December 2026.**
[Trial plan](../../../appearance/plan.md#18--human-direction-and-agent-operation) ·
[Worksheet](../../../../examples/appearance/TRIAL.md) · [Roadmap](../../../appearance/roadmap.md)

**[Performance update](performance.md) · [Before and after](speed.png).**
The tables below preserve the first run. In a fresh comparison the
full Appearance workflow took 0.35–0.38 s per edit after optimization.
All 15 paired Godot views matched the previous implementation.

## Owner assessment

The owner accepted the completed comparison and asked to close milestone
18 after reviewing the [results and timings](performance.md). This is one
decision about the sequence as a whole, including undo. The owner did
not rank the two workflows or give individual scores for the images.
Human review time and total time saved remain unknown.

The study supplied the plaque and the three edits. The owner chose to
direct a coding agent and asked it to handle routine decisions without
stopping for approval. Codex operated both routes, carried the ash into
the remaining steps and saved each revision. The measurements below
describe the delivered work. The owner's decision closes the trial.

| Step | Game views | Verified result |
|---|---|---|
| 1. Replace walnut with lighter ash | [Wood](wood.png) | Matched outputs after aligning texture resizing. |
| 2. Widen the matte band to at least 7 mm | [Border](border.png) | No glossy cell entered the band. The two methods differed at eight corner cells. |
| 3. Undo only the last edit | [Undo](border.png) | Both returned to ash at 3 mm. Every captured view matched. |

**Practical finding.** This prepared recipe saved the agent from writing
two plaque-specific scripts. The ordinary edits were faster to rerun.
The game result alone gives little reason to choose between them on
this plaque. Keep the simple route viable. No new shared helper follows
from this comparison.

## First pair

![Original walnut, ordinary ash and Appearance ash at three viewing angles in Godot](wood.png)

Keep the illustration, metal, shape and surface finish. Both edits
changed all 51,076 wood pixels and zero pixels in the illustration or
metal. The model and packed finish image were unchanged. The game
files of the two matched edits were byte-identical. The [readback](wood.json)
found zero differing screen pixels between them at all three views.
The [original close and play views](../19/README.md#19--inspect-godot)
also matched the starting capture. A common build ID alone cannot
distinguish these materials.

| Agent work | Without Appearance | With Appearance |
|---|---|---|
| Material operation | [New script](ordinary.py) keeps the central rectangle and metal, then fills the remaining wood from the supplied ash image. | Existing [drawing](../../../../examples/appearance/studio.py) writes the measured data. The [reader](../../../../examples/appearance/enamel.py) rebuilds the finish without Via installed. |
| Preparation specific to this edit | One 24-line script for the supplied plaque, including comments and blank lines. One filter adjustment. | Two existing commands. No custom material code. The prepared recipe already fits this plaque. |
| Median time to rerun material commands | 0.145 s | 4.13 s, including 3,050,547 bytes of intermediate files |
| Delivered glTF and two images | 73,296 bytes | 73,296 bytes |

**What the comparison isolates.** The ordinary route can preserve the
existing finish map. The full Appearance handoff recomputes coordinates,
distance and visibility even for this colour change. A simple swap worked
here. This measures the two chosen workflows on a known example.
It says little about a new studio asset.

## Border and undo

![Upper-left corner of the ash plaque before, during and after widening the matte border, in both workflows](border.png)

The darker area outside the brass is the wider matte band under an
inspection light. Only roughness changed. The wood colour, illustrated
plate, metal, model and bindings stayed fixed. Both runs used the same
320 × 240 nearest-sampled maps. The [measurements](border.json) check
the closest point of every glossy cell to the plate, including corners.

| Observed on this machine | Without Appearance | With Appearance |
|---|---:|---:|
| New material code for the border | [24 lines](border.py) | None |
| Roughness pixels changed from 3 mm | 5,644 | 5,652 |
| Closest glossy cell after widening | 7.018 mm | 7.071 mm |
| Cells violating the 7 mm minimum | 0 | 0 |
| Median border regeneration | 0.144 s | 4.19 s |
| Median undo by rebuilding from source | 0.151 s | 4.19 s |
| Frames identical to ash after undo | 5/5 | 5/5 |

The ordinary script enlarged the matte selection using the nearest
point of each pixel. Appearance changed `--margin 3` to `--margin 7`.
Its reader protects the whole pixel using the half diagonal and the
decoding allowance. This kept two extra pixels matte at each corner.
The difference between methods affected 32 screen pixels close up,
four at play distance and ten at a glancing angle in 1,200 × 540 frames.
The minimum is met by both methods. This is not a test of an exact edge.

The full Appearance handoff recomputed an unchanged distance image,
visibility image, coordinate image and sample table. The source image
also stayed identical. This explains work the ordinary mask edit could
skip. The agent used the existing handoff as supplied for all three edits.

For undo each route regenerated the first ash recipe from its own
sources in a fresh folder. The game reopened both new builds. The
two PNGs, glTF and pack matched their saved bytes in each route.
All eight files in the restored handoff also matched. In addition to
the three regular views, the border and undo runs include two views
of the upper-left corner. No original frame stood in for a rebuilt one.

## Method

The same agent ran the ordinary edit first for the wood and the border.
For undo the agent ran Appearance first. Both
started with separate copies of the existing [studio plaque](../19/prepare.py),
a 160 × 120 mm face, a centred 100 × 60 mm plate, a 3 mm matte margin,
two samples per mm and the same [source art](../../../../examples/appearance/rail/ASSETS.md).
The original came from the Appearance example. The agent knew that
recipe. The ordinary process had only the existing asset, the declared
sizes and artwork, NumPy 2.5.5 and Pillow 13.0.0. Each result went
through the ordinary pack, build and loader checks in Godot 4.7.2
Compatibility on an Apple M4 Pro. Both routes used the same camera
and lights per view. A lower light reveals reflections in the last row.

**First attempt retained.** I initially used bicubic resizing for the
ordinary material. The reader uses Lanczos. This affected 36,543 wood
pixels by at most six levels per colour channel. I matched that one
setting before visual review. The [record](wood.json) includes the
first attempt as a control. No human correction was required to find it.

**Time boundary.** For each task, after one warm-up per route, four more pairs alternated
which ran first. Each used fresh destinations. The [wood](wood.json)
and [border and undo](border.json) timings
include process startup and file writes. All repeats reproduced the same
four asset files for their respective route and task. Installation,
agent reasoning, code writing, the first
filter adjustment, verification, game builds, rendering and human review
are outside these medians. Total authoring time and human preference
are unknown. No conclusion about time saved follows from these runs.
