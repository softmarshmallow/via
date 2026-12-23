# Documentation

## Build a world

1. [Install or update Via](install.md). For a Windows source build or work on the compiler, use [development setup](install.md#7-development-and-windows).
2. [Move a stream crossing](../examples/ford/README.md) and compare two builds. [Browse the gallery](../examples/README.md) for more worlds and their requirements.
3. [Open the result in Godot](../engines/godot/README.md) or read the [build format](../spec/build.md). The [glTF exporter](../engines/gltf/export.py) writes a static scene for inspection.
4. [Walk Alder Crossing](../examples/engines/godot/README.md), move its bridge and reimport the world with local scene overrides.
5. [Draw a plan and inspect a composed edge](../examples/exchange/README.md). Follow [a lease through a town](../examples/bellport/SAFFRON.md) and [compare the views](../examples/README.md#follow-one-question). Use `libvia==1.0.0a2` for the build comparisons.

## Choose a contract

| Task | Start here |
|---|---|
| Write a world, layer or change | [Vocabulary](../spec/vocabulary.md), [documents](../spec/documents.md), [formulas](../spec/formulas.md) |
| Combine worlds or constrain an edit | [Composition](../spec/composition.md), [identity](../spec/identity.md), [authority](../spec/authority.md) |
| Track offline material authoring | [Appearance roadmap](appearance/roadmap.md), [installed guide](../examples/appearance/USAGE.md), [Godot comparisons](reports/appearance/19/README.md), [worked edits](appearance/painted-rail.md), [specification](../spec/appearance.md) and [cases and vectors](../spec/appearance.md#8-conformance) |
| Supply assets | [Pack contract](../spec/assets.md), [asset credits](../ASSETS.md) |
| Read fields or fit geometry | [Fields](../spec/fields.md), [surfaces](../spec/surfaces.md), [spans](../spec/linear-spans.md) |
| Author specialist geometry | [Caverns](../spec/caverns.md), [rock](../spec/rock-surface.md), [dunes](../spec/dunes.md), [masonry](../spec/masonry.md), [vegetation](../spec/vegetation.md) |
| Extend a build | [Python SDK](../sdk/python/README.md), [step protocol and trust](../spec/protocol.md) |
| Drive the compiler from Python | [Host operations](sdk-workflow.md), [local wheels](distribution.md#local-wheel-development), [assembled geometry checks](../spec/static-review.md) |
| Understand a failure | [Diagnostics](../spec/diagnostics.md), [conformance cases](../spec/cases/), [runner](../tools/conformance/README.md) |

The [CLI](../crates/via-cli/) lists available commands with `via --help`. A specification can reserve vocabulary ahead of implementation. Check the corresponding cases and the [open work](../TODO.md) before relying on a reserved feature. Current engine integration is described in the Godot guide. Other proposed integrations remain design work.

## Contribute

The [charter](charter.md) describes the project's scope. The [doctrine](doctrine.md) records design decisions and the [layer map](layers.md) identifies the owner of each mechanism. See [contributing](../CONTRIBUTING.md) for the test sequence, [the domain ledger](ledger/README.md) for vocabulary, and [challenges](challenges.md) for the examples behind each request.

## Research

[Via Appearance](charter.md#via-appearance) is a maintained, optional offline authoring feature under [R87](doctrine.md#the-second-edit-in-appearance). The [final readiness review](appearance/roadmap.md#final-readiness-review) records 20/20 milestones and the limits of the local development build. See the [ratified RFC](appearance/rfc.md#ratified-scope), [division of responsibilities](appearance/rfc.md#decision-matrix), [chapter](../spec/appearance.md) and [cases and vectors](appearance/plan.md#conformance-review). Try the [three measurements](sdk-workflow.md#measure-a-surface) or [send data to a studio](sdk-workflow.md#hand-off-data-to-a-material-artist) in a local development wheel.

Read the [four validation results and limits](appearance/validation.md), [scientific classification](appearance/science.md), [radio and platform removal tests](appearance/authoring.md) and [matched Godot captures](appearance/delivery.md). The [delivery plan](appearance/plan.md#path-to-a-standard-feature) separates these trials from implementation and installed acceptance.

Start with the [comparative synthesis of twelve appearance studies](appearance/synthesis.md). Follow a cut through walnut, move a brass fitting or slide a roof over carved stone. Each comparison separates the artist's choices, construction facts and rendering from the work still needed to deliver a game asset.

The [weathered entrance](appearance/entrance.md#visual-baseline-01) is the first frozen visual baseline. Compare the cut, two handle histories and a moved overhang, then review the [evidence behind the nine choices](appearance/review-notes.md). The separate [stylised demo](appearance/entrance.md#one-illustrated-treatment) remains available for optional visual checks.

The [appearance ledger](appearance/ledger.md) surveys how artists make textures and how construction, placement and use affect a finish. Compare [one marble image and a procedural solid](appearance/marble.md) on a slab, an arch and a fresh cut. Explore [four stones](appearance/marble-samples.md), [glass vessels](appearance/glass.md), [wood cuts](appearance/wood.md), [worn and corroded metals](appearance/metal.md), [glazed and chipped ceramics](appearance/ceramics.md), [folded and frayed fabric](appearance/fabric.md), [creased and worn leather](appearance/leather.md), [bark with moss](appearance/bark.md), [paint and lacquer on a chest](appearance/chest.md), [a walnut box and beam](appearance/walnut.md) and [carved stone ledges under a moving overhang](appearance/ledges.md) with real references. Read the [physical evidence for wood, marble and glass](appearance/foundations.md) alongside the [artist workflows and export paths](appearance/workflows.md). The [plan](appearance/plan.md#codification) explains how the comparisons inform the first specification and tests.

## Historical evidence

The [initial compiler plan](plan.md), [kit plan](plan-kits.md), [first evaluation](reports/first-cut.md) and [follow-up review](reports/revisit.md) preserve earlier decisions and measurements. Their commands, dates and counts describe those revisions. Use the installation guide and current example READMEs for a new checkout.
