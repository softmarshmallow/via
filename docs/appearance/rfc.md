# RFC · Via Appearance

**Scope ratified · R87 · 20 December 2026 · Challenge 155**

[Ratified scope](#ratified-scope) · [Responsibilities](#decision-matrix) ·
[Evidence and limits](#what-the-studies-established) · [Four comparison results](validation.md) ·
[Roadmap](roadmap.md) · [Delivery plan](plan.md#path-to-a-standard-feature) · [Full review notes](review-notes.md)

The owner approved the nine decisions and their initial limits as one
scope ruling. [Via Appearance](../charter.md#via-appearance) is a maintained,
optional offline authoring responsibility. [R87](../doctrine.md#5-rulings)
records the decision. The `libvia` wheel has carried it since 1.0.0a3, starting with the [direct measurements](../sdk-workflow.md#measure-a-surface).
The owner approved [Draft 2](../../spec/appearance.md), its numerical
limits and the [conformance cases and reference vectors](../../spec/appearance.md#8-conformance).
The [initial handoff](../sdk-workflow.md#hand-off-data-to-a-material-artist)
uses registered data images, a table and optional direct probes.
[Installed verification](../reports/appearance/19/README.md) covers all
70 vectors. The owner [accepted the human-directed trial](../reports/appearance/18/README.md#owner-assessment),
completing [20/20 milestones](roadmap.md#final-readiness-review).

An artist shortens a painted door. The scratches on surviving timber
stay where they were. The chipped strip goes with the offcut. A maker
who wants wear along every new bottom edge can choose that instead.
Move the handle before drilling and there is no old seat. Move it
after use and the author can preserve the earlier footprint.

![Door before and after a 112 mm cut, with the surviving scratches and exposed timber](../reports/appearance/entrance-cut.webp)

This [study](entrance.md#shorten-the-door) demonstrates one artist's
choices. The test for the maintained workflow is whether another maker
can repeat the edit, use their own artwork and still deliver an ordinary game asset.

## Ratified scope

The owner approved the following text and limits for
[challenge 155](../challenges.md#the-list) under
[doctrine §4](../doctrine.md#the-second-edit-in-appearance).
The [review record](review-notes.md) preserves the options considered.

> Via maintains optional offline material authoring for standalone
> assets and explicitly selected placements. Offer editable starting
> finishes with a defined layer order and replaceable ingredients.
> Let a studio take the geometric results into its own material through
> programmatic access or an offline handoff with declared precision.
> Preserve declared relationships through supported edits. The maker
> owns sources, history, exceptions and any fallback for a particular
> output. Label uncertain previews and hold unresolved exports and
> dependent results. Continue independent work. Share compatible
> results by default, rechecking assignments on a requested offline
> rebuild. Deliver ordinary assets. Keep supplied models, images and
> masks usable independently. The game owns rendering.

**Initial limits of R87**

| Include | Leave outside the commitment |
|---|---|
| A painted wood recipe and a placement-dependent example. Retain scale, saved selections and explicit edge rules across known rigid cuts, turns, substitutions and undo. | Inferred interiors, inferred wear, correspondence by name, arbitrary layer ordering, a general material editor or a catalogue covering all nine families. |
| The three results in [decision 03](#decision-03--which-calculations-merit-maintenance), starting with a declared rigid frame, specified paths through rectangular covers and distance to a planar rectangle. Distinguish geometric queries from sampled approximations. | A mandated algorithm, file encoding or public helper per calculation. No claim of exact map boundaries, filtered results or physical weather simulation. |
| Opted-in placements with stable identity and a known way to select an asset. Recheck the placement and binding after preparation. Preserve separate source decisions when outputs can share. | Rewriting arbitrary generators, merging unrelated asset identities, solving placement feedback loops or changing the compiler, pack, build format or game loader. |

The [four comparisons](validation.md) support that boundary under
[doctrine §4](../doctrine.md#4-how-a-challenge-is-ruled). Fixed UVs
already preserve the surviving face through a cut. Removing a saved selection can recolour
wood by mistake. Removing revision checks can put an obsolete model in
a valid pack. Removing reassignment can leave an old shelter pattern
on a pad after its cover moves. Existing world terms express the successful cases. Keep the
additional responsibility in offline authoring. No new engine noun is
justified.

### What ratification changed

The [charter](../charter.md#via-appearance) now includes Appearance
alongside [Craft](../charter.md#via-craft). The [asset-making exclusion](../charter.md#what-we-do-not-own)
continues to cover work beyond those workflows. R86 remains in force.
Neither workflow requires the other. Rendering, live weather, gameplay
and runtime generation remain outside Via.

| Milestone | Status and evidence |
|---|---|
| Scope | Ratified in R87. The [layer map](../layers.md) records ownership. The [four comparisons](validation.md) bound the commitment. |
| Codification | The [chapter](../../spec/appearance.md), [painted rail](painted-rail.md) and [cases and vectors](plan.md#conformance-review) are approved. |
| Implementation | The installed SDK covers [measurements](plan.md#sdk-access), [handoff](plan.md#offline-studio-handoff), [painted wood](plan.md#standalone-painted-rail), [edits](plan.md#cut-turn-and-reassemble), [uncertainty](plan.md#replace-unrelated-timber), [replacement and interruption](plan.md#replace-a-complete-group) and [selected placements](plan.md#rebuild-selected-placements). [Godot readback](../reports/appearance/19/README.md#19--inspect-godot) covers simultaneous variants. |
| Distribution | No publication or release was authorised by this ruling. |

## The nine decisions

### Decision 01 · Why maintain appearance authoring?

**B · Offer a maintained optional workflow.** Serve Via's own objects
and worlds with useful defaults, artists making standalone assets or
worlds, and studios keeping their own materials. Artists may still
supply a complete model or image and skip appearance authoring.

### Decision 02 · How far should Via go?

**B · Expose facts and selected calculations.** Identify the source,
reference frame, units, assumptions, valid range and limitations of each
result. Keep authored history and visual choices explicit. A weighted
fraction of open paths says nothing by itself about water depth, human
use, corrosion or growth. See the [primary-source classification](science.md).

### Decision 03 · Which calculations merit maintenance?

**B · Maintain all three results within the initial limits.** The
[outside material](validation.md#v2--a-studio-keeps-its-own-shader) used
all three. Maintain their meaning within the limits above. The
[SDK guide](../sdk-workflow.md#measure-a-surface) names the direct calls.
The [first independent material](../reports/appearance/08/README.md)
uses 16-bit data channels. Additional encodings remain open.

| Result | Maker supplies | Reusable result and the first limit |
|---|---|---|
| Original material coordinates | Physical scale and the relationship of each rigid piece to its original blank or panel | Where to sample a surviving point or new face in the source. The source must supply any hidden interior. Preserve material lost to the saw as a gap in the original coordinates. |
| Directional visibility (방향별 가시성) | Receiving points, blockers, directions and weights | The fraction of total weight on open paths at each point. Start with planar receivers and rectangular covers. Missing blockers cannot certify open sky. |
| Distance to a selected boundary | A point and a declared rectangular boundary in the same plane | Nearest distance in physical units, plus inside or outside where a closed region defines it. The artist chooses the margin and effect. |

### Decision 04 · What should an artist receive?

**B · Support both paths.** A developer can use results without Via's
finish. An artist can transfer them to a material tool offline without
writing integration code. A frame can carry coordinates. A sampled map
can carry distance or visibility if its alignment, resolution, range,
units and treatment as data survive the transfer. A game can take only
the finished asset. For each sampled handoff, state the sample location,
filter, quantisation and edge behaviour. A narrow clearance may need a
conservative allowance or a direct geometric query.

### Decision 05 · Who supplies the starting finish?

**B · Supply complete editable finishes.** A maker can start with
geometry, choose a usable starting look and replace its inputs. Painted
wood is the first recipe, informed by a [chest](chest.md#three-finishes)
and [door](entrance.md#shorten-the-door). No specific catalogue is approved.

### Decision 06 · Who chooses the layer order?

**A · Each recipe defines its structure for now.** Keep its ingredients
replaceable, including images and masks. Revisit artist-defined ordering
when independent makers repeatedly have to repaint masks or request
special controls. Studios can compose their own effects outside the recipe.

### Decision 07 · What survives an edit?

**B · Preserve declared relationships on supported edits.** A scratch
follows surviving timber. A chosen band follows the current edge.
A prior fitting mark follows its panel. A new cover changes current
shelter while old stains remain attached. The author declares the
history. A known cut can remove a mark. A similar-looking replacement
with no correspondence requires review. Keep the original source for undo.

### Decision 08 · When can a rebuild replace the previous asset?

**B · Allow a labelled preview and hold an unresolved export.** Name
the part, mark, missing relationship, affected output and remedy. Let
the artist remap, supply a mask, remove a mark deliberately or permit
a specific fallback. Absent such permission, preserve the previous
export as an earlier revision. On first export produce no final asset.
Unattended work reports the unresolved result and continues independent
outputs. A dependent candidate cannot claim the old result as current.

### Decision 09 · Who assigns the finish to each placement?

**B · Share by default.** The maker selects which objects respond to
placement. During a requested offline rebuild Via maintains their finish
assignments. Two placements can share a matching result today and
diverge after an edit. Keep their source decisions independent. Show
which placements and outputs changed. Preserve the default when no
placement has been selected.

### Optional follow-up on finish counts

[Enforcing a finish limit](review-notes.md#optional-follow-up-on-finish-counts)
is outside R87. No finish count limit was adopted.

## Decision matrix

The engine here means Via's world compiler. The SDK is the public access
path. The optional Appearance library owns the material work.
The game engine draws the result.

| Boundary | Available today | Responsibility and limit under R87 |
|---|---|---|
| **Via engine and asset contract** | [Asset transforms and instance columns](../../spec/build.md#7-assets-and-materials), stable names, bounds, diagnostics and [model bindings](../../spec/assets.md#22-sources-and-the-keys-each-takes) | Keep the existing world vocabulary, pack and build format. Continue to resolve placements and check assets. No recipe evaluation, inferred history, new world material type or mandatory bake. Ground [paint materials](../../spec/assets.md#26-materials) retain their existing meaning. |
| **SDK and authoring host** | [Host build and check](../sdk-workflow.md#operations-and-ownership), checked files and selected authoring modules including [`appearance.measure`](../sdk-workflow.md#measure-a-surface), [`appearance.transfer`](../sdk-workflow.md#hand-off-data-to-a-material-artist), [`appearance.painted_wood`](../sdk-workflow.md#paint-a-wooden-face) and [`appearance.recovery`](../sdk-workflow.md#review-an-uncertain-replacement). | Give tools documented access to the results and diagnostics. A host coordinates checked inputs, conversions, output selection and verification. Add convenience readers only for demonstrated gaps. No new worker protocol or private compiler access is proposed. |
| **Appearance library** | [Direct geometry](plan.md#direct-calculations) runs independently of a finish. [Plant-specific preparation](../../spec/vegetation.md#axes-and-appearance) and [finished Craft images](../../examples/craft/finishes.py) provide examples. | Own supported calculations, replaceable recipes, offline transfer, edit checks, labelled previews, fallbacks and placement-specific preparation. Remain usable without a world. Reuse existing geometry where its assumptions fit. |
| **Maker and Craft** | A drawing may know the blank, cuts, local frames and named parts. Outside assets may contain only a finished mesh. | Choose the surface, scale, recipe, masks, prior state and exceptions. Craft can supply source relationships. Keep an ordinary supplied model usable with no Craft record. |
| **Game and renderer** | The [Godot pack path](delivery.md#three-routes-in-the-same-player) preserved the opaque images tested. | Own shading, lighting, live weather, residency, frame time and visual acceptance. Studios can consume selected data using their own shaders. Changes to static world GLB export are separate. |

### How an edit reaches the game

**Standalone.** A maker supplies geometry, source artwork and any
relationships the recipe needs. Prepare the result offline. Either take
the reusable data into another tool or bind the chosen finish to an
ordinary model. The model can travel alone with its referenced files or
through a pack. No world, compiler run or placement history is needed.

**Opted-in placements.** The [placement comparison](../reports/appearance/a8/world/README.md)
used two checked stages under [decision 09](#decision-09--who-assigns-the-finish-to-each-placement).

1. Resolve the source world with ordinary assets. Read [stable instance
   names](../../spec/build.md#8-instances), transforms and relevant
   geometry from the checked result and declared sources. The maker
   identifies receivers and blockers. A bounding box cannot tell us
   where a window is.
2. Prepare only the requested local effects. Include source versions,
   scale, mappings, masks, history, recipe choices, declared seeds and
   relevant placements in the inputs. A world build ID alone misses a
   change to an old stain. Keep sources separate from disposable outputs.
3. Stage ordinary assets and their assignments as candidate inputs.
   Build and check the resulting candidate. Compare placement, geometry
   facts, selection and bindings against the intended edit. Hold affected
   results if a reassignment changes the very facts used to derive them.
   Never rewrite the checked build in place or silently repeat the cycle.
4. Deliver the coherent version. Compare the loaded result, the untouched
   neighbour and undo. A fallback for a distant copy cannot excuse an
   unresolved close version.

The project script changed one hand placement and one generator input
in separate trials. Both reused the same drawing. Fixed pack references
also worked. The script recovered sharing after undo. A generator that
cannot accept the selection remains outside the demonstrated route.
Identify the missing operation in a real consumer before proposing any
core or SDK extension.

## What the studies established

| Evidence | What it supports | Limit |
|---|---|---|
| [Twelve comparisons in nine families](synthesis.md) and [entrance baseline 01](entrance.md#visual-baseline-01) | A solid can answer repeated cuts. A new image can suffice on the final face. The frozen doorway shows the combined edit. | Visual evidence from bespoke work. The stylised treatment is a demonstration only. |
| [A5 · Independent radio drawing](authoring.md#a5--a-brass-plate-on-a-survey-radio) | A decal or earlier mesh reproduced 18 of 18 exports after removal of direct outline access. | Known coordinates and scripted alternatives. No independent artist timing or proof of a general history service. |
| [A6 · Two platforms](authoring.md#removing-the-shelter-calculation) | Three rectangles matched all ten masks. Removing the spill changed 106,398 colour pixels at the same placement build ID. | The calculation was local. It supplied no climate prediction or arbitrary mesh support. |
| [A7 · Godot](delivery.md#two-placements) | Seven direct and pack configurations matched decoded opaque images. Updating one pad changed the intended side only. Distinct pad finishes cost another texture in this test. | Prepared assets selected by the maker. No automatic reassignment, general game performance result or installed authoring workflow. |

### A8 results that affect the ruling

| Comparison | Finding and disposition |
|---|---|
| [V1 · Independent drawing](validation.md#v1--one-recipe-two-drawings) | A fixed image and fresh ends matched eight tag states. Colour selection failed on 256 exposed wood pixels. Keep editable masks and ordinary mapping. A universal stock helper has yet to show an advantage. |
| [V2 · Outside shader](validation.md#v2--a-studio-keeps-its-own-shader) | The numeric and Blender routes recovered all three results at 96,000 sample centres. A visibility edge read 0.50 instead of 0.25 and a 3 mm margin leaked at both densities. Separate point and image guarantees. |
| [V3 · Export recovery](validation.md#v3--a-valid-file-can-be-the-wrong-one) | Via accepted valid stale and mixed packs. Six of fourteen scripted jobs held uncertain results while all fourteen independent updates completed. Put the revision check in authoring. The holds were rehearsed. |
| [V4 · Checked placement](validation.md#v4--a-placement-changes-without-a-new-world-concept) | Seven Godot frame pairs matched. Sharing compatible asset IDs took one, then two, then one texture resource. The study caught a 20 mm change in placement. Keep assignment and verification in the offline host. |

## What remains after ratification

The second maker and outside consumer were independent coding agents.
No independent human artist tested ease of use. R87 makes no claim
about artist time saved and sets no deadline or numerical tolerances.
The installed [replacement and game checks](../reports/appearance/19/README.md)
now include a stopped writer, an overlapping reader, stale and mixed
files, unselected neighbours and two simultaneous placement edits.
The implementation uses an optional offline authoring library and the
existing SDK. Neither the engine format nor the game loader changed.

In [18](plan.md#18--human-direction-and-agent-operation), the owner
directed a coding agent through the same image change, margin edit
and undo with and without Appearance. The owner accepted the sequence
without ranking the workflows. Unaided operation by an independent
artist remains unmeasured. Keep broader cases outside support until
demonstrated. See the [evidence limits](plan.md#validation-and-remaining-checks).

Follow the [contribution sequence](../../CONTRIBUTING.md#how-work-is-done)
for any new mechanism. The [delivery plan](plan.md#path-to-a-standard-feature)
separates ratification, codification, implementation and installed verification.
