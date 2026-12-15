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
| Supply assets | [Pack contract](../spec/assets.md), [asset credits](../ASSETS.md) |
| Read fields or fit geometry | [Fields](../spec/fields.md), [surfaces](../spec/surfaces.md), [spans](../spec/linear-spans.md) |
| Author specialist geometry | [Caverns](../spec/caverns.md), [rock](../spec/rock-surface.md), [dunes](../spec/dunes.md), [masonry](../spec/masonry.md), [vegetation](../spec/vegetation.md) |
| Extend a build | [Python SDK](../sdk/python/README.md), [step protocol and trust](../spec/protocol.md) |
| Drive the compiler from Python | [Host operations](sdk-workflow.md), [local wheels](distribution.md#local-wheel-development), [assembled geometry checks](../spec/static-review.md) |
| Understand a failure | [Diagnostics](../spec/diagnostics.md), [conformance cases](../spec/cases/), [runner](../tools/conformance/README.md) |

The [CLI](../crates/via-cli/) lists available commands with `via --help`. A specification can reserve vocabulary ahead of implementation. Check the corresponding cases and the [open work](../TODO.md) before relying on a reserved feature. Current engine integration is described in the Godot guide. Other proposed integrations remain design work.

## Contribute

The [charter](charter.md) describes the project's scope. The [doctrine](doctrine.md) records design decisions and the [layer map](layers.md) identifies the owner of each mechanism. See [contributing](../CONTRIBUTING.md) for the test sequence, [the domain ledger](ledger/README.md) for vocabulary, and [challenges](challenges.md) for the examples behind each request.

## Historical evidence

The [initial compiler plan](plan.md), [kit plan](plan-kits.md), [first evaluation](reports/first-cut.md) and [follow-up review](reports/revisit.md) preserve earlier decisions and measurements. Their commands, dates and counts describe those revisions. Use the installation guide and current example READMEs for a new checkout.
