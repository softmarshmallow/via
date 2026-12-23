# Appearance 12–20 · Installed results

**20/20 on the [roadmap](../../../appearance/roadmap.md#final-readiness-review).**
The owner [accepted the three pairs](../18/README.md#owner-assessment)
after the performance rerun. The installation and measurements below
describe the earlier technical run on one target. The [final verification](readiness.json)
identifies the closing build separately.

[Use the drawings](../../../../examples/appearance/USAGE.md) ·
[70 observations](vectors.json) · [Godot readback](measurements.json) ·
[Reproduce](#reproduce)

## Closing verification

On 20 December 2026 a fresh macOS arm64 installation passed the worker
probe, 70/70 vectors in 126 tests, four CLI cases, ten fixture checks
and 22 distribution tests. The [closing record](readiness.json)
identifies the wheel by SHA-256 and input fingerprint. All 44 packaged
Appearance files matched the local inputs and the installation. Compared
with the [timed build](../18/performance.md), only the reusable trial
instructions and package metadata changed.

Rebuilding the 13 cases reproduced the [measurements](measurements.json)
and all 26 close and play captures pixel for pixel. The outside reader
recreated the studio model, pack and two images without Via. Replaying
the [three pairs](../18/README.md#owner-assessment) reproduced 24 asset
files across both routes and all 24 handoff files against the
[saved hashes](../18/timings.json). The original timings stand.

## 12–13 · Replace the whole group

The walnut rail and its ash replacement had the **same Via build ID**.
Both glTF files still named the same relative PNGs. The images behind those
names changed. Selecting by world ID or checking the pack alone would let
a previous image through.

![The teal rail changes to red ash and returns to walnut. In a second edit only the spill disappears and returns.](undo.png)

For a request for B, the [rail test](../../../../examples/appearance/rail/test_versions.py)
substituted actual model folders in an otherwise complete B delivery.

| Close / distant | Pack check | Selected for B |
|---|---|---|
| A / A | Pass | Held |
| A / B | Pass | Held |
| B / A | Pass | Held |
| B / B | Pass | Yes |

The host verifies the model, both resolutions, bindings, decoded artwork
and dependent scene against the requested drawing. It compares a candidate
with freshly derived bytes. One deliberately faulty writer copied the old
distant face into a fresh job. The drawing check caught it. A missing stroke
reports both revisions and a remedy. A separate distant permission cannot
select a pair. With seed `rail_wear_7` the sequence **A → B → A → A**
restored both resolutions and all bindings. Changing the seed changed the nick.

The [second drawing](../../../../examples/appearance/rail/test_interruption.py)
uses a hatch, two glTFs, their two PNGs, a shared external buffer and
a pack. All six files differ between A and B. A child process stops at a
barrier. The test kills it, opens the result in a fresh process and retries.

| Writer stopped | Visible at stop and on restart | After a valid retry |
|---|---|---|
| First export, before selection | No selected group | All six B |
| After the close image, partway through the external buffer or after verification | All six A | All six B |
| After selection, before returning to the caller | All six B | All six B |

A reader that began with A finished with all six A while a new reader
received all six B. Three interrupted rail requests retried with changed
image bytes at the same path, unrelated timber C and revoked distant
permission. All three refused reuse and kept the earlier pair.

**Removal check.** Replacing just the hatch's close PNG in place gave five
A files and one B. The ordinary pack check passed. Without the selector
each writer must isolate all six files and each reader must pin one
revision. Keep [one writer per local destination](../../../../lib/appearance/delivery.py),
with atomic same-directory replacement and old directories retained for
readers. This test covers process interruption. Power loss, concurrent
writers and automatic removal of old directories are outside the result.

## 14–16 · Rebuild selected placements

The [landing drawing](../../../../examples/appearance/landing/landing.py)
uses a hand placement `west`, a generator output `row#middle` and an
unselected `plain`. The panels are 2 m squares. Each paired cover is a
solid 1.2 m square, 2.5 m above the face. The drawing uses a vertical
path, a weathered green outer area, a protected inlay and a saved spill.
The colours and the spill are authored choices. Only the cover relationship
comes from the checked scene.

![Five Godot rebuilds. Amber marks the panel changed by each cover edit. Sharing returns from three images to one.](placement.png)

With no selection, moving both covers prepared zero finishes. With no
rebuild, the last complete result stayed selected. On rebuild, the host
matched full names even when the rows changed order. It used the producer's
own asset option. A fixed producer stayed fixed and held the requested
replacement. The placement checks include a model conversion, instance
scale and clockwise rotation. The finished panels sit 125 mm above the
terrain for the game views. Both covers rise by the same amount.

The [candidate tests](../../../../examples/appearance/landing/test_landing.py)
kept the authoring inputs separate from the proposed build.

| Deliberate fault | Observed hold |
|---|---|
| Sink west 20 mm | Gap changed from 2,500 to 2,520 mm. The oblique ray moved from 600 to 600.8 mm. The closed-edge hit became open. West and the scene stayed out. |
| Old asset, changed bound image or moved cover | West and the combined scene |
| Unrequested move of the ordinary copy | The ordinary copy and the combined scene |
| Missing pairing, missing GLB or stale saved history | The affected model and the combined scene. Other models remained available in a separate checked pack. |
| Two unknown spills, permission for west only | The middle model and the combined scene. West reported the omission. |

**Removal check.** On [four independent plaque requests](../../../../lib/appearance/test_placement.py)
the first model was identical. Comparing only that model produced one
group, losing an interaction identity and a required detail copy.
Keeping every assignment separate took four groups. Full compatibility
gave three. Checking only the edited plaque missed a 10 mm move of its
neighbour. On the landing, equal pixels could not override differences
in geometry, collision, gameplay identity or detail copies.

## 17 · Install and hand off

The candidate was built locally, installed into a fresh directory outside
the checkout, verified with a real worker and tested in a second disposable
installation. The wheel supplied the SDK, libraries, native programs, loader,
three drawings and all eight editable source PNGs. The drawing copies
rebuilt the rail, the 18 edits and the nine replacement requests. The
guide and scripts need no study folders, private art generators or Craft.

- The local `libvia` wheel is `1.0.0a2` for macOS arm64. Its SHA-256 is
  `3ca7228303da1548c8761c45746a993f46ac795223cbc98bac6d9a470d4c5311`.
  The [input fingerprint](vectors.json) distinguishes this development
  build from others with the same version. No release was made.
- Python 3.12.12, NumPy 2.5.5 and optional Pillow 13.0.0 were used.
  A third environment with just NumPy and Pillow read the studio
  handoff. The glTF and its two PNGs matched the installed run byte for byte.
- With Appearance off, the ordinary CLI refused the outside GLB while its
  original texture was missing. Restoring the supplied PNG allowed the
  unchanged model to build, check and load.

The independent material used a 160 × 120 mm face and 100 × 60 mm plate.
Changing the wood image kept the roughness map. Increasing the protected
margin kept the colour map. The check measured the **nearest point of each
glossy cell** to the closed rectangle. Zero glossy cells crossed the minimum.

| Image and margin | Cells | Glossy cells | Closest glossy cell |
|---|---|---:|---:|
| Ash, 3 mm | 160 × 120 | 11,876 | 3.162 mm |
| Walnut, 3 mm | 160 × 120 | 11,876 | 3.162 mm |
| Walnut, 7 mm | 160 × 120 | 10,452 | 7.071 mm |
| Walnut, 3 mm | 320 × 240 | 48,172 | 3.162 mm |

These are minimum margins with registered nearest samples. An exact
boundary, other filtering or a different material needs its own check.
The [human-directed trial](../18/README.md) repeated the edits with and
without Appearance, including undo.

## 19 · Inspect Godot

![The supplied Kenney asset, walnut rail, ash rail and studio material at close and play sizes in Godot.](delivery.png)

Godot 4.7.2 Compatibility on Apple M4 Pro rendered 13 checked builds
at 1,200 × 540 using the installed Via loader. The [viewer](inspect.gd)
uses orthographic views, fixed lighting and a neutral floor on the
otherwise unpainted terrain. The panels retain their slate ground. The
top views look from below the covers with cast shadows off so baked
exposure remains visible. The [boards](boards.gd) label the actual frames.

The [independent reader](check.py) followed each glTF primitive's material,
texture and image references. Every loaded RGB map matched, including
the plaque's packed roughness and metalness. The unselected panel changed
**zero screen pixels**. Against the starting view, the two offsets changed
23,962 pixels on the west panel and 23,678 on the middle panel. Switching
off only the saved spill changed 1,372 pixels in the middle at one source
world ID. Restoring the spill, cover positions and rail recovered matching
frames on this device.

| Loaded drawing | Model and image bytes on disk | Placed triangles | Unique maps | Decoded image bytes |
|---|---:|---:|---:|---:|
| Supplied building | 12,801 | 44 | 1 | 786,432 |
| Walnut pair | 217,418 | 12 | 4 | 665,280 |
| Ash pair | 202,750 | 12 | 4 | 665,280 |
| Studio plaque | 83,020 | 12 | 2 | 460,800 |
| Shared landing | 275,164 | 60 | 1 | 786,432 |
| West moved | 536,956 | 60 | 2 | 1,572,864 |
| Both moved | 799,032 | 60 | 3 | 2,359,296 |
| Middle moved | 537,240 | 60 | 2 | 1,572,864 |
| Restored | 275,164 | 60 | 1 | 786,432 |

Disk counts include the two rail detail files and all referenced images.
The loader drew the first model at both distances. No automatic detail
switch was exercised. Placed triangles include both covers and exclude
terrain. Image bytes are the reported level-zero data without mipmaps.
GPU residency, frame cost and other platforms were not measured. At play
size the small nick and plaque border are difficult to distinguish.
Filtering and lighting can change their appearance. Pixel equality here
is a local observation, with no cross-renderer guarantee.

## 20 · Keep the checks

The [installed runner](../../../../tools/check_appearance.py) recorded
**70/70** named vectors in **120 tests** with zero skips in this build.
The [optimized writer](../18/performance.md) added six tests. The
[final run](readiness.json) covered the same 70 vectors in 126 tests.
The [four CLI cases](../../../../spec/cases/appearance/) also passed. The runner records
the input digests and passing tests for every vector. The regular
[wheel smoke test](../../../../tools/dist/smoke_wheel.py) runs it after
checking the base installation. [Wheel CI](../../../../.github/workflows/release.yml)
includes changes to the drawings, vectors and runner. No remote job ran here.

The [user guide](../../../../examples/appearance/USAGE.md) covers the
maintained examples. The [SDK guide](../../../sdk-workflow.md#select-a-complete-delivery)
explains the offline boundary. Via's drawings and [source artwork](../../../../examples/appearance/rail/ASSETS.md)
are MIT licensed. The optional [Kenney Modular Buildings 2.1](https://kenney.nl/assets/modular-buildings)
control is CC0 and obtained separately. Its model and colour map stay out
of the wheel and Git. See [credits](../../../../ASSETS.md#appearance).
The supported examples use named ingredients, declared history and
bounded geometry. Arbitrary material graphs, geometry inferred from
unrelated names, live weather and rendering remain outside R87.

## Reproduce

Build and [verify a local wheel](../../../distribution.md#local-wheel-development).
Run with its installed Python and Pillow, starting in the checkout root.
The test harness takes assertions and vectors from the checkout. The
authoring programs and game loader come from the installation. For the
outside control, supply the existing Kenney folder described in
[optional models](../../../../ASSETS.md#optional-models). Omit `--kenney`
to run only the Via drawings. Read the installed `landing/steps/row.py`
before granting the example permission to execute it.

```sh
proof="$PWD/docs/reports/appearance/19"
out=$(mktemp -d)
python -IB tools/check_appearance.py --report "$out/vectors.json"
python -IB "$proof/prepare.py" "$out/game" --trust-row --kenney "$PWD/examples/borrowed/packs/kenney"
godot --path "$out/game/viewer" --audio-driver Dummy --rendering-method gl_compatibility --script inspect.gd -- "$out/game"
python -IB "$proof/check.py" "$out/game" --out "$out/measurements.json"
godot --path "$out/game/viewer" --audio-driver Dummy --rendering-method gl_compatibility --script boards.gd -- "$out/game"
```

The two Godot runs need a display. Keep their window uncovered, since macOS stops drawing
a hidden one and the run then waits without a message. Both close when done. Images appear in
`$out/game/screens`. Keep the whole selected revision together when
copying a build. Use the [trial sheet](../../../../examples/appearance/TRIAL.md)
for human observations separately.
