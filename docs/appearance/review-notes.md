# Appearance · Review notes for decisions 01–09

**Historical record · 20 December 2026.** These notes preserve the
alternatives and recommendations as they stood during review. The owner
subsequently ratified [R87](rfc.md#ratified-scope) after the
[four comparisons](validation.md). Read the [delivery plan](plan.md#validation-and-remaining-checks)
for the remaining checks. Finish limits remain outside the decision.

[Ledger](ledger.md) · [Plan](plan.md#what-the-studies-established) ·
[Authoring and removal](authoring.md) · [Runtime delivery](delivery.md) ·
[Twelve-study synthesis](synthesis.md) · [Scientific classification](science.md)

**Owner review · Decisions 01–09 recorded.** The review ended with
[placement-dependent finishes](#decision-09--who-assigns-the-finish-to-each-placement).
The [original validation questions](#what-remains-before-a-ruling)
led to the four trials. The notes below retain their original status.

## Decision 01 · Why maintain appearance authoring?

**Owner preference B, pending review of scope.** Making a world or game
includes deciding how its objects and surfaces look. The preferred
direction is an optional, maintained Via capability for three uses.

1. **Via's own worlds and objects.** Give library authors a way to
   improve what people get by default. A finished image may be all
   that ships.
2. **Artists making assets and worlds.** Support a standalone prop
   without requiring a Via world. Use placement when a finish depends
   on its surroundings. Preserve outside assets and painted exceptions.
3. **Studios making their own materials.** Make the useful calculation
   available independently of our finish. A studio could keep its own
   stone shader and use only the pattern of shelter under a new roof.

The earlier recommendation stopped at documenting two recipes because
[A5 and A6](authoring.md) found simple substitutes. The owner's reason
to consider ongoing support is broader than saving edits on those two
drawings. The removal results still constrain which parts deserve a
shared mechanism. None of the three uses requires every world build to
generate materials.

The charter now recognises [Via Craft](../charter.md#via-craft) as an
optional offline construction workflow. [R86](../doctrine.md#5-rulings)
keeps ordinary packs independent of Craft and makes no public interface
commitment. [Texture creation](../charter.md#what-we-do-not-own) stays
with the maker's tools. Maintaining texture creation in Via would need
a separate scope decision and charter change. This review changes neither
the charter nor the asset contract.

## Decision 02 · How far should Via go?

**Owner preference B, pending the choice of calculations.** Let a studio rely on an answer whose
meaning and limits it can check without adopting our artwork. Start with
declared facts and consider narrowly defined geometric calculations under
explicit assumptions. Offer the visual interpretation separately. Treat
physical predictions as a separate commitment requiring validation.

| Scope being considered | What a studio gets | Burden and present evidence |
|---|---|---|
| A · Facts only | Placements and available dimensions. The studio derives its own mask. | Lowest added maintenance. A local reader succeeded on both platforms. The studio supplies its own projection or image. |
| **B · Facts plus selected calculations** | For example, the weighted fraction of open paths from each point, with the chosen directions and blockers. The studio chooses how to use it. | **Owner's preferred direction.** Check the geometry and assumptions independently. Our rectangular case worked. We have yet to demonstrate that maintaining it saves work for another consumer. |
| C · Predictions of material state | Quantities such as retained water or material loss over time. | Requires environmental and material inputs, observations, error bounds and ongoing validation for each supported domain. The trials have no such evidence. Defer. |

The letters in this table apply only to decision 02. An editable
appearance recipe remains possible under any of the three choices.
The [primary-source study](science.md#classify-the-claim-before-the-material)
separates geometric results, numerical estimates, physical models and
artistic choices. The choices above describe potential maintenance scope.

## Decision 03 · Which calculations merit maintenance?

**Owner preference B · All three are candidates.** Preserve the existing
placement calculation. Consider original material coordinates, directional
visibility and distance to an explicitly selected boundary. A studio
should be able to use each answer independently of Via's finishes.
The shortlist carries no commitment to three public operations.

| Responsibility | Calculation and inputs | Result someone can reuse | Recommendation |
|---|---|---|---|
| Engine and build contract | Resolve model axes, pivot, scale, turn and placement using [asset facts](../../spec/build.md#7-assets-and-materials) and [instances](../../spec/build.md#8-instances). | Where a point on the delivered model sits in the world. | Keep existing semantics. No new compiler calculation, fields or automatic baking. |
| SDK on the host | Read a checked build, identify placements by stable name and apply the published conversions. A caller can express a chosen cover in the receiving part's coordinates. | Consistent positions, directions, bounds and units for tools that work with Via worlds. | Keep the existing access path. Consider convenience conversions only if independent readers repeat the work or get it wrong. |
| Optional appearance library · 1 | Given a piece's relationship to its original blank or panel, locate each sample in the supplied material coordinates at the chosen physical scale. | A position for a studio's wood, marble or panel image, including on a new cut when the source covers it. | First candidate for standalone assets. Start with rigid pieces and a known mapping. |
| Optional appearance library · 2 | From each chosen surface point, test the specified paths against declared blockers. Sum the weights of open paths and divide by the total weight. | A spatial pattern of directional visibility, with directions and weights known. | First candidate for placed assets. Start with a flat receiver and rectangular covers. |
| Optional appearance library · 3 | Given a selected outline and a point in the same plane, find the nearest distance in physical units. For a closed region also distinguish inside from outside. | A studio chooses the width of a protected border, chip or polished band. | Start with a supplied planar outline. Keep the choice of boundary, history and visual treatment with the artist. |

### Why these three answers are different

**Turn the board.** The world position changes. The point in the original
wood stays the same. **Cut it again.** The new end needs samples at new
positions in the blank. In the [walnut comparison](walnut.md#turning-and-reassembly)
the saw removed 3 mm. Closing the gap brought the faces together in
the assembly while their original positions remained 3 mm apart.
Fitting a pattern to the new bounds would lose that distinction.
The maker must supply the relationship to the original wood. A placed
model alone cannot recover it. A [fresh end image](walnut.md#updating-just-the-end)
remains a good choice for the final cut.

**Raise the roof.** The stone coordinates and old stain stay put. The
open paths change. With [three weighted directions](science.md#one-calculation-with-three-meanings),
two different patterns had the same 50% mean. A studio could use the
local values for roughness and ignore Via's colour treatment. A hole
in the roof would invalidate the solid rectangle assumption. A box
around an unknown imported mesh cannot settle which paths are blocked.

**Move the fitting.** A declared earlier outline belongs in the original
panel coordinates from the first calculation. A design move before use
can leave no mark at all. The [radio](authoring.md#a5--a-brass-plate-on-a-survey-radio)
gave 18 identical exports with either a saved decal or selected prior
faces. Keep projecting an old outline as a recipe. A previous build tells
us which design came earlier. Only the author can say which was in use.

**Change the width of a protected edge.** Once an outline is supplied,
the third calculation measures distance from it. In the [carved stone
study](ledges.md#protecting-the-inscription) protection faded between
2.5 and 8.9 mm outside the chosen strokes. Another artist could choose
a narrower band on the same drawing. Compare the work with an ordinary
vector outline or painted mask before promoting a helper. Measuring along
a folded surface and discovering the intended edge are separate problems.

### What to leave out of the first shared scope

| Calculation | Where it belongs for now | Evidence that would change the recommendation |
|---|---|---|
| Orientation, distance to a plane and facing relative to a chosen direction | Ordinary geometry in the local drawing or material tool. Use existing [terrain slope](../../spec/fields.md#12-reading-a-field-between-posts) only for the field it describes. | A caller repeatedly loses the same meaning across coordinate frames despite the existing placement rules. |
| Curvature, cavity, wall thickness and automatic contact on arbitrary meshes | Defer generic estimators. Use known construction dimensions or the artist's mesh tools. | A recurring edit survives the simpler controls, with reference cases for scale, seams, sampling and open surfaces. |
| Grain patterns, edge polishing, wear, wet patches, patina and moss | Optional editable finishes, images or examples. Historical marks and exceptions remain supplied inputs. | Independent demand may justify a specific maintained finish. A physical prediction would separately require measurements and validation. |
| Reflections, refraction, lighting and live weather | Renderer or game. Verify what reaches the chosen reader. | A specific delivery loss warrants a separate investigation. |

### Reuse existing Via work where the question matches

The [host and step SDK](../sdk-workflow.md#operations-and-ownership)
serve different stages. A6 read checked files offline. It did not test a
new SDK reader. A standalone author can supply the source and placement
directly without compiling a world.

- [Sightlines](../../spec/static-review.md#3-sightlines) already report
  blockers for explicit segments. A transparent glass roof can stop rain.
  The author must choose the relevant blockers and provide paths that
  reach past them. Visual defaults are insufficient for that use.
- [Vegetation sky exposure](../../spec/vegetation.md#growing-toward-open-sky)
  samples diffuse sky for growth. The three directions used on the pads
  ask a different question. Keep those meanings separate.
- [Masonry panel ownership](../../spec/masonry.md#12-owned-surface-of-a-panel)
  covers permanent coplanar finishes. Removable fittings and their
  earlier footprints fall outside that rule.

**What the shortlist commits us to today.** Review these outcomes first.
Ordinary mapping, three projected rectangles and a saved decal all worked
in their respective studies. If removing a helper leaves the same amount
of work, keep the recipe and example.

## Decision 04 · What should an artist receive?

**Owner preference B · Both access paths.** A developer should be able
to use the calculations programmatically. An artist should also have
an optional offline way to take the results into another material tool
without writing transfer code. A game can take just the finished asset.

| Option | What Via would maintain | What the recipient does |
|---|---|---|
| A · Calculations within the author's workflow | Explain what each value means and let an authoring tool use it directly. | A studio writes its own transfer into another tool, including sampling and unit conversions. |
| **B · Also support an optional offline handoff** | In addition, maintain a demonstrated way to bring a useful result into an outside material tool with its meaning intact. Start with a worked example. | The artist connects the supplied result to their own material and chooses the look. A studio can still use the values directly. |

**Evidence still needed.** Try the smallest useful handoff with
the [entrance](entrance.md#visual-baseline-01). The examples below are
proposed uses. We have yet to demonstrate an independent recipient.

| Edit | What should travel | What another artist could change |
|---|---|---|
| [Shorten the door](entrance.md#shorten-the-door) | The relationship between each rigid board and its original timber, with axes and physical scale. A drawing can carry the relationship directly. | Use their own solid wood on the new bevel. A flat image alone cannot reveal the hidden interior. |
| [Move the handle](entrance.md#move-the-brass-handle) | If the maker declares a former seat, its outline in panel coordinates or the distance to it with units and side identified. | Widen the faded band without tracing the brass again. Moving it before use calls for no former mark. |
| [Shift the roof](entrance.md#shift-the-overhang) | An optional image of the weighted open fraction aligned to the stone, with directions, weights and value range explained. | Change roughness while keeping the existing stain and protected letters untouched. Moving the roof again requires a fresh calculation. |

An image made by sampling a calculation is a bake (베이크). It has a
resolution and a valid range. A finished colour, a blend amount and a
distance in millimetres can look identical in a preview and behave very
differently when edited. Preserve the distinction. A coordinate frame
may be simpler to share than three images of position.

The extra cost of B is checking that scale, orientation, value range and
alignment survive transfer. A useful comparison would change a border
width in a second tool and check it against the drawing at two resolutions.
Compare with an ordinary outline and count any repairs after revising it.
[A7](delivery.md#three-routes-in-the-same-player) verified opaque colour
images through Godot. It did not verify this transfer.

Keep any intermediate data optional and outside the normal game pack
unless the maker chooses to use it there. File formats, public SDK
operations, automatic updates and live game evaluation remain open.

## Decision 05 · Who supplies the starting finish?

**Owner preference B · Complete, editable starting materials.** A maker
should be able to start with geometry alone. They can keep the supplied
look, replace inputs or use the calculations independently. The first
material and the size of the library remain open.

An artist has built a wooden door. They want to choose a paint colour
and see the result before deciding how old the door is. Decision 04
serves someone who already has a material. This decision concerns the
maker starting from bare boards and the people making Via's own objects.

![The same door with plain paint, weathering and a prior mounting patch](../reports/appearance/entrance-distance.webp)

In the [earlier entrance comparison](entrance.md#what-survives-at-a-distance),
the three doors share their current geometry. The middle door adds
weathering. The right door also has a former mounting patch. The maker
supplied that history. These are existing study renders. They do not
demonstrate a reusable finish.

| Option | What a maker starts with | What Via would maintain |
|---|---|---|
| A · Supply the base material | Bring a wood image, paint or material of their own. Adapt the worked example to it. | The calculations, handoff and example drawings. Each example can have its own finished artwork. |
| **B · Also offer an editable starting finish** | Choose a complete finish such as painted wood. Keep it, change the colour, substitute their own wood or use only the calculations. | One usable starting look and the behaviour of its declared edits across different objects. This adds visual upkeep, source assets and delivery checks. |

**Proposed first example · Painted wood.**
The same finish could serve a standalone [chest](chest.md#three-finishes)
and a [door in a world](entrance.md#shorten-the-door). Choosing it should
give usable wood and paint at a stated scale. Wear is optional. A maker
can leave a new cut bare or repaint it. The old seat of a moved handle
requires a declared previous installation. Existing models and supplied
images keep their chosen appearance unless the maker opts in.

This choice concerns a result the optional appearance library could
maintain. The compiler still places an ordinary asset. The SDK and
offline handoff remain usable independently of the finish. No catalogue
of nine families, material editor or runtime behaviour follows from it.

**What would make B worth maintaining?** On a second object, change
the paint colour, shorten a board, then substitute supplied grain. Check
that scale and retained marks survive, and compare the repairs with
adapting an example or using [ordinary images](walnut.md#where-an-image-is-enough).
Inspect the result at play distance. The existing studies used separate
artwork. Reuse, artist effort and game delivery of a shared finish
remain untested.

## Decision 06 · Who chooses the layer order?

**Owner preference A for now.** Each recipe sets its layer order and
lets artists replace ingredients, including supplied images and masks.
Studios would retain programmatic access to the calculations and the
optional offline handoff for their own materials. Keep B open for later.

An artist wants to stencil a number across a scratch on the door.
A shallow scratch made after lettering might change only the gloss.
A deeper one could remove the lettering and expose wood. Reverse the
order and fresh paint could cover the scratch's colour while the groove
still catches the light. Order tells us which came first. The finish
also has to say what happens to colour, gloss and surface relief.
This is a proposed comparison, separate from the frozen entrance.

The [walnut chest](chest.md#scratches-and-chips) shows why order matters.
On the black chest, damage to the top coat takes the gold decoration with
it. The red undercoat appears first, then the wood. On the [shortened
door](entrance.md#shorten-the-door), the existing scratches stay on the
surviving boards and the old bottom chips leave with the offcut.

| Option | What an artist can change | What Via would maintain |
|---|---|---|
| **A · Each finish defines the order** | Replace wood, paint, a supplied design or a damage mask where the finish supports them. A finish can offer a choice such as original or freshly applied lettering. | The edits described for each finish. Other arrangements can be authored in the artist's own tool using the offline handoff. |
| B · Artists can also arrange layers | Start with the same complete finish. Add the number before or after the chip, or add another coat without waiting for a new recipe. | Rules for how artist-defined combinations affect colour, gloss and surface detail, what a chip removes, and which edits survive a change of order. |

**When to revisit B.** Look for independent artists who repeatedly need
new layer arrangements and have to repaint masks or ask for special
controls to achieve them. One test would add a repair coat over part
of the number. Compare a recipe with named choices, direct layer editing
and a supplied image. Count repairs and check which grooves survive
under side light. This comparison has yet to run.

This decision concerns the optional appearance library. Both options
can deliver an ordinary finished asset. Neither selects a node editor,
an SDK interface or a runtime shader system.

## Decision 07 · What survives an edit?

**Owner preference B.** Preserve explicitly declared material relationships
across supported edits. Flag cases where the recipe cannot establish what
corresponds to the original surface. This is a direction for review.

Two artists can give a door the same chipped bottom edge. One painted
the chips on a particular piece of wood. The other wants a worn band
along the bottom edge at any door height. Shorten the door and the first
artist expects the chips to leave with the offcut. The second expects
the band to follow the new edge. The original image cannot tell us which
artist made it.

![Door before and after trimming, with scratches on the retained boards and a fresh cut below](../reports/appearance/entrance-cut.webp)

The [door study](entrance.md#shorten-the-door) shows the first choice.
The artist removed 112 mm, kept the surviving scratches in board
coordinates and left the fresh wood bare. Moving the worn band to the
new edge is a proposed alternative. Both choices fit a predefined recipe.

| Option | What the maker does | What the recipe would maintain |
|---|---|---|
| A · Maker checks alignment | Supply images or masks, inspect the result after each edit and adjust their placement as needed. | Apply the current inputs consistently. The maker takes responsibility for where earlier work lands after a change. |
| **B · Recipe preserves declared placement for supported edits** | Specify what a mark belongs to once, using a known board, panel or selected edge. Review exceptions. | Keep the mark tied to that reference on rebuild. Identify affected inputs when the reference is missing or ambiguous. |

**Proposed initial scope.**
Start with rigid pieces, supplied coordinates and explicitly chosen
boundaries. Preserve the artist's decision about location. A change
in paint colour or lighting can still change how the mark looks.

| Artist's choice | Behaviour to check on rebuild |
|---|---|
| Scratch on a particular board | Keep its scale and position on surviving wood. Clip the portion removed by the cut. Keep the source intact for undo. |
| Worn band along the selected bottom edge | Recompute distance from the new edge at the chosen width. Only apply this when the maker wants edge wear. |
| Former seat of the [chest pull](chest.md#moving-the-brass-pull) | Keep the supplied outline on the chest panel as the brass moves. A design revision alone supplies no previous installation. |
| Replacement panel with no known correspondence | Identify which mark needs review. A similar shape or reused name alone cannot locate it on the replacement. |

The optional appearance library would carry this responsibility during
authoring. A finished image remains sufficient for a fixed prop. Paint
added only to the exported image would need to be supplied back to the
recipe to participate in a rebuild. The choice requires no runtime
history, automatic reconstruction of past use or general transfer
between arbitrary meshes.

**What would justify the extra maintenance?** The [radio](authoring.md)
kept a scratch and previous mounting patch using existing panel
coordinates. A saved decal worked as well as the old mesh. Compare those
ordinary means with B on a second artist's cut, replacement and undo.
Check physical placement, lost marks, manual repairs and unnecessary
warnings. The studies established individual outcomes. They did not
test a reusable preservation feature.

## Decision 08 · When can a rebuild replace the previous asset?

**Owner preference B.** Allow a clearly labelled preview. Hold the
affected export until the unresolved relationship is repaired or the
artist explicitly allows a fallback for that case. Retain the previous
export if one exists. Independent work can continue.

In the [radio study](authoring.md#a5--a-brass-plate-on-a-survey-radio),
views 02 and 03 have the same brass plate in the same place. A clean
panel means the maker moved the plate before use. The dark patch records
a former installation. Both are plausible at a glance.

![Versions of the radio with a clean panel and two different former plate outlines](../reports/appearance/a5-a7/comparison.webp)

**Proposed edit.** Start from view 03. Replace the front panel with
a drawing that has no known correspondence to the old panel. The
previous outline still exists. Its location on the replacement is
uncertain. Omitting the patch could make the result look like view 02,
even though the maker never changed the history.

Both options identify the affected panel and mark, preserve the source
and avoid guessing a location. They differ when a maker requests a
replacement asset without specifying what to do if placement fails.

| Option | What the maker gets | Tradeoff |
|---|---|---|
| A · Warn and export | The new asset omits the unresolved mark. The report identifies the omission. | Batch work continues. A recipient who sees only the model may read an accidental omission as a deliberate choice. |
| **B · Preview and hold the affected export** | Allow a clearly identified incomplete preview. Keep the previous export unchanged and report that the current revision has no replacement yet. | The maker must resolve the mark or explicitly allow its omission. Other independent assets can proceed. |

**Example of a permitted fallback.** An artist could allow a plain
panel on a distant copy while requiring the original mark on a close
copy. For the latter, the proposed report could read as follows.

> Survey radio, front panel. The former plate mark has no location on
> the replacement panel. Preview omits the mark. Previous export retained.
> Select the matching surface, supply a replacement mask or remove the
> mark from this revision.

If a known cut removes a mark with the offcut, the result is established
and can be exported. A missing mapping is a different case. The same
distinction applies on first export, where there is no earlier asset to
retain. An unattended job should report the affected result for review
without waiting for an interactive response.

This proposal belongs to the optional authoring workflow. The existing
[asset checks](../../spec/assets.md#22-sources-and-the-keys-each-takes)
and world compiler keep their current responsibilities. A previously
exported asset must remain identifiable as the earlier revision.
The radio study used known panel coordinates throughout. It did not
exercise an ambiguous replacement or either export policy.

## Decision 09 · Who assigns the finish to each placement?

**Owner preference B.** Share finishes by default. For objects the author
explicitly selects, Via should maintain placement-dependent finishes and
their assignments during offline rebuilds. Live updates remain outside
this direction.

Two platforms use the same tile drawing. The maker wants the same
compass on both and wants the dry area on each to follow its own
cover. Copying the first finished image onto the second platform put
the dry band on the wrong side.

![Godot comparison of a shared finish, two separate finishes and a change to only the left cover](../reports/appearance/a5-a7/tile.webp)

**What we tested.** In [A7](delivery.md#two-placements) the maker
selected separate prepared assets. After moving the left cover 520 mm,
selecting the replacement for the left pad changed 50,905 screen pixels
on that side and zero on the right in the close view, counting changes
above four levels in any 8-bit colour channel. The right asset file
stayed identical. [A6](authoring.md#can-via-already-supply-the-placement-facts)
separately recovered the placement facts from a checked build. The maker
still chose the receiving surfaces, covers, directions and history.

**Alternatives considered.** Both options allow plain shared finishes and
standalone assets. Both let a maker declare which placements should
respond to their surroundings. The difference is who updates the
assignment from a placed object to its finished asset on an offline rebuild.

| Option | After the maker moves the left cover | Tradeoff |
|---|---|---|
| A · Project assigns the results | The recipe prepares a revised finish. The maker or project script keeps the correct asset assigned to each platform. | Works with existing assets and project tools. A stale assignment can look convincing. |
| **B · Via maintains the declared assignments** | The maker has paired each platform with its cover. On the next requested rebuild, the offline workflow prepares the affected result and keeps it associated with the left platform. | Avoids repeating the selection. Via would have to track which placements changed and show how many distinct assets the edit produced. |

**Implications for sharing.**
Start with sharing when the maker simply repeats an asset. When local
conditions matter, keep the two placement decisions independent even
if the images happen to match today. Allow identical outputs to share
resources where safe. If a declared cover becomes ambiguous, apply
[decision 08](#decision-08--when-can-a-rebuild-replace-the-previous-asset)
to the affected result. A plain substitute requires the artist's consent.

The proposed responsibility belongs to offline authoring. A host could
read [stable placement names](../../spec/build.md#8-instances) from a
checked build. The world still receives ordinary assets. This choice
leaves live weather, runtime material changes and the compiler outside
the proposed work.

**Cost and test.** In the [Godot measurements](delivery.md#costs),
two different finishes used an extra 768 × 480 image. The texture
counter increase doubled and close-view draws rose from 9 to 17 relative
to incorrectly sharing the first finish. These figures compare delivered
assets. Either workflow could deliver the same pair at the same cost.
They establish no timing advantage for automation.

To test the difference, start with matching covers, move one so the
finishes diverge, then undo. Compare the work with two stable asset
references and a local script. Count manual reassignments, stale results,
unnecessary duplicates and changes to the untouched pad. If the local
approach already makes the edit equally easy, retain it as a recipe.
The full automatic handoff remains untested.

### Optional follow-up on finish counts

This is a possible future investigation. The nine choices leave limits
on distinct finishes undecided. No answer is required for this review.

[Decision 08](#decision-08--when-can-a-rebuild-replace-the-previous-asset)
addresses missing information. Here every placement has a valid result.
The issue is whether the author wants a limit on the number of different
finishes the offline workflow can deliver together.

**Illustrative edit.** A street has 200 doors. The maker keeps 188 on
one plain finish and selects 12 to respond to shelter. Those 12 initially
use two additional finishes. Moving one canopy gives one doorway a new
pattern. Other doors still use both previous patterns.

| For this street and one delivery target | Before | After |
|---|---:|---:|
| Doors | 200 | 200 |
| Doors selected for local shelter | 12 | 12 |
| Distinct finishes, including the shared plain one | 3 | 4 |

Both options report the change, the affected placements and which
finished assets they use. With no declared limit, both allow export.
Neither gives Via permission to merge different weathering patterns or
reduce detail to meet a target.

| Option | If the project planned for three finishes | Tradeoff |
|---|---|---|
| A · Report only | Via reports the fourth finish and prepares the export. The project decides whether to accept it. | A project with existing checks can enforce its own policy. A missed report can let extra assets accumulate. |
| **B · Also honour a limit the author sets** | If the maker explicitly set three as the maximum for this group, preview all four and hold the group's replacement export. Show which doorway added the fourth. | The limit can catch unexpected growth during unattended rebuilds. The maker must decide which outputs to count together. |

**If a project chose to enforce a limit.** In the
example, the maker could accept four, revise which doors respond to
shelter or use an explicitly approved simpler finish that brings the
total back within the limit. Preserve the previous export in the meantime.
Unrelated groups can proceed. A number chosen for this street has no
effect on other assets or targets.

**What a count can tell us.** Count distinct finished material results
for the selected group. Reusing one result on many doors counts once.
A finish can contain several images. In the [Godot comparison](delivery.md#costs)
the same two pad images needed 13 close-view draws in one combined
model and 17 as separate placements. Count changes make duplication
visible. Actual memory use and drawing cost need target measurements.

The [existing world budgets](../../spec/build.md#51-budgets-m6) cover
triangles, instances and asset groups per chunk. An offline finish limit
would be a separate authoring choice. No compiler change is proposed.
The street is hypothetical. Before considering a shared check, compare
it with a project counting outputs from the same report. Check the
fourth finish, undo, an approved fallback and a rebuild with no limit.
Record what the project would have to do again without the check.

## Decision matrix

Read each row from left to right. **Engine** means Via's compiler and
existing contracts. **SDK** means what someone writing their own tools
would need to read or supply. **Appearance library** means a possible
optional offline authoring capability. The last column records decisions
that stay with the maker, game or renderer. These are proposed
responsibilities. There is no new SDK operation or library in this draft.

**Where the evidence points today.** Keep the compiler unchanged. Use the
published build as the starting point for SDK consumers. A calculation
that also works on a standalone prop belongs first in a local recipe.
Consider maintaining it in the optional library if two authors can
reuse it independently and taking it away makes the work harder. A
need for easier access to existing data would be an SDK question.

| Edit or claim | Via engine | SDK and independent tools | Optional appearance library | Artist, game or renderer |
|---|---|---|---|---|
| Use a supplied model or image | Keep pack checks, declared inputs and model bindings. | Use the ordinary asset path. No appearance dependency. | Allow the finished asset to pass through unchanged. | Bind images in the source model and choose the final look. |
| Cut or turn walnut, marble or a coated part | Preserve the placement and asset identity Via actually knows. The build may have only a finished mesh. | Use the maker's stock frame, scale and cut description where available. | Sample a chosen solid on new faces, or accept a new end image. | Choose stock, veneer, layer order and whether a new face is painted. |
| Locate a joint, rim or fitting | Use existing geometry and transforms when available. Bounds alone cannot locate a detailed joint. | Distinguish a selected contact surface from a box. Keep units and reference frame clear. | Measure distance to a supplied boundary on the chosen surface. | Choose contact, polish, chips and exclusions. A broken outline may need changed geometry. |
| Move a handle before or after use | Both histories can produce identical current placements. | Accept a prior drawing or mask from the maker when needed. | Align that record to the receiving panel. Leave it fixed when the new handle moves. | Declare whether use occurred and which marks survive. Missing history stays unknown. |
| Shift or lift a roof | Supply resolved placements and available bounds. | Let callers identify the receiving surface, blockers, directions and weights. | Compute the defined open fraction for supported geometry. Let another tool use it without accepting a finish. | Decide whether to darken, change roughness, exclude letters or ignore the result. |
| Show dust, wetness, moss, fading or oxidation | Keep the same world facts across different stories. | Preserve the distinction between supplied observations and assumed controls. | Offer editable visual approximations. Keep an existing stain separate from today's exposure. | Choose the story, supply measured state or run a specialist model when prediction matters. |
| Bend cloth or leather, thicken glass, relight brass | Retain normal model delivery. | Work from available source geometry and material data. | Keep marks attached to the source surface and prepare material inputs if useful. | Maker supplies lasting deformation. Renderer evaluates light, refraction, filtering and the final frame. |
| Ship two instances with different finishes | Use existing asset references and placement. | Check what the selected reader preserves. | Prepare distinct finishes only where needed. | Game chooses sharing, texture resolution, shader and performance budget. |

### Read one row through the whole system

In [A6](science.md#one-calculation-with-three-meanings), a reader derived
the cover gaps from the build. With the artist's three directions the rectangle
calculation gave a different spatial pattern even though the average
stayed at 50%. An external user could keep that pattern, discard Via's
stone colour and use a custom finish. The 106,398 colour pixels changed
by removing an old spill show why the studio must also control history.
Only the offline calculation and the prepared colour images were tested.

For any calculation considered for external use, a reader should be able
to tell **what was supplied, what was computed and what was assumed**.
Identify the receiving surface, frame, units, resolution, direction
convention, sampling and unsupported cases. A missing blocker description
cannot silently certify open sky. A decorative blend weight has no claim
to be a measured probability. This is a review criterion, with format
and interface left open.

## What the present route delivers

![Radio brought into Godot directly, through a normal Via pack and through a static world export](../reports/appearance/a5-a7/delivery.webp)

The centre radio uses the normal pack. The maker can use a supplied decal, the
old mesh or the construction drawing. Each delivered the same mark to
Godot. Only the route on the right lost the images. The
[static export contract](../../spec/build.md#153-gltf-export-the-second-reader-enginesgltf)
already describes that limit.

## Which work recurs?

| Request | Evidence and removal result | Proposed disposition |
|---|---|---|
| Make reusable materials for standalone props | A fresh [walnut end image](walnut.md#updating-just-the-end) can represent a chosen cut. A solid can answer the next cut. The twelve studies provide visual evidence. No independent creator has demonstrated repeated tool costs across families. | Preserve supplied images and ordinary procedural tools. Review each proposed library calculation against a second use. |
| Keep a mark when a fitting moves | On a [separately made radio](authoring.md), removing the direct construction outline still gave 18 identical exports from a decal or an earlier mesh. A before-use move needs no mark. | Offer the saved-outline technique as an optional authoring recipe. The maker owns contact, history and exceptions. |
| Update a finish after moving shelter | On [two platform pads](authoring.md#removing-the-shelter-calculation), a linked slide failed on a lift. Three projected rectangles reproduced all ten masks without a per-pixel shelter test. Existing placement records supplied the dimensions. | Use this as a candidate for independent reuse. A local projection remains the alternative to beat. |
| Deliver a textured game prop | In [seven Godot configurations](delivery.md) the pack preserved the same decoded opaque colour images as direct loading. A missing external PNG was diagnosed. [Two distinct pad finishes](delivery.md#costs) doubled the texture counter increase and raised close-view draws from 9 to 17 compared with incorrectly sharing A. | Use the current asset route. Budget for variants in the target scene. Separate maps and custom shaders remain untested. |

## What an author would do today

1. **Start with a finished asset or an editable source.** Supply an
   image, make a solid material or use an outside model as it stands.
   Keep coordinates attached to the stock for repeated cuts. Bind the
   selected result to the delivered model.
2. **State the historical choice.** For a design move, move the plate.
   For relocation after use, keep the previous footprint in panel
   coordinates. Changing today's brass should leave yesterday's patch
   alone. A saved image is sufficient when that outline is final.
3. **Use placement only when place matters.** For these pads, read the
   resolved positions, turning angles and bounds from a checked build.
   The maker identifies each cover and receiving face, chooses a rain
   direction model and protects the compass. Keep old stains separately.
   Prepare one finish per distinct result. Select those assets in the
   next build. This two-stage workflow was checked in pieces. It adds
   work when many placements differ.
4. **Check the original and the loaded result.** Inspect both at the
   intended distance. Keep the plain finish if it serves the view.

## What would justify more machinery?

| Boundary | What already worked | What could change the recommendation |
|---|---|---|
| Artist tools and optional examples | Prepare a finish without a Via world. Use the former drawing, mesh or image only if needed. | An independent artist repeatedly repairs the same registration or loses decisions when changing tools. Measure the edits first. |
| Via libraries and Python SDK | The study used the CLI and [published build files](../../spec/build.md#8-instances). A short local reader recovered all ten maps. The [Python host and step SDK](../sdk-workflow.md#operations-and-ownership) have separate responsibilities. We did not test a new SDK interface. | Independent readers repeatedly reconstruct the same mapping or cannot get a necessary fact through public paths. First show the smallest failing consumer. |
| Compiler and asset contract | Placement names, transforms, box sizes, model bindings and existing diagnostics sufficed for these cases. Ground paint remains separate. | A required fact that Via owns is lost across an edit and the current vocabulary and a local recipe both fail. |
| Runtime and exporters | The Godot loader kept the model bindings. The static world exporter omits them. Lighting and the final frame remain with the renderer. | A named recipient needs one portable textured world, or measured variant costs prevent a required use. Examine that specific delivery path. |

The [asset contract](../../spec/assets.md#22-sources-and-the-keys-each-takes)
already carries referenced model images. [Ground materials](../../spec/assets.md#26-materials)
are separate. [Sightlines](../../spec/static-review.md#3-sightlines) give
a precedent for caller-selected obstructions, without establishing a
weather service. The [frozen entrance](entrance.md#visual-baseline-01)
remains the visual reference. Stylisation is a demo only and has no vote here.

## What remains before a ruling

[Doctrine §4](../doctrine.md#4-how-a-challenge-is-ruled) asks first
whether a change serves Via's goal and whether the existing vocabulary
can express it. Stop at the first question that resolves the case.
The trials demonstrate the edits on separate constructions, with
scripted alternatives. They establish no artist-time saving, second
team's demand or requirement for a new mechanism. Neither a flat
receiver nor a rectangular roof settles arbitrary contacts or shelter.

The most informative missing evidence for decisions 03 and 04 is an independent
consumer using its own material. Compare a supplied image or local
projection with using the same geometric answer for two different looks.
Repeat the edit and undo, count repairs and artist time, and check the
loaded result and cost. A requirement for a single textured world GLB
would be a separate delivery discussion with a named recipient.

For any surviving request, record the challenge and the alternatives
removed, then review naming, guidance, failure messages and ownership
in doctrine order. If a new answer is approved, record the ruling and
any charter amendment. A new mechanism would then follow the
[contribution sequence](../../CONTRIBUTING.md#how-work-is-done) with a
small specification example, failing conformance cases and implementation
in that order. An example-only decision can end with the recipe.
