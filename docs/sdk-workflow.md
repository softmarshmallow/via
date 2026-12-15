# Using Via from a Python host

The [Godot example](../examples/engines/godot/README.md) builds a candidate
world on each edit and keeps the last good scene playable. This involves two
different Python contexts. The host selects a build and checks its files.
The compiler supplies the step SDK to library code during a build. The Godot
reader owns the live world and the player's scene bindings.

## Build, inspect and restore

[The hillside exchange](../examples/exchange/README.md) compares a
brief with exported boxes, then checks native bindings. Follow the
named changes from the same base. Keep the required extent in the
brief so that removing a whole assembly cannot erase the check.
For a larger edit, [Saffron Passage](../examples/bellport/SAFFRON.md)
reads back the bound town before changing its selected build. Its
[review pages](../examples/README.md#follow-one-question) can be discarded.

Run this in an empty directory with `libvia==1.0.0a2` or a matching
[development wheel](distribution.md). For older installations without
`via.host`, use the [CLI workflow](install.md#first-build).

```python
import os
from pathlib import Path
import shutil
import via
from via import host

world = shutil.copytree(via.runtime_path() / "examples/ford", Path("ford")) / "world.toml"
store = os.environ.get("VIA_DEV_STORE")
base = host.build(world, out="base", store=store)
moved = host.build(world, out="moved", store=store, changes=["downstream"], against=base.path)
restored = host.build(world, out="restored", store=store)
assert host.check(restored.path).id == base.id != moved.id
print(moved.id, len(moved.manifest["chunks"]), moved.diagnostics["lints"])
```

The first action to repeat was a checked rebuild. In the CLI branch of the
example, each edit needs two subprocess calls, a manifest read and JSON
decoding before reader validation. The host branch uses one call, no caller
decoding and no private SDK imports. Both branches run the same two native
commands. The gate after compilation still belongs to the consumer. Build
in a fresh directory and select it only after the reader accepts it.

Both calls accept a per-command `timeout` in seconds. On timeout or keyboard
interruption the host stops and reaps its child, then propagates
`subprocess.TimeoutExpired` or `KeyboardInterrupt`. Discard any partial
candidate. A nonzero exit raises `host.CommandError`, a
`subprocess.CalledProcessError` carrying `returncode`, `stderr` and
`diagnostics` (the command's report, or `None` if unavailable). Check each
lint's `ran` flag. A successful build can skip an untrusted lint. Review the
step before using `via trust` with a project-specific profile.

## Operations and ownership

| Task | Entry point and context | Units, output and failures |
|---|---|---|
| Install and find resources | Install one platform wheel in a virtual environment. Use `via.runtime_path()` in the host. | Returns a path. A missing runtime raises `FileNotFoundError`. The package, CLI, step protocol and build format each have their own version. |
| Build or check | `host.build(world, out=..., store=..., changes=..., against=...)` or `host.check(path)` | `Build.path`, `Build.id`, `Build.manifest` and `Build.diagnostics` follow [the build contract](../spec/build.md). An unsupported format raises `ValueError`. A missing compiler raises `FileNotFoundError`. |
| Inspect inputs | Read `build.manifest["run"]["inputs"]` and `build.manifest["files"]`. | Source names and digests, output bytes and digests. Keep the manifest with the files. Pack locations can change on relocation. |
| Explain an edit | Pass `changes` and a checked baseline directory as `against`. Read `changes.json` and use `via explain NODE WORLD --out DIR`. | The change report uses metres for positions. The run report beside the build shows recomputation. An invalid baseline is a build diagnostic. |
| Review final geometry | In a wheel host, use `via.library("land.contact")` and `via.library("review.geometry")`. | These reviewed IDs return cached modules. Ground probes use integer millimetres. Unknown IDs or incompatible runtime markers raise `ValueError`, missing modules raise `FileNotFoundError`. |
| Compare draw faces | [`via.library("review.surfaces")`](../spec/static-review.md#4-competing-draw-faces) takes final visual triangles, including same-batch faces. | Use integer world µm, triangle refs for this capture, stable authored owners and an explicit bound on prior rounding. Check draw states and individual eye rays separately. |
| Generate a shared finish | [`via.library("masonry.boundary")`](../spec/masonry.md#12-owned-surface-of-a-panel) partitions one opaque panel. | Declare permanent cover ownership in the same plane and state. Keep collision, support and independent parts intact. |
| Read a plain step | `via.request()` or the step function's argument, using the data handed to the command | Plan coordinates in mm. The full view is available. No request or an engine-only call raises `via.NotAWorker`. |
| Query a worker | `step.features`, `step.instances`, `step.fields`, `step.eval`, `step.terrain_at` | XY in mm, Z in metres and instance facing in millidegrees. An engine refusal raises `via.RpcError`. Finished data requires lint or export. |
| Place a part | A library or user generate step uses `step.out.instance`. | XY in mm, optional surface selector Z in metres, facing in degrees. A supplied height requires a kind surface. A failed step produces a located diagnostic. |
| Export | Run the [installed glTF exporter](install.md#export-a-static-glb) on a checked build or use the Godot export preset. | GLB geometry in metres, CLI exit 1 on export failure and 2 on argument errors. Godot owns its own export diagnostics. |
| Import and reload | Copy the reader from the [wheel resources](install.md#files-in-the-wheel). The example validates a whole import before selecting it, then uses `prepare` and `stream.reload`. | Godot maps plan (x, y) and elevation z to (x, z, −y) in metres. Check reader diagnostics and retain the old scene on failure. |

## Compatibility and limits

1. **Every rebuild.** An unchecked candidate can replace a working scene.
   The host checks before returning a manifest, while Godot checks bindings
   and its map. A copied reader is already supported by `runtime_path()`.
   No extra export or reload API is needed.
2. **Every geometry review.** A path to a Python library does not by itself
   give a shared class identity. Searching the runtime by modifying
   `sys.path` also exposes unrelated names. Use `via.library` in a wheel
   host. The four module IDs above are the entire supported set. A project
   step still has only its normal transport and declared inputs.
3. **Each optional ground read.** The old helper could hide an internal
   engine failure as absent terrain. Only a missing surface is optional.
   Ambiguous selectors and RPC failures now reach the caller. Plain field
   adapters use a bare `LookupError` to signal no match.
4. **Switching step transports.** Both return a dictionary-compatible
   `FeatureList` with `.names`, `.points(i)` and `.attrs(i)`. Use `len(rows)`
   for the number of features. A selector list is deduplicated in name order.
   Plain reads retain the supplied columns and use a vertex test for
   `within`. Use a worker for full intersection tests, `given:` or producer
   expansion, and a lint or export worker for `resolve_names`.
   For a region, iterate `rows.rings(i)` by piece. Each piece holds the
   outer ring followed by its holes. Older plain commands received only
   the first outline. This can change a check that counts islands or
   measures area. When switching between old and fixed binaries with
   the same custom `--sdk` directory, use a separate `--store` for each
   binary to avoid replaying a cached request. The bundled SDK's changed
   digest already distinguishes these builds.
5. **Occasional capability and type checks.** The engine offers 16 RPC
   methods in `initialize`. `step.methods` exposes that offer and
   `step.supports("surface.terrain_at")` accounts for phase. Direct calls
   keep the protocol's unknown-method and wrong-phase errors. `attrs` still
   JSON-decodes by default. Use `raw=True` for text like `"12"`, `"true"`,
   `"null"` or an empty string. A missing value stays absent. A list or
   table and its literal JSON spelling share a wire type. Consult a declared
   schema if the distinction matters.

The [SDK tests](../sdk/python/tests/) run in the checkout and again from a
copied directory in the [wheel smoke test](../tools/dist/smoke_wheel.py).
For a focused [conformance run](../tools/conformance/README.md), select
`--chapter protocol --case sdk_reads`, then `sdk_rings` for region holes
and multiple pieces, `c74_surface_questions` to run
an unchanged step, and `--chapter surfaces --case too_early` to test
the phase boundary. The shared `via` and `viasdk` objects and `via-step-1`
negotiation remain unchanged.

## Review one route

Use [`review.geometry`](../spec/static-review.md#1-clearance) with placed
faces in ENU mm. `clearance` reports the first obstruction or centre-line
gap along the route. Widening the body widens the obstacle test alone.
For a support-only pass give it no parts. For every part crossing the
open interior of a reservation use `conflicts` with the named support
and excluded categories. Contact confined to an end can block the first
query and pass the second.

Keep a required patch even if all stock is removed. If the capture itself
is missing, report that uncertainty. The [slipway trial](../examples/surface-review/SLIPWAY.md)
shows how to test a candidate filter and when one can measure an entire
patch with the existing draw operation. Version 1.0.0a2 includes the
route correction for gaps that cross vertices.

## Inspect a finished draw batch

Use a wheel containing the surface review helpers. The original 1.0.0a1
release predates these IDs. Send visual triangles after placement and
binding. For example, two triangles from one mesh share a projected patch
of 1200 mm² at a separation of 250 µm.

```python
import via

s = via.library("review.surfaces")
t = ((0, 0, 0), (120000, 0, 0), (0, 80000, 0))
a = s.Face("bay/2", "top/4", t, batch="stone")
b = s.Face("bay/2", "top/5", tuple((x+60000, y, z+250) for x, y, z in t), batch="stone")
stats = s.Stats()
hit, = s.overlaps([a, b], near_um=300, stats=stats)
assert (hit.reason, hit.separation_um, hit.area_mm2) == ("near_parallel", 250, 1200)
print(hit.first, hit.second, hit.patch_um, stats.candidates)
print(s.compatibility(hit, {a.ref: s.Draw("back"), b.ref: s.Draw("none")}))
print(s.exposure(hit, (60000, 30000, 900000), opaque=[]))
```

Keep the `Fraction` patch vertices for exact comparisons. Report `Decimal`
area and distance as strings when writing JSON. An integer millimetre
`Part` can enter via `s.visual_faces(part, uncertainty_um=...)` if the
caller knows its prior resolution. A nominal coincidence after rounding
needs a nonzero error bound. If the transform, slope or uncertainty is
unknown, recapture the draw vertices before assessing a tiny gap.

### From a triangle to an authored part

Keep each emitted `Face` together with its stable instance, member and
authored surface. Carry that record through filtering and batching. Build
the reference lookup from the same records immediately before review and
resolve both sides before returning a report. Reject ambiguous owners and
duplicate references. The [hatch example](../examples/surface-review/README.md)
shows why matching only the set of keys fails. Exchanging two skins can
reuse every triangle number. Renaming a member can even preserve every
coordinate. A fresh number from `visual_faces` is scoped to that capture.

### Before and after a turn

Keep the exact faces as well as the placed draw triangles. When both
faces undergo one proven common rigid transformation, run `overlaps`
in their shared frame **before rounding** too. Label the two reports.
Carry the original refs and transform the model patch to locate the
suspect area. Still check the entire placed batch across instances.
For unequal placements retain the relative transform. If it is unknown,
record that limitation and request better source data.

The [sloped vector](../spec/static-review.md#7-retaining-a-common-frame)
loses parallelism after rounding. A larger `near_um` or a nonzero
`uncertainty_um` cannot restore it. An empty result then says only that
no supplied parallel pair qualified. It cannot distinguish lost precision
from a real fold. There is no general clearance or flicker verdict.

### Measuring review cost

Consume the iterator directly. `Stats.faces` counts indexed triangles,
`candidates` counts unique pairs reaching the narrow phase and `findings`
counts yielded pairs so far. The median-split bounds tree uses linear
storage. Its traversal emits findings one at a time. Highly coincident
input can still cost quadratic time. The [cost exercise](../examples/surface-review/README.md#cost-exercise)
keeps the triangle count fixed and varies the number of candidates and
output records. The [workshop example](../examples/engines/godot/README.md#review-the-workshop-sills)
shows authoring and resampling an owned finish.
