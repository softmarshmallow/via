# Via Appearance · Research and delivery plan

**20 December 2026 · A0–A8 complete · R87 · 20/20 milestones · Owner accepted 18**

**[Final readiness review](roadmap.md#final-readiness-review)** · Supported workflows, product verification and limits

The [ratified RFC](rfc.md#ratified-scope) records all nine decisions and
the [charter](../charter.md#via-appearance) defines Via's responsibility.
[Validation and remaining checks](#validation-and-remaining-checks) distinguish
the study results from current support limits. The owner approved
[Draft 2](../../spec/appearance.md), the [painted rail](painted-rail.md)
and the [cases and vectors](#conformance-review). The [direct calculations](#direct-calculations)
work through the [installed SDK](#sdk-access) and the [offline handoff](#offline-studio-handoff).
The [standalone painted rail](#standalone-painted-rail) supports ingredient
changes, [cuts, reassembly and undo](#cut-turn-and-reassemble) and
[replacement with unrelated timber](#replace-unrelated-timber).
The [installed comparison](../reports/appearance/19/README.md) now
covers complete replacement, interruption, placement and game delivery.
The owner accepted the [human-directed comparison](#18--human-direction-and-agent-operation).
This completes the local feature plan. Publication remains separate.

[Appearance ledger](ledger.md) · [World ledger](../ledger/README.md) · [Charter](../charter.md) · [How Via rules a challenge](../doctrine.md#4-how-a-challenge-is-ruled)

An artist cuts two bookends from a single block of marble. Move the cut and
the exposed veins should change. Move a finished bookend across the room and
its veins should stay put. Buy two identical shapes from different quarries
and there is no reason for their veins to meet.

**Which decisions should an artist make once, and what work should follow
from them when the object changes?** A useful answer could be as small as
a mapping example. It should work for someone making a single game asset
as well as someone dressing a Via world.

The first A3 study compares [marble on a slab and an arch](marble.md).
A second compares [four procedural materials with real stone](marble-samples.md).
A third compares [glass vessels with museum photographs](glass.md) and
tests each finish on one plain bottle. A fourth compares [four woods](wood.md)
with real slices and changes the cut. A fifth compares [four metals](metal.md)
and separates rubbing from surface corrosion. A sixth compares [four ceramics](ceramics.md)
and tests what survives when the glaze flakes or the rim breaks.
A seventh follows [individual yarns](fabric.md) through a fold, a fringe
and a torn patch. An eighth compares [four leather finishes](leather.md)
under bending, rubbing and scuffing. A ninth compares [four barks](bark.md)
as cracks open, layers peel and moss spreads. A tenth compares [paint
and lacquer on one chest](chest.md) as it chips and the artist moves
a brass pull. An eleventh follows grain across a [walnut lid and beam](walnut.md)
through cutting, bevelling and reassembly. A twelfth moves a roof over
[carved stone ledges](ledges.md) and compares three histories under one
roof position. The [weathered entrance](entrance.md) combines cutting,
relocating a fitting and changing the shelter on a single object.
These early studies use Blender. The [Craft drawings](../../examples/craft/README.md)
provide evidence under [R86](../charter.md#via-craft). [R87](../doctrine.md#the-second-edit-in-appearance)
separately covers bounded offline material authoring.

## How to read the evidence

1. **Start with an edit.** Write down what a person wants to see before
   choosing a technique. Include a case in which the artist wants a different
   result from exactly the same geometry.
2. **Use science to test the explanation.** Identify the phenomenon, its
   scale and the simplifying assumptions. Distinguish a physical observation,
   a rendering model and an artistic convention. A painted vein can be the
   right answer.
3. **Give existing practice a fair trial.** Compare a supplied image and
   ordinary mapping with the simplest capable setup in an established tool.
   Count setup as well as repair. Keep both available to an artist who
   brings a finished model.
4. **Decide from the second edit.** Look for facts the maker had to specify
   twice. Remove any proposed helper, repeat the edit and restore the original.
   If the work stays as easy, keep the simpler path.

## A0 · What we know

The [inventory](ledger.md#reading-the-ledger) separates three artist workflows.
An artist can make a reusable tile before choosing a mesh, fit a finish to a
part during construction, or add site-specific wear after placement. Each
workflow has different inputs. A texture made for the first one should still
be usable without access to the other two.

| Finding from the checkout | Consequence for a study |
|---|---|
| [Cinder 4](ledger.md#via-evidence) already maps its walnut at a physical scale and ships the finished images. | Keep the existing scale in the comparison. Test the newly exposed face and the join. |
| [Bark](../../spec/vegetation.md#bark-at-a-branch-junction) uses the shape of a fork to blend two surfaces. The same catalogue supplies tiles for unrelated meshes. | Test both the benefit of construction data and the cost of requiring it. |
| [Rock](../../examples/rock/render.py) samples stone detail in world space in an optional Blender pass. | A cliff and a portable bookend make different demands on where the pattern lives. |
| [Moss and patina](../../examples/vegetation/moss_wall_native/README.md#receiving-surface) have separate controls and an excluded area. | Ask who sets an exclusion, how it moves and whether disabling one effect restores the other. |
| [The pack](../../spec/assets.md#22-sources-and-the-keys-each-takes) records files bound by a model. [Ground paint](../../spec/assets.md#26-materials) has a separate binding. | First try the ordinary model handoff. Reading a file or measuring a mesh gives no guarantee about shading in a particular engine. |

Review A0 for missing terms, unsupported claims and words with two meanings.
The [questions that cross sections](ledger.md#questions-that-cross-sections)
identify where an experiment could settle a doubt.

## A1 and A2 · Findings together

Read the [physical evidence](foundations.md) alongside the
[documented workflows](workflows.md). The papers describe what happens
in a material. The manuals identify a plausible way to author it. Neither
establishes the editing cost or visual result in a game.

| Edit | A1 · What should change | A2 · What to try first |
|---|---|---|
| Recut a marble bookend | [The exposed band](foundations.md#marble) can shift by the width of the missing strip times the local slope in the worked example. | [Keep the local frames](workflows.md#procedural-marble) aligned to the original block. Compare with baking the pair in place before separation. |
| Turn a walnut board | [The grain](foundations.md#wood) follows the wood. A highlight depends on illumination and view. | [Start with a supplied image](workflows.md#supplied-walnut) and a separate end. Only require continuity where the artist calls for solid wood. |
| Thicken the base of a bottle | [A longer path through tinted glass](foundations.md#glass) can change the colour of transmitted light. | [Check the reader](workflows.md#glass-in-a-viewer) and compare with a plain tint before asking for a new texture. |

The [brass plate](workflows.md#a-brass-plate-on-finished-wood) raises a
separate question about the artist's intent. A current occlusion map cannot
distinguish a design revision from a worn fitting that was moved years later.

One [check on the Rush handle](workflows.md#a-pattern-that-follows-a-handle)
found that all 17 drawn cord positions agree with the supplied stripe
image to within half a texture pixel. Raising the bow preserves the mapping.
Moving a cord independently would leave the image behind. The second
edit is where shared preparation might save work.

**Review the original model first.** Via's static world GLB omits placed
model textures. The [reader comparison](workflows.md#three-ways-to-see-the-same-asset)
explains why an untextured scene preview cannot diagnose the author's maps.

## Sequence

| Phase | Question | Evidence to bring back |
|---|---|---|
| **A0 · Inventory** | What can artists name and what can Via already show? | [First ledger](ledger.md) with evidence, gaps and questions. |
| **A1 · Foundations** | Which facts would change an artistic decision? | [Physical evidence](foundations.md) for wood, marble and glass with sources, approximations and failure cases. |
| **A2 · Existing workflows** | How far can an artist get with tools they already use? | [Workflow traces](workflows.md) for a supplied image, a procedural texture, a mesh-dependent finish and glass. Includes manual versions, repair work to check and delivery limits. |
| **A3 · Material studies** | Can an artist create and reuse a surface without knowing the final object? | [Marble](marble.md) compares a single image, a folded layout and a 3D pattern. [Glass](glass.md) tests shape, roughness and wall thickness. [Wood](wood.md) tests cut angle and depth. [Metal](metal.md) tests surface layers and contact. [Ceramics](ceramics.md) tests glaze, decoration and rim damage. [Fabric](fabric.md) tests weave, folds and fraying. [Leather](leather.md) separates temporary creases, lasting marks and a change of colour under stretch. [Bark](bark.md) compares furrows, lifting edges and moss placement. [Paint and lacquer](chest.md) separate a scratch from loss of one or more coats. [Walnut](walnut.md) compares images and a solid through edits. [Limestone](ledges.md) combines a carved face with moss and water streaks. |
| **A4 · Object studies** | Does the finish serve the object? | [Baseline 01](entrance.md#visual-baseline-01) freezes the owner's visual choice. A7 tested different props. |
| **A5 · Construction** | Which appearance edits follow from making or assembling parts? | [Tested on a survey receiver](authoring.md). A retained mesh or independently drawn decal reproduced the old plate outline through replacement and undo. |
| **A6 · Environment and history** | What changes with placement and what stays with the object? | [Tested on two tiled platforms](authoring.md#removing-the-shelter-calculation). The projected rectangles and a read of checked Via placements recovered the intended masks. The spill remained a separate choice. |
| **A7 · Delivery** | Can someone else use the result without the authoring setup? | [Tested in Godot](delivery.md). Direct and pack routes retained the original images, including an outside model and PNG. Separate placements exposed a cost. A shipped application and production budgets remain untested. |
| **A8 · Review** | Which repeated work merits shared support? | [Decisions 01–09](rfc.md#decision-01--why-maintain-appearance-authoring) record the owner's direction, ending with [placement-dependent finishes](rfc.md#decision-09--who-assigns-the-finish-to-each-placement). [Four technical comparisons](validation.md) ran. The owner ratified the [scope](rfc.md#ratified-scope) in R87. |

## What the studies established

Keep [baseline 01](entrance.md#visual-baseline-01) unchanged. Future
treatments get separate comparisons. The [twelve-study synthesis](synthesis.md)
and [ledger](ledger.md#what-we-learned) support a visual decision.
They leave human editing costs and the case for individual shared helpers open.

Keep the [stylised demo](entrance.md#one-illustrated-treatment) as an
optional visual check as the system evolves. Its extra art direction
makes this procedural approach less practical here. Do not derive shared
features or acceptance criteria from the demo.

**What the parallel studies settled**

1. **Construction and history.** The [radio](authoring.md) needed a
   decision about the former installation. Removing direct construction
   access for the outline left two equivalent ways to carry that decision.
   The runs measured scripted work. The effort of an independent artist
   choosing contacts or painting a mask remains unknown.
2. **Placement.** The [two pads](authoring.md#can-via-already-supply-the-placement-facts)
   used the positions, bounds and facings in ordinary builds. Reproducing
   the cover maps required an explicit pairing and projection rule.
   One average exposure value lost the position of the wet bands.
3. **Delivery.** [Godot](delivery.md#three-routes-in-the-same-player)
   loaded the original model, the ordinary build plus pack and the static
   world GLB. Only the third route discarded bound images. Two distinct
   pad finishes also cost an extra texture relative to two copies of A.

## Validation and remaining checks

The [comparison report](validation.md) links the four A8 trials, inputs,
scripts and measurements. These findings informed [R87](rfc.md#ratified-scope).
They set the starting limits for codification. They do not certify a product.

| Comparison and decisions | Evidence now available | Follow-up and support limits |
|---|---|---|
| [Independent authoring and removal](validation.md#v1--one-recipe-two-drawings) · 01, 03, 05, 06 | Two scripted drawings. Fixed mapping and fresh ends worked. A saved selection prevented a recolouring error. | [18](#18--human-direction-and-agent-operation) compared the same agent with and without Appearance. A new helper still needs a removal case. |
| [Independent material consumer](validation.md#v2--a-studio-keeps-its-own-shader) · 02–04 | A numeric consumer and an editable Blender graph used all three results at two densities. A guarded margin worked with nearest sampling. | The [outside reader](../reports/appearance/18/README.md) delivered the image change, wider margin and undo. Unaided use, other filters and other tools remain unmeasured. |
| [Missing or conflicting evidence](validation.md#v3--a-valid-file-can-be-the-wrong-one) · 07–08 | The pack checker accepted mixed revisions. [The installed selector](#replace-a-complete-group) passed replacement, interruption, reader and retry checks. | Limit the claim to a single writer and a local filesystem with atomic replacement. |
| [Placement through final delivery](validation.md#v4--a-placement-changes-without-a-new-world-concept) · 07–09 | [Two simultaneous variants](#rebuild-selected-placements) reached Godot. Unselected neighbours stayed fixed. An unsupported generator and assignment drift held the scene. | Recheck the [measured costs](../reports/appearance/19/README.md#19--inspect-godot) for a different renderer or workload. |

**Evidence boundary.** Treat the first two runs as independent coding
exercises. The owner assessed use through an agent in 18. The later
two started as rehearsals. The [installed results](#installed-acceptance)
record what was checked through the product.
Under [doctrine §4](../doctrine.md#4-how-a-challenge-is-ruled), retain
the inexpensive mapping, mask, stencil or fixed-reference workflow
where it already meets the need. Require a failing consumer before a
change to the compiler or worker protocol.

### Reference checks for the three calculations

| Calculation | Reference a reviewer can check | Negative case |
|---|---|---|
| Original coordinates | The [walnut ends](walnut.md#turning-and-reassembly) remain 3 mm apart in stock coordinates after closing the physical gap. A quarter turn and undo restore grain orientation. | A replacement mesh with the same name and no supplied correspondence cannot establish a mark's location. |
| Directional visibility | [A6](science.md#one-calculation-with-three-meanings) used weights 1, 2, 1. Blocking only the middle path leaves 0.5 open. Raising a cover changes the pattern even at an unchanged mean. | An unspecified blocker set differs from an explicitly empty one. An opening in a roof invalidates a solid-box approximation. |
| Boundary distance | On a flat 100 × 60 mm rectangle the centre is 30 mm inside, a point on an edge is at zero and a point 3 mm beyond the middle of an edge is 3 mm outside. Change the image resolution and compare the same physical points. | An open line can define distance. It cannot determine inside and outside without further information. |

The [consumer](../reports/appearance/a8/consumer/README.md) measured
the cut gap, visibility and distances. The [tag](../reports/appearance/a8/maker/README.md)
tested a rigid turn and undo. The [fixture](../reports/appearance/a8/feed/generate.py)
also distinguishes absent from empty blockers, rejects a declared
opening and refuses to sign a distance to an open line. These checks
exercise the study's assumptions. [Appearance §4](../../spec/appearance.md#4-using-the-results)
defines the approved precision and transfer conventions.
The [scientific review](science.md) limits what each number can claim.
Time savings and preference are evidence to collect. No benchmark in
this study establishes a minimum human speedup.

## Path to a standard feature

R87 settled ownership. The completed work provides a documented, installable
offline workflow with reproducible inputs, useful diagnostics and tests.
A developer can use the calculations independently. A maker can work
without a world or use an offline handoff. A game can load the ordinary
asset with no authoring dependencies. The [roadmap](roadmap.md) tracks
completion and evidence. This plan gives the review record, dependencies
and effort estimate.

### Codification

**Draft 2 approved.** The [Appearance chapter](../../spec/appearance.md)
and [painted wooden rail](painted-rail.md) complete the first step in
the [contribution sequence](../../CONTRIBUTING.md#how-work-is-done).
The owner approved the following seven points within R87.

- [Damage and recolouring](painted-rail.md#recolour-the-coat-and-follow-an-edge)
  keep the saved marks and deeper exposures. Only a rule explicitly
  following an edge moves to its unique successor. A fresh coat is deferred.
- [Saw loss](painted-rail.md#close-a-3-mm-saw-gap) belongs in verification.
  Check the 3 mm separation in the blank at the touching cut planes
  and the missing middle mark. The 42 mm trim alone can hide a shifted repeat.
- [Visibility](../../spec/appearance.md#32-directional-visibility) uses
  declared paths and covers. Keep saved stains separate from exposure.
  [Transfer](../../spec/appearance.md#4-using-the-results) distinguishes
  direct limits from sampled error and minimum protection from an exact edge.
- [Export](../../spec/appearance.md#5-which-output-is-current) limits
  each permission to its intended source, relationship, reason and output.
  [Interrupted replacement](../reports/appearance/19/README.md#1213--replace-the-whole-group)
  now has a stopped-writer and reader check. [Placement](../../spec/appearance.md#6-selected-placements)
  keeps decisions independent through sharing, a split and undo. Check
  the assigned model against the inputs that determined its finish.

### Conformance review

**Approved on 20 December 2026.** [Appearance §8](../../spec/appearance.md#8-conformance)
gives the cases, expected results and failure conditions. The four
[CLI cases](../../spec/cases/appearance/) exercise existing behaviour.
The [offline vectors](../../spec/vectors/appearance/) specify 70 inputs
or edit sequences across eight families. The [SDK run](#sdk-access)
covers the three direct geometry families.

| Review item | Local result | Acceptance and ongoing checks |
|---|---|---|
| [Rail and original coordinates](../../spec/vectors/appearance/rail.toml) · 23 vectors | 8/8 direct coordinate and [15/15 rail vectors](#replace-unrelated-timber) pass. The exported joint skips columns 400–411. The [touching cut faces](../../spec/appearance.md#83-saw-loss) differ by 3 mm in the blank. Their adjacent sample centres differ by 3.25 mm. | Retain these checks in [wheel smoke](../../tools/dist/smoke_wheel.py). |
| [Visibility, distance and transfer](../../spec/vectors/appearance/geometry.toml) · 23 | The [outside material](../reports/appearance/08/README.md) kept the minimum margin on both grids. A 25% edge still reads about 50% open. The SDK rejects a lost registration or an unsupported filter. | [18](../reports/appearance/18/README.md#owner-assessment) covered image and margin edits through the agent, including undo. |
| [Revision and interruption](../../spec/vectors/appearance/recovery.toml) · 12 | [7/7 recovery and 5/5 interruption](#replace-a-complete-group) pass. The mixed-pair control and unsafe hatch update show why group selection matters. | Retain the stopped writer, spanning reader, revoked permission and fresh-image checks. |
| [Placement](../../spec/vectors/appearance/placement.toml) · 12 | [12/12 pass](#rebuild-selected-placements). A valid assignment lowered a pivot 20 mm. The hit moved from 600 to 600.8 mm and the host held the scene. | Keep checking the unselected copy and sharing through undo. |

Run from the checkout after [building both CLI binaries](../../tools/conformance/README.md#run-the-m7-suite)
and preparing the runner environment.

```sh
tools/conformance/.venv/bin/python -B -m via_conformance run \
  --via target/release/via --test-via target/debug/via --milestone 7 --chapter appearance
tools/conformance/.venv/bin/python -B -m unittest discover \
  -s tools/conformance/tests -p test_appearance_vectors.py -v
```

On 20 December 2026 all four CLI cases passed locally, as did the ten
[fixture checks](../../tools/conformance/tests/test_appearance_vectors.py).
In a separate check, substitute each `wrong` value for its expected
field in memory and run the corresponding arithmetic or file check.
All eleven substitutions caused the intended failure. This included
releasing a placement whose cover gap had changed. The fixture checks
exercise no Appearance implementation. Keep the CLI controls green.
When connecting each product path, first observe its failure against
the relevant vectors.

**Ready for implementation** means the chapter and examples agree with
R87, the expected results can be reviewed independently and the missing
behaviour fails for the intended reason. Existing controls should stay
green. Record what removing each proposed helper costs on another use.
Reuse an ordinary operation when it suffices. A change to the compiler
or protocol would need its own failing consumer and scope review.

### Direct calculations

On 20 December 2026 the library passed **20/20** direct vectors, including
the cases where a measurement must be withheld. The suites first failed
to import the missing calculations. Each row below also gives a plausible
wrong answer. Substituting those three calculations in memory caused
the intended failures in `frame_saw_planes`, `cover_middle` and `rect_sides`.

| Milestone | What the library established | What the simpler calculation misses |
|---|---|---|
| 04 · [Original coordinates](../../lib/appearance/frame.py) · [8/8](../../lib/appearance/test_frame.py) | The same joint at X = 100 mm has blank positions 100 and 103 mm on the two named pieces. Without a piece identity it has no unique answer. | Continuing the grain across the joint gives phases 16 and 16 mm. Retaining each piece's origin gives 16 and 19 mm. |
| 05 · [Directional visibility](../../lib/appearance/visibility.py) · [8/8](../../lib/appearance/test_visibility.py) | With weights 1, 2, 1 and only the middle path blocked, the open fraction is ½. A second blocker on that path changes nothing. | Counting paths without weights gives ⅔. An empty cover list and an unknown one also require different results. |
| 06 · [Boundary distance](../../lib/appearance/geometry.py) · [4/4](../../lib/appearance/test_geometry.py) | The centre of a 100 × 60 mm rectangle is 30 mm inside. A point 3 mm and 4 mm beyond a corner lies 5 mm outside. | Measuring to the filled region gives zero throughout the interior. Rounding before classification loses the side at ±0.0004 mm. |

**Saw loss.** The frame check maps all 996 joined sample columns back to
the blank. Adjacent centres at 99.875 and 100.125 mm recover 99.875 and
103.125 mm. That 3.25 mm spacing includes the 3 mm cut and one sample
interval. The three cream marks retain 16, 0 and 32 texels, agreeing
with the independent column deletion. The [editable rail and undo](#cut-turn-and-reassemble)
now agree. Count the direct frame queries only once.

**Independent point checks.** At all 96,000 centres on the two
[V2 grids](../../spec/vectors/appearance/geometry.toml), the three path
decisions agreed with the shadow intervals X = [28, 72], [4, 48] and
[−20, 24] mm. Distances agreed with taking the nearest point on each
of the four segments. At the exact cover edge the view is 25% open,
while the nearest centre on each grid is 50% open. These checks used
direct queries only. The [studio handoff](#offline-studio-handoff)
checks an independent reader separately.

**Precision.** Both rectangle queries use the same closed-edge test.
The library keeps rational values through classification, interpreting
floats by their round-trip decimal spelling. It checks unit axes and
orthogonality within 10⁻¹². A distance that cannot be reported within
0.001 mm is unresolved. Callers supply the piece, domain and frames.
Sampled handoff and decoded error belong to 08.

Run the library tests from the checkout root. They also run in the
[regular Python suite](../../tools/check_python.py).

```sh
sdk/python/.venv/bin/python -B -m unittest discover -s lib/appearance -v
```

### SDK access

**07 · 20/20 through the public API.** The [host example](../sdk-workflow.md#measure-a-surface)
uses `via.library("appearance.measure")`. The [library](../../lib/appearance/measure.py)
returns one result with its source, revision, domain, input and answer
frames, unit, assumptions and direct precision. The caller identifies
the actual input revision. Unknown ownership and missing covers produce
diagnostics without a measurement.

The [host lookup test](../../sdk/python/tests/test_host.py) first rejected
the unknown library ID. The [public query tests](../../sdk/python/tests/test_appearance.py)
then detected the missing module. After installation they passed
**8/8** original coordinate, **8/8** visibility and **4/4**
distance vectors. The joined rail still maps to 100 and 103 mm and
an independent pass across 996 columns retained 16, 0 and 32 cream samples.
On a second drawing the same public entry point gave 5 mm outside the
panel and ½ open. The installed calls also matched the independent path
and segment checks at all 96,000 V2 centres. The SDK rejects direct lookup
of the three internal modules. Without the public entry point a studio
would have to load those files itself and attach the measurement context.

On 20 December 2026 a [local development wheel](../distribution.md#local-wheel-development)
passed the [wheel smoke test](../../tools/dist/smoke_wheel.py) on macOS
ARM64 with Python 3.12. All 72 installed SDK tests passed in a fresh
environment outside the checkout. The two documented examples ran from
empty directories. To repeat just the Appearance tests from the checkout
root, use the Python executable from that installation.

```sh
python -IB -m unittest discover -s sdk/python/tests -p test_appearance.py -v
```

The regular checkout tests use a temporary wheel layout. Installed runs
use the actual wheel. Both exercise the same 20 named vectors, counted
once. [17–20](#installed-acceptance) verified the complete installed workflow.

### Offline studio handoff

**08 · 11/11 through the installed library.** The [SDK guide](../sdk-workflow.md#hand-off-data-to-a-material-artist)
shows how to produce the registered images, table and instructions.
The tests initially failed on the missing module and unknown SDK ID.
The [11 transfer vectors](../../spec/vectors/appearance/geometry.toml)
ran in the checkout and against the installed development wheel. The
wheel smoke test passed all 76 installed SDK tests, including a standalone
coordinate export. A second run of the two-section drawing reproduced
all 14 handoff files byte for byte on this machine.

| Checks | Result |
|---|---|
| [Sampling](../../lib/appearance/test_sampling.py) · 4/4 | Grid lines, upper limits, invalid inputs, ties to even and the inclusive minimum margin. |
| [Precision and registration](../../lib/appearance/test_transfer.py) · 3/3 | Direct and sampled limits differ. Missing metadata, a changed decoding rule, colour conversion, an unbounded filter or a replaced image disqualify the margin. Direct queries remain available. |
| [Independent reader](../../lib/appearance/test_handoff.py) · 4/4 | CSV and PNG codes agree throughout both grids. The corner stays protected. Neither the exact cover edge nor the two points sharing a cell can be decided from the sampled values alone. The studio chooses roughness. |

The [Blender readback](../reports/appearance/08/README.md) checked both
faces at 96,000 centres per face. Removing the allowance for sampling
and decoding put gloss inside the 3 mm margin in 4 and 20 cells per face.
With the allowance both counts were zero. [19](#installed-acceptance)
checked game delivery. [18](#18--human-direction-and-agent-operation) records the owner's assessment.

### Standalone painted rail

**09 · 8/8 for this milestone, the first 8 of 15 rail vectors.** The missing
recipe import and unknown SDK ID failed first. The [recipe tests](../../lib/appearance/test_painted_wood.py)
then ran in the checkout and against the installed development wheel.
The [SDK smoke test](../../sdk/python/tests/test_appearance.py) also
exercises the same-colour example. Count the observation once.

| [Rail vectors](../../spec/vectors/appearance/rail.toml) | Result |
|---|---|
| `rail_recolour`, `rail_undercoat`, `rail_wood_swap` | Only the selected visible layer changes. Wood wins overlaps and survives a colour match with either coat. The end stays independent. |
| `rail_replace_mask`, `rail_unregistered_mask` | Moving the scratch from file row 87 to 86 raises it 0.25 mm. Unknown registration holds the masked face. |
| `rail_cut_end`, `rail_missing_end` | The two corner centres follow +Y across and +Z up. A long-face image alone leaves the required end unresolved. |
| `rail_protected_label` | Direct top recolouring keeps X = 83 mm and changes X = 83.0001 mm at Y = 20 mm. Both bare samples stay bare. This is a point test without a sampled exact-edge claim. |

The [drawing](../../examples/appearance/rail/README.md) uses
[the public recipe](../sdk-workflow.md#paint-a-wooden-face). An
[independent check and two Blender views](../reports/appearance/09/README.md)
cover the actual glTFs. Five ordinary packs passed. Replacing pixels
by colour alone would have repainted 105 walnut pixels in the separate
brown-on-brown test. Keeping the selections with the source avoids
reconstructing them from a finished image. An ordinary image still
serves the viewer.

### Cut, turn and reassemble

**10 · 6/6 new vectors, 14/15 rail vectors overall.** The [edit tests](../../lib/appearance/test_edits.py)
and [SDK undo test](../../sdk/python/tests/test_appearance.py) first failed
on the missing piece operation. They now pass against the installed wheel.
The [18 exported models](../reports/appearance/10/README.md) were read back
without the authoring library. All 18 packs passed. The five ingredient
comparisons from 09 rebuilt byte for byte.

| [Rail vectors](../../spec/vectors/appearance/rail.toml) | Observation |
|---|---|
| `rail_trim` | Keep 840 columns. The three test scratches retain 32, 16 and 0 cells. The illustrated rail loses 214 cream pixels. The exported colour matches a simple crop. |
| `rail_edge` and `rail_edge_ambiguous` | Enable the 3 mm strip before trimming. Its first column changes from 996 to 828 and back. X = 207 mm qualifies, X = 206.9999 mm does not. Two possible successors hold the affected face. |
| `rail_fitting` | With the brass at X = 80 mm in both models, only a declared old seat keeps its earlier colour at X = 208–210 mm. |
| `rail_saw_marks` | A quarter turn carries the marks and grain. After closing the gap, the last left and first right columns come from 399 and 412. The marks retain 16, 0 and 32 cells. Undo restores 16, 16 and 32. |
| `rail_undo` | Undo the darker wood, trim, edge rule and retint. Rebuilding from the earlier drawing restores the model, referenced images, bindings and source record. |

**Removal check.** A plain crop suffices for a fixed image. On a second
small sign with a different repeat, two samples per mm and a half turn,
a crop lost the active strip at the new edge. Without the original
piece frame the maker must also carry the offset into the grain and
each saved mask. The [recipe](../../lib/appearance/painted_wood.py)
retains that information. The drawing chooses the poses, history and
undo sequence.

### Replace unrelated timber

**11 · 6/6 new vectors, 15/15 rail and 5/7 recovery.** The SDK lookup
and [rail tests](../../examples/appearance/rail/test_recovery.py) first
failed without the review and replacement drawing. The installed wheel
now runs the [nine requests](../reports/appearance/11/README.md).

| Reference | Observed through the installed wheel |
|---|---|
| `rail_reused_name` | The same glTF bytes, including the name and UVs, left the original scratch unlocated on the ash. The preview names the omission and offers three repairs. |
| `first_export`, `missing_retry` | The first report identifies no earlier copy. Replacement and retry kept the earlier walnut files intact. Only the independent badge was exported in these three requests. |
| `far_permission`, `permission_scope` | Only 1/6 scope checks released the requested output. A different source, relationship, reason, output or missing bound image prevented release. The distant copy alone cannot complete the pack or its scene. |
| `explicit_repairs` | Remap and a supplied mask selected the second of the two probes at both resolutions. Removal selected neither. All three produced complete checked deliveries without an omission. |

**Removal check.** The [hatch comparison](../../lib/appearance/test_recovery.py)
replayed six decisions from the [separate hatch study](../reports/appearance/a8/recovery/README.md)
with and without the [review](../../lib/appearance/recovery.py). The manual
version restores separate tests for the two distances, the scoped grant,
validity and the pack. The rail adds a scene that depends on that pack.
Share the permission and dependency checks. The artist still locates
the mark and the host supplies actual binding checks and the preview.

These requests write fresh directories. Milestone 12 still owes
`checked_pair` and `undo_revision`. Milestone 13 owns all five interruption vectors.

### Replace a complete group

**12–13 · 7/7 recovery and 5/5 interruption.** The first attempts lacked
the selection and versioned drawing. The [installed reader and writer](../reports/appearance/19/README.md#1213--replace-the-whole-group)
now keep a complete earlier revision, if present, until a verified switch.
Only B/B satisfied a request for B. Undo restored A at both resolutions.
The writer also rejects a stale image created inside a fresh job and a
member changed just before selection.

**Removal check.** The [independent hatch](../../examples/appearance/rail/test_interruption.py)
had five A files and one B image after an unsafe update. Its pack passed.
With the selector a reader spanning the change retained all six A files.
A subsequent reader got all six B files. Each retry checked new inputs,
contents and permission. No compiler replacement behaviour changed.

### Rebuild selected placements

**14–16 · 12/12 placements.** The first checks lacked the placement tools
and drawing. The [landing](../../examples/appearance/landing/landing.py)
now joins full names across row reordering. The installed builds exercised
an ordinary copy, a hand placement and a configurable producer. No selection
or no request means no new finish. The [candidate checks](../../examples/appearance/landing/test_landing.py)
hold wrong assignments, changed images, a moved cover, a changed neighbour
and a changed gap. A stale job for an earlier spill also held the middle
model even though the world ID was unchanged.

**Removal check.** In the [separate plaque example](../../lib/appearance/test_placement.py)
one group by first model loses an interaction identity and a detail copy.
Four separate groups duplicate one compatible delivery. The complete
facts gave three groups. Checking only the edited plaque missed the
neighbour's move. Keep the small comparison helpers in offline authoring.

### Installed acceptance

**17–20 · 4/4 installed outcomes.** The original wheel lacked
the drawings. New tests also exposed an inventory that could omit a
reviewed drawing or accept unrelated art. The updated [development wheel](../distribution.md#local-wheel-development)
contains the selected scripts and source art. The [installed runner](../../tools/check_appearance.py)
recorded [70/70 reference observations](../reports/appearance/18/vectors.json)
again in the [closing build](../reports/appearance/19/readiness.json).
Godot loaded all [13 checked builds](../reports/appearance/19/README.md#19--inspect-godot)
with matching texture contents. The two selected copies split and returned
to sharing. The third copy changed zero pixels. The independent plaque
reader also ran in an environment without Via. The owner accepted the
comparison below on 20 December 2026.

### 18 · Human direction and agent operation

**Closed on 20 December 2026.** The person directs the work and judges the result.
They can have any level of artistic or technical experience. The coding
agent operates the tools, interprets ordinary language and delivers the
asset. The owner selected this workflow on 20 December 2026. This changes
how we assess usefulness. R87 and the technical checks stay in force.

Use the [trial sheet](../../examples/appearance/TRIAL.md). Compare the
same agent given the same source asset and direction twice. One route
uses ordinary material tools. The other uses the installed
[studio handoff](../../examples/appearance/USAGE.md#give-a-studio-data)
and a separate material reader. Keep the authoring files separate.
Both routes get identical game delivery, cameras and lighting. Record
which ran first, shared knowledge and any advantage from a prepared example.

**Accepted run · 3/3 pairs delivered.** The person delegated routine edits
and requested uninterrupted execution. The [plaque comparison](../reports/appearance/18/README.md)
records the matched wood, eight differing roughness pixels at the corners
and two exact restorations. The [owner's assessment](../reports/appearance/18/README.md#owner-assessment)
accepted the complete sequence after the rerun. No preference between
routes or per-image rating was supplied.

**Performance rerun.** [All three edits](../reports/appearance/18/performance.md)
ran with the ordinary scripts and both installed versions. The timers included
startup, the full handoff and the independent material. The checks covered
bytes, bound images, margins and undo separately from timing. Row processing reduced
the sum of the Via medians by 91.5% with 15/15 game views unchanged.
Keep elapsed times as observations. The regression test checks repeated
work independently of processor speed.

1. Begin with an existing plaque. Replace walnut with lighter ash.
   Preserve the illustration, metal, shape and gloss.
2. Widen the matte border from 3 to at least 7 mm.
   Keep the ash and the artwork.
3. Undo only the last change. Compare with the saved
   first result in the game. Check the delivered files and bound images.

Preserve each pair for review together. Execute the agreed sequence
without requesting approval for routine steps. Record the supplied
brief separately from the person's own words. Apply corrections to the same
task in both routes. Preserve a rejected result or a hold in the record.
Compare [what changed](#what-to-record-for-one-edit), what the person
had to explain again, work the agent repeated, custom code, repairs,
measured time and preference. Report ties and missing measurements.
Matching frames alone cannot answer whether the person got what they meant.

The assessment, handoff, delivery checks and undo are recorded. A trial with the owner
does not establish independent adoption, unaided SDK usability or general
time savings. Reopen any failed check. Standard readiness requires all 20.
Publication remains a separate decision.

### Implementation and verification

The [numbered roadmap](roadmap.md) tracks these five stages. The first
three milestones cover codification. The remaining seventeen cover
implementation and verification. The SDK and library share the
same reference results. The initial studio format is documented with the SDK.

| Stage | Milestones | Engineer-weeks |
|---|---|---:|
| [Specify and review](roadmap.md#specify-and-review) | 01–03 | 2–3 |
| [Calculations and access](roadmap.md#calculations-and-access) | 04–08 | 3–5 |
| [Painted wood and recovery](roadmap.md#painted-wood-and-recovery) | 09–13 | 2–4 |
| [Selected placements](roadmap.md#selected-placements) | 14–16 | 3–5 |
| [Installed acceptance](roadmap.md#installed-acceptance) | 17–20 | 2–4 |

**Original planning range.** The estimate was **12–21 engineer-weeks** after ratification.
That includes 2–3 for codification and 10–18 for implementation and
verification. The original 14–24 estimate included a further 2–3 for
scope evidence and preparation. These are effort estimates for one
experienced Via engineer with artist and reviewer access, excluding
waiting time. They assume the current pack route, one outside material
tool such as Blender and Godot delivery. Another game engine, general
shader exchange or a broader catalogue would require a new estimate.

**Completion evidence.** Follow the [contribution sequence](../../CONTRIBUTING.md#how-work-is-done).
Demonstrate an installed consumer without study folders, private scripts
or a working checkout. Verify fresh and repeat builds from declared
inputs, version and named seeds, changed input detection and undo.
Keep deterministic build artefacts separate from renderer-dependent
frame comparisons. Check ordinary external models and textures with
appearance disabled, a usable starting finish, a separate studio
material and opted-in placements in a game build. Record the target,
costs and visual limitations. Apply the [distribution checks](../distribution.md#verify-a-local-build)
to the chosen package and [loader checks](../../engines/godot/README.md#test-the-reader)
if the loader changes. Publication is separate.

**Evidence to retain.** Keep the approved baseline and reference data
available with their source and reproduction instructions. The current
local PNGs, reports and study logs support review. They do not substitute
for reproducible authoring inputs and tests in a clean checkout. Report
which examples can be distributed and what source or licensing work
remains before packaging.

### Earlier views for comparison

[Centre the overhang](ledges.md#rain-and-shade), then hold its new position
fixed and [vary the history](ledges.md#three-histories). Compare a
[flat finish](ledges.md#the-simple-finish) with individual moss shoots.
[Change a beam cut](walnut.md#two-cuts-through-one-beam)
and [replace one end image](walnut.md#updating-just-the-end). Compare a
[quarter turn](walnut.md#turning-and-reassembly) with a new cut.
[Move a brass pull](chest.md#moving-the-brass-pull)
on fresh and worn paint. Then [hold the new location fixed](chest.md#the-same-position-with-different-histories)
and change the past installation. This tests one object and a reversible edit.
Look under [a rolled birch strip](bark.md#under-a-loose-edge)
and follow the patch it leaves. Compare the [same oak with two moss placements](bark.md#which-grooves-stay-bare).
The [leather creases](leather.md#inside-and-outside-the-bend),
[two denim tears](fabric.md#which-yarns-break),
[chipped porcelain rim](ceramics.md#what-the-rim-loses),
[metal contact paths](metal.md#moving-the-contact-path), [pine bevel](wood.md#tilting-the-saw),
[thicker amber base](glass.md#changing-the-base) and [marble cuts](marble.md#a-fresh-cut)
remain available for comparison. Those individual examples have no new
delivery claims from the radio or platform tests.

## Proposed comparisons

The original plan began with **marble bookends**. Moving a cut
and moving a piece are easy to confuse in a still image. The pair isolates
that distinction without needing a theory of wear. Use wood as an independent
check and glass as the case where the renderer may already do the work.

| Study | What the artist supplies | Change and observation | When to keep the simpler solution |
|---|---|---|---|
| **Marble bookends** | One block or two, scale, vein pattern and cutting planes | Recut, separate, turn and reassemble. Compare points in the original block. Allow for the strip removed by the saw. Move the pair together under fixed lighting. | Existing object coordinates or a baked image retain the intended relationship through the edits. |
| **Walnut box and architectural beam** | Solid wood or veneer, grain direction and scale | [Box and beam trial](walnut.md) trims the beam, bevels both objects and reverses the turns. Compare six original images, a new end image, a supplied face and the solid. | A separate end image suffices, or the artist wants independent veneer faces. |
| **Tinted glass bottle** | Wall shape, tint and the intended viewing distance | [A3 in Blender](glass.md#changing-the-base) compares surface tint and absorption at two base thicknesses with a fixed silhouette. Repeat at play distance and change the light separately. | The simple tint reads at play distance, or the host resolves the difference from the supplied material and shape. |
| **Brass fitting** | Plate location, intended contact, protected finish and any past installation | [One chest](chest.md) compares a design change with relocation after use. [The radio](authoring.md) adds a separate construction, an explicit decal and the retained mesh. | An explicit mask or a decal is easier to control. Present contact alone cannot identify an old footprint or a regularly held grip. |
| **Stone ledges** | Identical stone, a source of exposure, time assumptions and a protected inscription | [One overhang](ledges.md) moves with history fixed. Keep the same shelter and vary past exposure. Compare a flat finish and an optional clear margin around the carving. | The change is entirely lighting, or a supplied stain already communicates the intended history. |
| **Glazed vessel** | Motif, count, band position and the rule for stretching it | Reshape the profile. Compare a supplied band mapped by profile distance with one tied to named construction points. | A simple image follows the intended band without repair. |

### Other material studies

Choose a second subject for the assumption it can challenge. These families
are options for A3 and A4.

| Family | Possible subjects | Useful contrast |
|---|---|---|
| Wood | [Walnut box and beam](walnut.md), oak, ebony | Solid cut, end grain and veneer |
| Stone | [Marble](marble.md), [limestone](ledges.md), granite, sandstone, jade | Continuous veins, visible grains, bedding and transmitted light |
| Metal | Brass, copper, brushed steel, cast iron | Directional polish, casting and surface change |
| Glass | Clear, coloured, frosted, cut crystal | Surface finish, interior tint and facets |
| Ceramic | Porcelain, terracotta, cracked glaze | Body colour, glaze and exposed clay |
| Fabric | [Linen, denim, tweed and silk](fabric.md). Velvet remains open. | Thread direction, changing highlights and loose ends |
| Leather | [Smooth, pebbled, pull-up and nubuck](leather.md) | Folds, colour under stretch and lasting wear |
| Bark and moss | [Oak, Scots pine, paper birch and London plane](bark.md) | Crack direction, exposed layers and placement of moss |
| Manufactured finishes | [Paint and lacquer](chest.md). Enamel and rubber remain options. | Layer order, chips and an intact protective coat |

## What to record for one edit

Keep the comparison small enough that a reader can repeat it.

- **Before.** Name the part, the artist's decision, the physical dimensions,
  the changed input and the detail that must stay fixed. Record supplied
  sources, versions, seed if used, camera, lighting and output size.
- **After.** Compare the same edit with a plain material, a capable existing
  workflow and any proposed helper. Count independent inputs, repeated
  decisions, manual repairs and regeneration time. Note which faces or
  other parts changed unexpectedly.
- **By eye.** Inspect a close view, a normal play view and one revealing
  angle. Record seams, scale, motion of the pattern, recognisability and
  the artist's preference separately. An image of an unlit colour map can
  help distinguish a mapping error from a moving highlight.
- **On delivery.** Record file sizes, texture dimensions and channels,
  runtime memory if measurable, renderer and hardware. Keep an unknown
  measurement marked unknown. File size alone cannot establish memory cost.
- **On undo.** Restore the input, check unrelated work and compare the
  recovered pattern and bindings. State exactly which outputs were checked.

## How to decide whether to share a helper

Apply [doctrine §4](../doctrine.md#4-how-a-challenge-is-ruled) to each
finding. A successful image proves little about the need for a shared tool.

| Outcome | Evidence that would support it |
|---|---|
| Existing tool or renderer | The established workflow handles the edit and delivery at acceptable cost. |
| Local recipe or example | The rule is useful and teachable but depends on a particular object's construction or the artist's taste. |
| Separate offline tool | Independent makers repeat the same preparation and benefit from it without a Via world. |
| Small Via facility | Independent uses lose the same information already known to Via, and the current contract or a local recipe cannot carry it economically. Identify the loss precisely. |
| Leave open | The second use, visual benefit or cost comparison is missing. |

Before recommending shared support, repeat the removal test on an independent
subject. Keep the working path for supplied images and outside packs. The
[charter](../charter.md#via-appearance) covers bounded offline material
authoring under R87. Craft construction remains independent under R86.
[Other texture creation and rendering](../charter.md#what-we-do-not-own)
remain outside Via's scope.
