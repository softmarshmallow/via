# Via Appearance · Roadmap to a standard feature

**20/20 complete** · **17/17 implementation and verification** · 20 December 2026

**Ready for maintained, optional offline authoring under [R87](rfc.md#ratified-scope).**
The owner [accepted milestone 18](../reports/appearance/18/README.md#owner-assessment)
after the three paired edits and the performance rerun. All five stages
are complete. [Final readiness review](#final-readiness-review) ·
[Trial plan](plan.md#18--human-direction-and-agent-operation) ·
[Worksheet](../../examples/appearance/TRIAL.md) ·
[Results](../reports/appearance/18/README.md) ·
[Wood](../reports/appearance/18/wood.png) · [Border and undo](../reports/appearance/18/border.png)

[Installed results](../reports/appearance/19/README.md) ·
[Cover edits](../reports/appearance/19/placement.png) ·
[Undo](../reports/appearance/19/undo.png) ·
[Close and play views](../reports/appearance/19/delivery.png)

| Stage | Done | Milestones | What becomes possible |
|---|---:|---|---|
| [Specify and review](#specify-and-review) | **3/3** | 01–03 | Two people can agree on what each edit should do. |
| [Calculations and access](#calculations-and-access) | **5/5** | 04–08 | A studio can use Via's measurements with its own material. |
| [Painted wood and recovery](#painted-wood-and-recovery) | **5/5** | 09–13 | A maker can edit a standalone asset and safely replace an export. |
| [Selected placements](#selected-placements) | **3/3** | 14–16 | Moving a cover changes only the intended finishes on rebuild. |
| [Installed acceptance](#installed-acceptance) | **4/4** | 17–20 | A person can direct changes through a coding agent and review the result in Godot. |

## Final readiness review

**Decision · In the `libvia` wheel since 1.0.0a3 ([R88](../doctrine.md#5-rulings)).** The [closing checks](../reports/appearance/19/README.md#closing-verification)
verified the installed SDK, library, drawings and worker on macOS arm64.
All 26 close and play views across 13 Godot builds matched the earlier
captures. No milestone remains open. The [wheel workflow](../distribution.md#python-wheels-on-pypi) runs the
drawings and all 70 reference vectors on six platforms.

| Area | Supported now | Limit |
|---|---|---|
| Engine and game | Ordinary assets and checked packs load with no Appearance dependency. The [13 Godot builds](../reports/appearance/19/README.md#19--inspect-godot) include a supplied model and unmodified texture. | Shading, lighting and live weather stay with the game. Static world GLB export does not preserve the tested texture bindings. |
| Python SDK | [Direct measurements](../sdk-workflow.md#measure-a-surface) and [registered data](../sdk-workflow.md#hand-off-data-to-a-material-artist) support outside materials. A reader without Via reproduced all four plaque files. | Use declared geometry and frames. Sampled minimum margins require the stated filtering. Exact edges need direct measurements or geometry. |
| Appearance library | Editable painted wood, explicit damage and fitting history, checked replacement and opt-in placement rebuilds. Compatible deliveries share again on undo. | The author supplies history and exceptions. Recovery covers one writer on a local filesystem with atomic replacement. Recipes have a fixed layer order. |
| Human-directed use | The owner accepted the wood change, wider border and undo as one [agent-operated comparison](../reports/appearance/18/README.md#owner-assessment). | This trial establishes no preference between routes, unaided artist usability or human time saving. |

The [performance rerun](../reports/appearance/18/performance.md) reduced
the sum of the three Via command medians from 12.93 s to 1.10 s. All
15 paired game views matched pixel for pixel. The ordinary scripts took
0.46 s combined and remain useful for simple edits. The [nine research phases](plan.md#sequence)
and scope ruling precede the milestone count.

## Specify and review

- [x] **01 · Approve the behaviour.** The owner approved [Draft 2](../../spec/appearance.md)
  and the [painted rail](painted-rail.md), including the 3 mm saw loss.
- [x] **02 · Write the checks.** [Four CLI cases and 70 reference vectors](../../spec/appearance.md#8-conformance)
  are written. [Local checks](plan.md#conformance-review) passed and caught all eleven deliberately wrong results.
- [x] **03 · Approve the checks.** The owner approved the [cases and vectors](plan.md#conformance-review)
  on 20 December 2026 and authorised milestones 04–06.

## Calculations and access

- [x] **04 · Find a point in the original timber.** [8/8 vectors](../../lib/appearance/test_frame.py)
  cover cuts, turns, units and inverse transforms. At the [closed joint](../../spec/appearance.md#83-saw-loss),
  the faces retain 100 and 103 mm. An unknown piece gives no coordinate.
- [x] **05 · Measure directional visibility.** [8/8 vectors](../../lib/appearance/test_visibility.py)
  cover weighted paths, overlap and exact edges. An empty list is open.
  Missing cover information stays unresolved.
- [x] **06 · Measure boundary distance.** [4/4 vectors](../../lib/appearance/test_geometry.py)
  cover finite sides, corners and rotation. Points 0.0004 mm to either side
  remain distinguishable.
- [x] **07 · Use all three from the SDK.** [20/20 via the public API](plan.md#sdk-access).
  The [example program](../sdk-workflow.md#measure-a-surface) requests one quantity
  at a time with its frame, units, precision and diagnostics, without a world or Via finish.
- [x] **08 · Hand off to a studio.** [11/11 transfer vectors](plan.md#offline-studio-handoff).
  An [independent Blender material](../reports/appearance/08/README.md) recovered all three
  quantities at two resolutions. Both kept the 3 mm minimum clear. An exact
  boundary request held the sampled output.

## Painted wood and recovery

- [x] **09 · Make a standalone rail.** [8/8 ingredient and binding vectors](plan.md#standalone-painted-rail).
  Swap either coat, the wood, both masks and either end. [Five packs](../reports/appearance/09/README.md)
  passed. A separate retint preserved all 105 wood pixels matching the paint.
- [x] **10 · Edit it twice.** [6/6 additional rail vectors](plan.md#cut-turn-and-reassemble).
  [18/18 models](../reports/appearance/10/README.md) passed. The joint retains
  3 mm of saw loss. Undo restores the middle mark. A plain trim matches a
  crop, the active edge rule follows the new end and only a saved seat leaves a patch.
- [x] **11 · Resolve uncertain edits.** [6/6 new vectors](plan.md#replace-unrelated-timber)
  bring the rail to 15/15 and recovery to 5/7. [Nine requests](../reports/appearance/11/README.md)
  produced five labelled previews. The distant permission released one model.
  All nine independent badges finished. Each explicit repair released a checked pair and scene.
- [x] **12 · Replace a complete export.** [Only B/B passed](../../examples/appearance/rail/test_versions.py)
  for a request for B. The stale pair and both mixed pairs passed structural
  checks but stayed out. Undo and repeat restored the bindings and pixels.
- [x] **13 · Interrupt replacement.** [5/5 interruption vectors](../../examples/appearance/rail/test_interruption.py)
  passed with a stopped writer, a new process and a reader spanning selection.
  Retry rejected changed bytes, changed timber and revoked permission.

## Selected placements

- [x] **14 · Select the intended objects.** [The landing](../../examples/appearance/landing/landing.py)
  selects a hand placement and a configurable producer by full name across
  reordered rows. [Transforms](../../lib/appearance/test_placement.py) include the model pivot.
  Reading the selection without requesting a rebuild prepared zero finishes.
- [x] **15 · Split and restore sharing.** [Moving two covers](../../examples/appearance/landing/test_landing.py)
  gave **1 → 2 → 3 → 2 → 1** compatible assets. A separate saved spill changed
  at a fixed world revision. Permissions and game identities stayed separate.
- [x] **16 · Check the assigned result.** [12/12 placement vectors](../../examples/appearance/landing/test_landing.py)
  include four damaged candidates, a missing pairing and a 20 mm shift.
  The changed gap of 2,520 mm held the affected model and combined scene.

## Installed acceptance

- [x] **17 · Install outside the checkout.** [Fresh wheel installations](../reports/appearance/19/README.md#17--install-and-hand-off)
  rebuilt the drawings and verified the SDK and worker. An independent material
  ran without Via. A supplied GLB and external image worked with Appearance off.
- [x] **18 · Direct a coding agent through two edits and undo.** The owner
  [accepted the sequence](../reports/appearance/18/README.md#owner-assessment)
  on 20 December 2026. [3/3 pairs](plan.md#18--human-direction-and-agent-operation)
  reached Godot. Both routes kept the 7 mm minimum. Undo restored all five
  views per route and all eight handoff files.
- [x] **19 · Verify the game delivery.** [13/13 Godot builds](../reports/appearance/19/README.md#19--inspect-godot)
  included the outside model, both rails, studio plaque and simultaneous variants.
  Undo matched both views. The ordinary neighbour changed zero pixels.
- [x] **20 · Confirm standard support.** [70/70 vectors in 126 installed tests](../reports/appearance/19/readiness.json)
  and four CLI cases passed. [The regular checks and support record](../reports/appearance/19/README.md#20--keep-the-checks)
  link the drawings, guide, credits, redistribution terms and limits.
  The final run reproduced the [vector assignments](../reports/appearance/18/vectors.json)
  and [Godot measurements](../reports/appearance/19/measurements.json).

## How to update the count

Count each checked item once. Link its evidence on the same line and refresh
the headline and stage totals. Reopen a failed item. The count
tracks completed outcomes. For effort use the [engineering estimate](plan.md#implementation-and-verification).

**Product verification · [70/70 demonstrated](../reports/appearance/18/vectors.json).** Count each named vector once
when the real workflow satisfies all its observations. The four CLI cases
and ten fixture checks establish the starting point. Keep them passing.
For each implementation task, show the missing behaviour failing first,
then run the same check against the fix. Before sharing a new helper,
[remove it on a second use](plan.md#how-to-decide-whether-to-share-a-helper)
and record what the maker loses or has to repeat.

| Product observations | Verified | Milestones |
|---|---:|---|
| [Original coordinates, visibility and distance](plan.md#direct-calculations) through the [SDK](plan.md#sdk-access) | 20/20 | 04–07 |
| [Transfer, including direct and sampled limits](plan.md#offline-studio-handoff) | 11/11 | 08 |
| [Painted wood](plan.md#cut-turn-and-reassemble), [recovery](plan.md#replace-unrelated-timber) and interruption | 27/27 | 09–13 |
| [Placement and assignment](../../spec/vectors/appearance/placement.toml) | 12/12 | 14–16 |

[Vector files](../../spec/vectors/appearance/) · [Engine, SDK and library responsibilities](rfc.md#decision-matrix) · [Evidence ledger](ledger.md)
