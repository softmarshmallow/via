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
| Measure a surface | [`via.library("appearance.measure")`](#measure-a-surface) in a development wheel. | Original coordinates and boundary distance in mm, or the weighted fraction of open paths. A `GeometryError` gives an outcome and reason. |
| Send data to an artist | [`via.library("appearance.transfer")`](#hand-off-data-to-a-material-artist) in a development wheel. | Registered 16-bit PNGs, the same codes in CSV, optional direct probes and instructions for an independent material. |
| Paint a wooden face | [`via.library("appearance.painted_wood")`](#paint-a-wooden-face) in a development wheel. | Select wood, primer or paint with saved masks and bind a cut image separately. |
| Check an uncertain edit | [`via.library("appearance.recovery")`](#review-an-uncertain-replacement) in a development wheel. | Hold a missing mark and its dependants while unrelated work finishes. |
| Switch a finished group | [`via.library("appearance.delivery")`](#select-a-complete-delivery) in a development wheel. | One checked directory per revision. `Held` names the reason and keeps the earlier selection. |
| Rebuild chosen placements | [`via.library("appearance.placement")`](#rebuild-selected-finishes) in a development wheel. | Points in world mm, copies grouped by compatible delivery and differences by full instance name. |
| Draw a standalone object | [`from via import craft`](../spec/craft.md) in a development wheel. | Named parts in mm. A GLB, a record to compare by part and an ordinary pack. Follow [the recipe](#put-the-paint-on-a-craft-part) to paint one. |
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
   host. The reviewed IDs are listed in the [SDK](../sdk/python/via/__init__.py). A project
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

## Measure a surface

Use a [development wheel](distribution.md#local-wheel-development) built
with `appearance.measure`. The published 1.0.0a2 wheel predates this module.
Each call stands alone. No world, compiler process, Craft drawing or Via
finish is required. The program below works from an empty directory.

Two pieces of a rail touch at X = 100 mm. To find the right grain sample,
the artist identifies which piece owns the point. Each pair of origins
gives that piece's X position in the original timber and in the assembly.

```python
from hashlib import sha256
import json
import via

m = via.library("appearance.measure")

def revision(inputs):
    return sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()

origins = {"left": (0, 0), "right": (103, 100)}
for piece, (stock_x, assembly_x) in origins.items():
    face = m.Surface(source="rail", revision=revision(origins),
                     domain=piece, frame="assembly")
    sample = face.original_coordinates(
        (100, 2, 0), blank_frame="timber",
        piece_to_blank=m.RigidFrame(origin_mm=(stock_x, 0, 0)),
        piece_to_world=m.RigidFrame(origin_mm=(assembly_x, 0, 0)))
    print(piece, sample.blank_mm[0], sample.unit)
# left 100 mm
# right 103 mm
```

Here the XYZ axes agree. For a turn, pass the rows of a right-handed
rotation as `rotation=` to `RigidFrame`. Use `.inverse()` for a correspondence
supplied backwards. Omit `piece_to_world` when the input point is already
in piece space. Convert metre XYZ values once with `m.metres_to_mm(xyz)`.
The three output coordinates are fractions, preserving submillimetre cuts.

The next two calls use a different source. A studio can feed either
result to its own material. Run this with the imports and `revision`
function above. The panel's front is XY and +Z points towards the covers.

```python
panel = {"half_mm": (50, 30), "cover_xy": (2, 0), "cover_half_mm": (22, 60),
         "height_mm": 500, "paths": [(-48, 0, 500), (-24, 0, 500), (0, 0, 500)],
         "weights": [1, 2, 1]}
face = m.Surface(source="panel", revision=revision(panel),
                 domain="front", frame="panel XY")
edge = face.boundary_distance((53, 34), m.Rectangle((0, 0), panel["half_mm"]))
print(edge.distance_mm, edge.side)  # 5.0 outside

roof = m.Cover(m.Rectangle(panel["cover_xy"], panel["cover_half_mm"]), panel["height_mm"])
view = face.directional_visibility((26, 0), panel["paths"], panel["weights"], covers=[roof])
print(view.blocked, view.open_fraction)  # (False, True, False) 0.5
```

Supply a stable source name, an immutable revision covering the actual
inputs, the selected domain and the input frame. The examples hash the
variable inputs of each drawing. In production include the relevant
geometry, frame definitions and choices in the revision. Via checks for
nonempty labels. It cannot verify a caller's revision against unseen files.

Each result retains `.surface` with those four fields and reports
`.quantity`, `.answer_frame`, `.unit`, `.max_error` and `.assumptions`.
[Direct tolerances](../spec/appearance.md#41-point-queries) apply to
the numeric results. Side and path membership are exact decisions.

| Method | Answer and maximum absolute error | Domain |
|---|---|---|
| `original_coordinates` | `blank_mm`, 0.001 mm per component | XYZ on one identified rigid piece, mapped to the named blank |
| `directional_visibility` | `open_fraction` in [0, 1], 0.000001, and ordered `blocked` flags | XY, positive Z directions, nonnegative weights with positive sum, parallel filled rectangular covers including their edges |
| `boundary_distance` | `distance_mm`, 0.001 mm, and `side` of `inside`, `on` or `outside` | XY on the rectangle's plane, measured to its four finite sides including corners |

Catch `m.GeometryError` around both input construction and the query.
Inspect `.outcome` (`invalid` or `unresolved`) and `.reason` before choosing
a remedy. For example, `piece_to_blank=None` reports `ambiguous_piece`.
Omitting covers reports `missing_covers`. Pass `covers=[]` only when the
receiver is known to be open. The calculation supplies no value on failure.
The material author decides how a given exposure affects the finish.

## Hand off data to a material artist

The studio can use the files with ordinary material nodes. The authoring
host needs a [development wheel](distribution.md#local-wheel-development)
with both Appearance modules. Run the following in an empty directory.
The drawing contains one cover above a plate. Only the studio chooses a
finish or decides whether to change gloss with exposure.

```python
from hashlib import sha256
import json
import via

m = via.library("appearance.measure")
t = via.library("appearance.transfer")
design = {"plate": (50, 30), "roof": ((2, 0), (22, 60), 500),
          "directions": [(-48, 0, 500), (-24, 0, 500), (0, 0, 500)],
          "weights": [1, 2, 1]}
face = m.Surface(source="panel", domain="front", frame="panel XY",
                 revision=sha256(json.dumps(design, sort_keys=True).encode()).hexdigest())
centre, half, height = design["roof"]
paths = t.Paths(design["directions"], design["weights"],
                [m.Cover(m.Rectangle(centre, half), height)])
grid = t.Grid((-80, -60), (160, 120), (320, 240))
t.write("panel-data", face, grid, boundary=m.Rectangle((0, 0), design["plate"]),
        distance_range_mm=(-40, 60), margin_mm=3, visibility=paths,
        probes_mm=[(52.11, 32.11), (24, 42.125)])
print(t.margin_threshold("panel-data", 3))  # 3.354553390593274
```

Use a new destination for each export. Leave out `visibility` or the
boundary arguments to take only the other quantity. For original material
coordinates, pass `coordinates={"end-a": t.Section(blank_frame, piece_to_blank, ranges_mm)}`.
Each section maps XYZ at (grid X, grid Y, 0) into its named blank.
Declare one range per output axis. See the [two-section drawing](reports/appearance/08/produce.py).
The writer holds an exact-boundary request (`exact=True`) and rejects
out-of-range values. It leaves no partially written destination.

### In the material editor

1. Open the folder's `README.txt`. Map the lower left of the stated face
   to UV (0,0), upper right to (1,1). Keep all images at their given size.
   Set the textures to **Non-Color** and **Closest** in Blender. Use the
   declared domain only. The PNG is top first and Blender handles the rows.
2. Use **Red** for visibility and distance. A normalized visibility of 0.5
   means half of the weighted paths are open. For this panel multiply the
   distance texture by 100 and add −40 to get mm. Negative is inside.
   For a section use all three channels and their individual ranges.
3. To leave **at least 3 mm** untouched, use **Greater Than** on the
   decoded distance with the cutoff in that folder. Here it is **3.36**.
   Multiply the result by visibility to drive a studio effect. At 160 × 120
   the same face needs **3.71**. Change the cutoff when swapping resolutions.
   The [independent Blender check](reports/appearance/08/README.md) measures
   how much extra area this protects.

For a different minimum, `t.margin_threshold(folder, margin_mm)` checks
the registration, decoding and distance image bytes, then returns the
strict cutoff. Round up if the material editor accepts fewer decimals.
The check assumes nearest, unmodified data. Pass `filtering` and
`colour_space` if the recipient changed them. Other settings invalidate
this bound. Recheck a replacement image with its own registration.

### Comparing probes and samples

`handoff.json` identifies the source revision, surface, axes, ranges,
image hashes, centre error limits and direct answers at requested points.
`samples.csv` stores the actual unsigned image codes, one row per cell,
indexed from the lower left. Decode with
`lo + code * (hi - lo) / 65535`. Use `grid.ij(xy)`, `grid.centre_mm(i, j)`
and `grid.file_row(j)` for the [grid and tie rules](../spec/appearance.md#42-sampled-transfer).
The errors assume the declared registration and double-precision decoding.
Check the final material's decoded values against the same centre references.

`t.sampled_matches(reference, decoded, centre_error)` compares a sampled
number. `t.direct_matches(answer, value, side=...)` uses the tighter direct
limit and requires the matching side for distance. Compare discrete path
decisions separately. Use geometry for an **exact** boundary. A single
cell can contain points both inside and outside the requested margin.

## Paint a wooden face

The [standalone rail](../examples/appearance/rail/README.md) reads editable
PNGs and delivers a glTF. The library itself accepts bytes. Here is the
smallest colour collision in the [approved vectors](../spec/vectors/appearance/rail.toml).
The paint and timber start at the same teal.

```python
from dataclasses import replace
from hashlib import sha256
import via

m = via.library("appearance.measure")
p = via.library("appearance.painted_wood")
stock = b"sample A, front XY, 1 x 0.25 mm"
face = m.Surface(source="sample A", revision=sha256(stock).hexdigest(),
                 domain="front", frame="blank XY")
grid = p.Grid((0, 0), (1, 0.25), (4, 1))
rail = p.PaintedWood(
    surface=face, grid=grid, wood=p.Image((1, 1), bytes.fromhex("24615C")),
    top="#24615C", undercoat="#E5C996",
    shallow=p.Mask(face, grid, bytes([0, 255, 0, 255])),
    deep=p.Mask(face, grid, bytes([0, 0, 255, 255])),
)
red = replace(rail, top="#973F2D")
assert red.image().rgb.hex() == "973f2de5c99624615c24615c"
assert red.sample((0.875, 0.125)).layer == "wood"
```

`Image((width, height), rgb)` takes packed opaque sRGB8 bytes, top row
first. The wood spans the grid height and repeats horizontally from
the left at one texel per grid cell. Each `Mask` binds binary bytes
(0 or 255) to the specified original face and grid. A mismatch or
unknown registration raises `FinishError` with `outcome`, `reason`
and the affected output in `held`. Keep the original masks to retint
either coat or replace the wood later.

`red.recolour_at(xy, top=colour, label=rectangle, margin_mm=3)` returns
the protection decision and visible sample at a point in mm. The margin
includes the limit and applies only to this top-colour operation.
`image()` flattens the saved recipe. It carries no guarantee about
an exact geometric boundary between samples.

`p.RightEnd(252, (42, 18), image)` binds a separate end. Its
`centre_mm(column, file_row)` gives XYZ in the blank. The lower left
is at (252, 0, −18) mm. See [the drawing](../examples/appearance/rail/rail.py)
for source hashes, both end choices and the full 1,008 × 168 face.

### Keep the original timber through a cut

Use `p.Piece(finish)` on a full face starting at (0, 0). Cuts use X in
the original blank and must land on source column boundaries. The same
`RigidFrame` used in a point query places the piece. The piece retains
its original selections, even when another piece touches it.

This example uses the four-pixel `rail` defined above. Removing one
column leaves two different readings at the joint.

```python
blank = p.Piece(rail)
left, right = blank.saw(0.25, 0.50)
joined = replace(right, placement=m.RigidFrame(origin_mm=(0.25, 0, 0)))
joint = (0.25, 0.125, 0)
assert left.blank_mm(joint)[0] == 0.25
assert joined.blank_mm(joint)[0] == 0.50
assert left.sample(joint).layer == "top"
assert joined.sample(joint).layer == "wood"
assert joined.columns == (2, 4)
assert joined.image().size == (2, 1)
```

`blank.trim(x)` keeps the left portion. Set `right_strip_mm` on the piece
before trimming to follow a known right end. A simple rectangular trim
has a unique successor. Pass the candidate edge names as `successors`
when correspondence needs checking. With active wear an empty or
ambiguous selection raises `FinishError` for `worn_face`. `sample` tests
the exact point against the inclusive strip limit. `image` tests centres.

`rail.retint(colour, protect=mask)` keeps the previous top colour on
one registered selection. The maker supplies any historical selection.
The [rail drawing](../examples/appearance/rail/README.md#wear-and-fitting-history)
keeps it separate from today's fitting. Keep the immutable inputs to
rebuild a previous state. [The 3 mm check](reports/appearance/10/README.md)
compares the exported result with independently cropped images.

### Put the paint on a Craft part

[Craft](../spec/craft.md) draws the shape. Appearance colours it. Either works
without the other, and neither can see a mistake between them. Continue with
`blank` from above. Any PNG encoder will do, here Pillow.

```python
import io
import numpy as np
from PIL import Image
from via import craft

def board(piece, margin=4):
    width = float(piece.stop_mm - piece.start_mm)
    height = float(piece.finish.grid.extent_mm[1])
    rows = [[(0, y, 0), (width, y, 0)] for y in (height, 0)]
    front = craft.grid("front", "painted", rows, row_first=True)

    image = piece.image()
    w, h = image.size
    pixels = np.frombuffer(image.rgb, np.uint8).reshape(h, w, 3)
    pixels = np.pad(pixels, ((margin, margin), (margin, margin), (0, 0)), mode="edge")
    front = replace(front, uv=(front.uv * (w, h) + margin) / (w + 2*margin, h + 2*margin))

    def png(key):
        stream = io.BytesIO()
        Image.fromarray(pixels).save(stream, "PNG")
        return stream.getvalue()

    def material(name, level, texture):
        return {"name": name, "pbrMetallicRoughness": {
            "baseColorTexture": texture("front"), "metallicFactor": 0}}

    return craft.encode([front], {}, material=material, image=png)

base = board(blank)
repainted = board(replace(blank, finish=red))
assert craft.compare(base[1], repainted[1])["parts"] == {"front": {"refinished": True}}
assert craft.compare(base[1], board(blank.trim(0.50))[1])["parts"]["front"]["reshaped"]
```

- **List the top row first.** `image()` starts at the top and `grid` puts its
  first row there. A face listed from the bottom exports without an error and
  wears its paint upside down.
- **Repeat the outer pixels.** Craft's textures repeat, so a renderer mixes the
  bottom of the picture into the top edge of the face. On the 252 mm rail in
  Godot a line of bare wood showed along the green top. The margin above gave
  the same pixels as a clamped texture, down to a quarter of the picture's size.
  Use a wider one for a face seen from further away.
- **Place both with one frame.** `m.RigidFrame(frame.rotation, frame.at)` puts
  the finish where a `craft.Frame` puts the part. For a frame without a rotation
  use `m.RigidFrame(origin_mm=frame.at)`.
- **Switch them together.** Let `craft.write_pack` fill a draft folder and give
  its bytes to [`appearance.delivery`](#select-a-complete-delivery).

The [combined tests](../sdk/python/tests/test_craft_appearance.py) check every
pixel of the exported face against `sample`, before and after a cut.

## Review an uncertain replacement

The [replacement drawing](../examples/appearance/rail/replace_rail.py)
uses `via.library("appearance.recovery")` for **one declared relationship
per request**. Its source revision identifies this particular blank,
part, artwork, edit and export settings. A shared name or matching UVs
cannot establish that a mark still belongs on a different blank.

The host first passes `permission=None`. When a maker explicitly allows
one omission, save an `Omission` with the **reviewed** source revision.
Keep that grant fixed when trying a different source. In this example
`request` is the new drawing and `held` is the previous incomplete report.

```python
r = via.library("appearance.recovery")
grant = r.Omission(held["source"], "long_scratch", "missing", "far")
review = r.review(
    source=request.source, part="rail", relationship=request.relationship,
    matches=request.matches, removed=request.removed, permission=grant,
    outputs=("close", "far", "pair", "scene", "badge"),
    affected=("close", "far"), depends={"pair": ("close", "far"), "scene": ("pair",)},
    verify=stage_and_check,
)
```

- Count only declared locations. Zero matches means missing, several
  mean ambiguous. Set `removed=True` with zero matches for a deliberate
  removal. The recipe registers each supplied mask on the chosen face.
- Give direct users in `affected`. Order outputs after prerequisites.
  The host's `stage_and_check(name)` prepares an eligible output with the
  requested edit or permitted omission. Return `True` only after checking
  the result and its bindings. Return `False` for a failed delivery.
  Handle expected export errors there so independent work can finish.
- Select only `review.current`. Inspect `status`, `held`, `omissions` and
  `job`. A permitted distant copy can pass while the job stays incomplete.
  Label any provisional preview, list omitted marks and identify earlier
  work separately. The [example reports](reports/appearance/11/README.md)
  use fresh folders. For replacement use the complete group below.

## Select a complete delivery

Use `via.library("appearance.delivery")` for a local group whose members
must switch together. Keep a plain glTF and its files for a simple export.
For a checked pair, derive the expected model bytes, referenced images and
buffers, pack and dependent scene from the current drawing. Include the
source revision and any exact permission used. The [rail host](../examples/appearance/rail/versions.py)
shows the check against decoded artwork at both sizes.

```python
import via

delivery = via.library("appearance.delivery")

def select_local_copy(destination, revision, requested_files, verify_group, candidate=None):
    return delivery.select(destination, source=revision, files=requested_files,
                           verify=verify_group, candidate=candidate)

def current_pack(destination):
    snapshot = delivery.selected(destination)
    if snapshot is None:
        return None
    return snapshot.source, snapshot.path / "pack.toml"
```

- `files` maps relative POSIX names to bytes. Read the **intended** bytes
  from the current inputs. A staged candidate cannot vouch for itself.
  Recheck permissions and inputs on every retry.
- `verify_group(directory)` checks the actual staged files and returns
  `True` only for the requested bindings and a valid pack or build.
  On a mismatch `delivery.Held` identifies the reason and, when known,
  the member. Report any earlier revision separately from the new request.
- Read the selector once per use. Resolve every relative file from that
  directory. Keep its contents intact. Use one writer on a filesystem
  with atomic replacement. The caller owns retention of previous revisions.
  [Interrupted runs](reports/appearance/19/README.md#1213--replace-the-whole-group)
  cover process termination before and after the switch.

## Rebuild selected finishes

Use `via.library("appearance.placement")` in an offline drawing. See
[the landing](../examples/appearance/landing/landing.py) for a complete
source build, check, assignment, separate candidate build and readback.
Start with a checked model and its own instance row.

```python
import via

placement = via.library("appearance.placement")
pose = placement.Pose(xy_mm=(8000, 6000), z_m=1.25, face_mdeg=90000, scale=3)
to_asset = (-2, 0, 0, 0, 0, 0, 2, 0, 0, 2, 0, 0)
point = placement.asset_mm((0.1, 0.2, 0.3), to_asset)
assert pose.world_mm(point) == (9800, 6600, 2450)
```

Use the asset's checked `to_asset` for model points in metres. The instance
height already includes sink. The clockwise facing uses millidegrees. For
a primitive already in its asset frame, provide its point in millimetres
directly to `world_mm`.

1. Select a hand placement or a configurable producer by full name. Keep
   the correspondence, history and permissions with each placement.
   Without a requested rebuild leave the last delivery untouched.
2. Supply `share` with a mapping from each full name to a preferred asset
   ID and a `Binding`. Put ordinary copies first. Include every self-contained
   model in detail order, gameplay identity, collision and any other facts
   needed for compatibility. Model filenames alone cannot identify images.
3. Stage the proposed assignments through the same authorised inputs.
   Build and check the ordinary scene. Compare maps of `Instance` values
   using `differences(intended, actual)`, including unselected neighbours.
   Include the asset, pose, tint, asset facts and ordered content digests.
4. Recheck the receiver, paired cover, history and all other inputs against
   that result. [A 20 mm shift](reports/appearance/19/README.md#1416--rebuild-selected-placements)
   changed which side of a cover edge the ray hit. Hold the affected
   outputs and the scene. Continue independent work. Never rewrite build rows.

Copy the [editable examples](../examples/appearance/USAGE.md) from the
development wheel. No new world field, runtime shader or per-frame
preparation is needed.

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
