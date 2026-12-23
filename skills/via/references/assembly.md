# Review the delivered assembly

Write down the required path, patch or sightline independently of the parts
found. Otherwise deleting a landing could also delete the check. Bind the
capture to the checked build, selected variant, asset revisions, transforms
and detail state. Compare expected IDs with captured IDs. Distinguish an
observed missing part from a missing capture. A stale ID table can have the
right count. Carry origin and geometry together through batching.

## Check a path

Use `via.library("review.geometry")`. Supply final visual and collider
triangles separately in integer world millimetres, east, north, up. Convert
Godot world metres (X, Y, Z) to (X, −Z, Y) before scaling. Include projecting
parts without colliders. Run this block with `python -IB` on 1.0.0a3.

```python
import via

g = via.library("review.geometry")
path = [(0, 0, 0), (3000, 0, 0)]
body = g.Envelope(half_width_mm=350, height_mm=1900, head_mm=1500, tolerance_mm=2)
a, b, c, d = (0, -500, 0), (3000, -500, 0), (3000, 500, 0), (0, 500, 0)
floor = g.Support("deck", ((a, b, c), (a, c, d)))

def inspect_sign(z):
    face = ((1400, -180, z), (1700, 0, z), (1400, 180, z))
    sign = g.Part("stall/sign", (face,))
    return g.clearance(path, body, [sign], [floor])

hit = inspect_sign(1690)
assert (hit.part, hit.reason, hit.deficit_mm) == ("stall/sign", "headroom", 210)
assert inspect_sign(1990) is None
assert inspect_sign(1690) == hit
print(hit)
```

`clearance` returns the first obstruction or centre-line support gap.
Width widens the obstacle test only. Check supports alone with an empty
obstacle list. For a reserved space use `conflicts` with named support,
entry and excluded categories. For ground bearing use
`via.library("land.contact").audit_contact` with a batched height reader
and declared probe zones in mm. Point samples cannot prove full coverage.
`sightlines` tests rays to chosen samples. Verify movement with the actual
controller and inspect lighting and occlusion in the target renderer.

## Check a competing finish

Use integer **micrometres** for `review.surfaces`. Include faces within the
same draw. Keep stable instance, member and authored surface IDs, with unique
triangle refs for this capture. Test the current placement after each edit.

```python
import via

s = via.library("review.surfaces")
tri = ((0, 0, 0), (180000, 0, 0), (0, 90000, 0))
base = s.Face("stall/board", "front/0", tri, batch="paint")
def compare(dx, dz):
    face = tuple((x + dx, y, z + dz) for x, y, z in tri)
    patch = s.Face("stall/inlay", "front/0", face, batch="paint")
    return list(s.overlaps([base, patch], near_um=300))

exact, = compare(60000, 0)
near, = compare(60000, 250)
assert (exact.reason, exact.area_mm2) == ("coplanar", 3600)
assert (near.reason, near.separation_um) == ("near_parallel", 250)
assert not compare(180000, 0)  # contact at a single vertex
print(exact.first, exact.second, exact.patch_um)
```

The test requires parallel triangles and positive projected area. Retain
native precision. Supply known normal-distance loss as `uncertainty_um` per
face and preserve unresolved results. Rounding can destroy parallelism.
When both faces share one proven rigid transform, also check their common
frame before rounding. Keep relative placement for distinct transforms.
Increasing `near_um` cannot recover a changed normal.

Separate overlap, physical contact, draw compatibility and sample exposure.
An empty result, opposed winding or one hidden sample cannot settle flicker.
Review motion in the renderer. For a permanent opaque rectangular overlay
with explicit ownership, use `via.library("masonry.boundary").partition`
with local `Panel` bounds in µm. Preserve openings and independently visible
states. Never infer which face to remove from draw order.
