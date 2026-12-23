# Craft · Offline construction

**Ratified · 18 December 2026 · In the `libvia` wheel since 1.0.0a3.**
[R86](../docs/doctrine.md#the-second-edit-in-craft) applies the second edit to a
standalone object. This chapter covers the Python host API in `via.craft` and the
reference drawings carried by the platform wheel. It introduces no world key,
worker, pack field or runtime dependency for a supplied model. The construction
operations come from Via's [own drawings](../examples/craft/CONSTRUCTION.md#why-here).

## 1. One drawing

Start with a ruled panel, in millimetres. Lengthen the arm from 30 to 42.
The grip moves 12 mm without changing local shape. The arm keeps its origin.
This example needs only the wheel and its declared dependencies.

```python
from pathlib import Path
from via import craft

def draw(reach):
    def panel(name, width):
        rows = [[(0, y, 0), (width, y, 0)] for y in (0, 6)]
        return craft.grid(name, "plain", rows, row_first=False)

    grip = panel("grip", 4).translated((reach, 0, 0))
    return craft.encode([panel("arm", reach), grip], {"tip": grip.at})

base, longer = draw(30), draw(42)
delta = craft.compare(base[1], longer[1])
assert delta["parts"]["grip"] == {"moved_mm": [12, 0, 0]}
assert delta["parts"]["arm"]["reshaped"]
assert draw(30) == base
craft.write_pack(Path("build/panel"), "panel", {"close": longer})
```

Use `via pack check build/panel/pack.toml` to check the ordinary pack.
`via pack list build/panel/pack.toml` shows four triangles. The default pack
axes place `tip` at −0.042 m right. The drawing still measures +42 mm on X.
The [mill](../examples/craft/README.md#make-one) adds holes, a turned grip,
three authored detail levels, bearing tests and a reversible replacement.

## 2. Parts and frames

The supported names below are imported from `via.craft`. Work in a single
right-handed drawing frame, Y up and +Z forward. Convert any other drawing
units to mm before export. Keep names unique and stable across revisions.
Triangle numbers, mesh indices and finish groups belong to one build.

* `Part(name, finish, points, normals, uv, faces, at, rotation=None)` takes
  local NumPy arrays of XYZ points, matching normals and UV pairs, local
  zero-based triangle triples and a translation. Use finite inputs and
  nonempty names. `part.translated(xyz)` returns a new pose.
* `Frame(rotation=None, at=(0, 0, 0))` accepts a proper orthonormal rotation
  in row order (absolute tolerance 1e-12). `Frame.turn(axis, degrees, at)`
  turns about x, y or z. `point(xyz)` maps a point into the parent.
  `carry(parts)` yields parts with the composed pose. Apply the child first.
  Draw scale and reflection explicitly in the mesh. Never recover a frame
  by fitting triangles.
* `rect(x, y, w, h, fillet=0)` returns a centred XY contour.
  `roundpath(pts, d, n=5)` cuts back each corner of a closed polygon by
  at most `d` along each adjacent edge and samples a quadratic in `n` steps.
  Give distinct successive vertices, omit the repeated endpoint and use
  positive distances and step counts.
* `grid` takes rectangular point rows and an explicit `row_first` winding.
  Its UVs run from 0 along each row and from the first row to the last. The
  first row meets the top edge of an image. List a painted face top row first.
  `spar` sweeps an open path. Supply `start` to carry a seam direction through
  a bend. A missing tangent or collapsed guide is an error. The drawing
  controls self-intersection, backside treatment and end conditions.
* `plate` cuts and bevels simple contours and holes, `turn`
  revolves (axial station, radius) pairs, and `disk` and `pipe` use the same
  revolution. Keep offsets clear of other edges. The [shape functions](../sdk/python/via/craft/shapes.py)
  give the argument order, axes and sampling choices. The caller chooses
  tessellation separately for each copy.

## 3. Static export and comparison

`encode(parts, mounts, level="close", *, material=None, image=None)` returns
a GLB byte string and a JSON-compatible construction record. The names in
`mounts` identify XYZ points in the drawing frame. Write them as empty nodes
with the `mount_` prefix. Use [Via IDs](vocabulary.md) for mounts and
assets. Mounts cannot be named `start`, `end` or `ground` (assets §2).
Bake rigid poses into positions and normals once.
Group by finish and sort members by name. Reject empty geometry, bad indices,
non-finite attributes and lost or reversed faces at float32 metre precision.

A finish name alone uses the glTF default surface. Optionally supply a function
`material(name, level, texture)` returning a glTF material dictionary. For a
PNG texture reference use `texture(key)` and supply `image(key)` returning the
PNG bytes. The maker supplies valid glTF values, images, UVs and any choices
per level. Take one snapshot per finish per copy. Compare standard glTF
texture bindings by image contents independently of texture slot order.
Omit empty image and texture arrays. This is a binding for existing artwork. No material
recipe, generation or appearance history is required. The writer sets no
sampler, so glTF repeats every texture. Give a picture that stops at the edge of
a face [a margin](../docs/sdk-workflow.md#put-the-paint-on-a-craft-part).

`write_pack(folder, asset, copies)` takes one simple asset id and a mapping
from `close` and any of `play`, `far` to encoded pairs. Validate every pair
and level before writing. Bind only those copies in that order with the
origin pivot. The maker owns the differences between levels. Use a fresh
folder for each build. Old files do not become detail levels by discovery.
Write the TOML and JSON as UTF-8 with LF line endings on every system.
This operation gives no crash recovery guarantee. To switch a finished group at
once, stage it with [`appearance.delivery`](../docs/sdk-workflow.md#select-a-complete-delivery)
or a host of your own.

`verify(model, record)` checks the pair in memory and returns the glTF
document and binary payload offset. `load(folder, level="close")` checks
the GLB and JSON together and returns the verified record. The record
names the GLB by SHA-256 and the model binds the record contents excluding
that hash. Reject a stale record even when geometry is unchanged.
`geometry(model, record)` checks the pair and yields owner names and their
placed triangles in mm. These readers accept the writer's own static copies.
The sidecar is unnecessary for [ordinary pack consumption](assets.md).

`compare(before, after, *, protected=())` takes two same-level records.
Return changes under `parts` and `mounts`. A rename removes and adds an owner.
Distinguish movement, rotation, local shape, shading and finish changes. A
missing or changed protected name is an error. Restore by rebuilding from
the same source and tool versions. The [comparison guide](../examples/craft/CONSTRUCTION.md#try-the-comparison)
gives the flags, axes and a negative control. Keep these part changes
separate from a world's placement changes and accepted pack facts.

## 4. Optional inspection

Start with `faces = dict(craft.geometry(model, record))`. Each entry has
shape (triangles, 3, 3). For an integer-mm query use
`integer_mm(name, triangles)` to round to nearest, ties to even. It
rejects coordinates outside the supported range and triangles that
collapse. Keep floating-point samples for a submillimetre joint.

Use `tree(triangles)` to index one part. Pass two such trees to
`probe(first, second, start, end)` with the segment running from first
towards second. The result gives `first` and `second` hit points and a signed
`gap` in mm, or `None` on a miss. Positive means separation, negative means
insertion. Use `Joints(faces, level).require_gap(first, second, start, end,
target=..., tolerance=..., remedy=...)` with part names to require the
inclusive interval target ± tolerance. Reject a miss as unknown. Report
the named remedy on failure. `crossings(faces, level, pairs=..., poses=...)`
checks the requested moving and fixed pairs in absolute pose order. A clear
sample cannot prove continuous motion or containment. See the [joint](../examples/craft/CONSTRUCTION.md#sections-and-joint-checks)
and [access controls](../examples/craft/CONSTRUCTION.md#ordered-access-and-export-checks).

On the installed Python host, `surface_report(folder, level="close", limit=5)`
uses [surface review](static-review.md#4-competing-draw-faces) on verified copies.
Limit retained owner groups per direction, never the totals. Report rounding
uncertainty and refuse collapsed or reversed triangles. The maker decides
whether a joint should exist. Only the host can establish visibility.

### A stop on a plate

Save this as `stop.py` and run `python -m via.craft stop.py` with the installed wheel. A thicker plate carries its stop and seat together. Both parts
share a finish. Their triangles still have separate owners after export.

```python
from via import craft

def draw(depth, offset=0):
    plate = craft.plate("plate", "plain", craft.rect(0, 0, 40, 18, 2), 0, depth)
    stop = craft.plate("stop", "plain", craft.rect(0, 0, 8, 8), 0, 2)
    seat = craft.Frame(at=(0, 0, depth))
    parts = [plate, *seat.carry([stop.translated((0, 0, offset))])]
    copy = craft.encode(parts, {"seat": seat.at})
    faces = dict(craft.geometry(*copy))
    craft.Joints(faces, "close").require_gap(
        "plate", "stop", (0, 0, depth - 1), (0, 0, depth + 1),
        target=0, tolerance=0.01, remedy="Seat the stop on the plate."
    )
    return copy

a, b = draw(4), draw(6)
assert craft.compare(a[1], b[1])["parts"]["stop"] == {"moved_mm": [0, 0, 2]}
assert draw(4) == a
craft.write_pack("build/stop", "stop", {"close": b})
```

Check `build/stop/pack.toml` with `via pack check`. In a separate run
change `draw(6)` to `draw(6, 0.5)`. The seat stays fixed. The stop loses
contact. Expect a +0.50 mm gap and the supplied remedy before any write.
The centre sample alone cannot establish bearing over the whole plate.

## 5. Delivery and cases

The platform wheel includes `via.craft` and carries editable examples under
`via.runtime_path() / "examples/craft"`. [Copy them](../examples/craft/USAGE.md)
before editing. The included drawings retain their own finishes and checks.
Run a trusted drawing with
`python -m via.craft drawing.py output`. Use the calling Python interpreter,
NumPy and the wheel's own geometry executable. The drawing receives its
path followed by `--` and its arguments. Neither the drawing step nor
the installed tests require Blender. Importing `via` alone must not load Craft.
No additional requirements apply to the portable compiler or installed workers.
The compiler leaves `via.craft` out of [the SDK it hands to a step](protocol.md#81-where-viasdk-comes-from-m1).
A step cannot import it. An edit to Craft reruns no step of any world.

[SDK cases](../sdk/python/tests/test_craft.py) exercise the panel, stale pairs,
invalid inputs, protected members and supplied finishes. [Gallery cases](../examples/craft/test_gallery.py)
and the other drawing suites exercise all 24 drawings. The installed smoke
test must use the actual wheel outside the source tree. An example copy
without a usable SDK must explain how to select one. The public module
must work without any example palette, example module or world.
These host tests belong to the SDK suite. [Binary conformance](conformance.md#1-what-a-case-is)
continues to test the ordinary pack reader independently.

## 6. Offline geometry

The same Rust program serves the installed Python host and a WASI command.
It takes geometry in one local frame. No pack, world, project file or engine
state crosses this boundary. Removing this program used to leave even the
two-part stop dependent on a separate modelling application. Changing the
launcher alone still left every gallery drawing unable to regenerate.

* For a cap, give XY stations in mm and closed contours by zero-based
  index, without repeating the first point. Use constrained Delaunay
  triangulation ([Spade](https://crates.io/crates/spade)). Keep the original
  station indices, including free interior samples. Return counterclockwise
  triangles of the convex hull and the sorted contour indices covering each
  interior. With no contours all owners are empty. Reject duplicate or
  ambiguous stations and conflicting cuts. For a plate retain only triangles
  covered by the outside alone. A hole must be inside, clear of all others.
  The drawing may explicitly request splitting for overlapping strokes.
  This permits new intersections and coincident stations. Keep each covered
  triangle once. Each split cell must have a representable interior.
  Choose a pen precision that separates distinct stations. The drawing
  chooses ownership, for example an inlay. The reference drawings call
  `craft.shapes.triangulate(points, loops, split=False)` for these
  lower-level cuts. It returns points, faces and owner lists. Reject
  invalid station indices before transmitting them. A bad cut must leave
  existing triangle indices and subsequent valid cuts usable.
* For a triangle index, supply a nonempty list of nondegenerate XYZ
  triangles. Use finite local coordinates (absolute component at most
  10^30 mm). `ray_cast(origin, direction, distance)` considers both sides
  on a closed segment, ignoring parallel faces. Omit distance for an
  unbounded ray. `find_nearest(point)` includes edges and vertices. Both
  return the point, winding unit normal, input triangle index and distance
  in mm. Resolve equal computed distances by lower input index. A miss
  gives four absent values. The boolean `overlap(other)` asks whether
  noncoplanar triangles share a positive-length segment. Point contact,
  coplanar patches and complete containment need separate tests. Use
  [surface review](static-review.md) for competing faces. These are
  double-precision samples. Near degeneracies and precision already lost
  in an export cannot establish clearance.
* For example, a ray from (1, 1, 2) along negative Z at the triangle
  [(0, 0, 0), (4, 0, 0), (0, 4, 0)] hits (1, 1, 0) at distance 2.
  A limit of 1 misses. A plate 0.57 mm across must retain both edges.
  A whole-millimetre world lattice would lose them.

The [geometry cases](../tools/craft_parity.py) drive both programs using
the same session. This internal transport travels with its SDK version.
Each request starts with a UTF-8 JSON line of at most 16 MiB. An index header gives the triangle
count and immediately precedes nine little-endian binary64 coordinates per
triangle. A reply line contains either `ok` with the result or `error`
with a diagnosis. Handles belong to one session and expire on removal or
end of input. A transport failure must stop a drawing. No implicit fallback
may turn missing evidence into a successful check. An interrupted query ends
its session as well, so that its late reply can never answer the next one.
Refuse every index from an ended session. New work starts a new program. Compare responses
byte for byte between native and WASI. This covers geometry, independent
of the Python host, world compiler and renderer.

To check the geometry command from source, use the pinned Rust toolchain,
Python 3.11+ and Node with WASI Preview 1 (tested with Node 24).

```sh
rustup target add wasm32-wasip1
cargo build --locked --release -p via-craft
cargo build --locked --release -p via-craft --target wasm32-wasip1
python3 tools/craft_parity.py target/release/via-craft target/wasm32-wasip1/release/via-craft.wasm
```

Only the native program ships in the platform wheel. This comparison does
not execute Python in a browser. When migrating a drawing, rebuild all
copies and compare edits and restorations within that build. Triangulation,
triangle references, shading and file hashes can differ from earlier tools.
The result of `overlap` is a boolean. Use point coordinates and distances
directly and avoid depending on a particular vector class.
