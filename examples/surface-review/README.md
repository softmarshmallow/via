# Trace a surface conflict to a hatch

A host example for [static review](../../spec/static-review.md#6-tracing-a-finding-across-builds).
All geometry and dimensions are original to this example. It uses two public
libraries in `libvia==1.0.0a2`. No world build, renderer or
additional package is needed.

For a different question, [the slipway and screen](SLIPWAY.md) compare
what an owner needs with what the triangles cover. Try a hidden slot,
a changed use and a turn that loses exact contact.

## Run

Start at the checkout root. To test a [development wheel](../../docs/distribution.md#local-wheel-development),
set `WHEEL` to its full path.
With cached dependencies one can set `UV_OFFLINE=1`.

```sh
work=$(mktemp -d)
uv venv --python 3.12 "$work/env"
uv pip install --python "$work/env/bin/python" "${WHEEL:-libvia==1.0.0a2}"
cp examples/surface-review/*.py "$work/"
cd "$work"
env/bin/python -IB study.py
env/bin/python -IB -m unittest discover -v -s .
env/bin/python -IB workload.py
```

On Windows use the corresponding `Scripts/python.exe`. The scripts also
work in place with a suitable installed interpreter. The last command
runs the bounded [cost exercise](#cost-exercise) separately from the tests.

## Start at the finding

In [study.py](study.py), three hatches share one 240 × 120 mm front.
A 100 × 60 mm plate is active only on the middle hatch.
The plate and the uncut front initially have the same plane.

| State | Triangle pairs | Leaf triangle numbers | Plate triangle numbers |
|---|---:|---|---|
| Original | 3 | 0, 1 | 4, 5 |
| Split the leaf at 90 mm | 4 | 2, 3 | 6, 7 |
| Fit the declared inset | 0 | — | — |
| Undo the fit | 4 | 2, 3 | 6, 7 |
| Restore the original | 3 | 0, 1 | 4, 5 |

The two owners in every report are `(middle, leaf, front)` and
`(middle, plate, front)`. The internally disjoint pieces on each side
make it safe to sum the pair areas here. The overlap measures 6000 mm².
In general these are pairwise measurements and summing can double count.

1. Keep authored names unique in their scope, including hidden members.
   A name is independent of coordinates, material, sort order and slot.
   A rename intentionally creates a new owner.
2. At triangulation, pair each `s.Face` with the member and authored
   surface. The instance is `face.source`. Its sibling `face.face` is a
   build-local string. Several triangles may lead back to the same surface.
3. Filter and regroup whole records. `trace` constructs its lookup from
   exactly those records, checks uniqueness and resolves both refs in
   that call. Persist the resolved report with its build. Reusing a
   detached table can name the lip after swapping the front and lip,
   even when every key still matches. A rename can also preserve every
   vertex. The tests reject both stale associations.
4. Inspect the plate's intended lifetime. Here the finish is permanently
   opaque in one state. Partition the last leaf panel with
   `via.library("masonry.boundary").partition` and emit the plate once.
   The two neighbours keep their original records. An imported mesh
   without provenance needs an author-supplied mapping.

## Two passes on an incline

Read `slopes.oblique` in the JSON output. Two original triangles cut
from z = 3x/4 have 7000 mm² in common. The rotation uses exact fractions
12/13 and 5/13. Rounding each placed vertex to the nearest µm changes
the normals. The same pair disappears even with a 9000 µm limit.

- `model` retains the original refs and patch. `witness_um` maps that
  patch into the ideal world using exact fractions. It locates the work
  to inspect. `world` independently measures the actual rounded inputs in
  `placed`. Coordinates are east, north and up. Areas are mm² and all
  distances are µm. JSON preserves ratios and decimal measures as strings.
- `rounded` names the affected faces and `limit` records the uncertainty
  even without a pair. The XY rounding displacement is at most √2/2 µm.
  Each affected face receives a conservative 1 µm bound. This bound
  concerns displacement. It cannot recover normal direction or coverage.
- `measure` assumes original exact coordinates and both complete rigid
  placements, with no other unaccounted member transform. It checks
  the model only for identical maps. This small recipe supports rational
  horizontal turns with integral translations. With different placements,
  `model` is null. Translating only the inlay by (−150, 0, 200) µm gives
  a real 250 µm normal gap. Dropping both transforms invents contact.
- Compare the translation and quarter-turn controls, shared edge, 1 µm
  fold and known gap in [the tests](test_study.py). Unknown placement
  or lost precision is a reason to request better inputs. If only the
  placed triangles remain, review those independently and report that
  limitation. Keep the whole scene in the placed pass.

## An open joint

Two front returns meet at x = 742 mm. Their widths overlap from 80 to
140 mm in a 100 mm high section. Both omit a 20 × 60 mm opening. The
unrepaired assembly produces 4800 mm² of repeated skin. A named joint
owns just the shared strips in this one permanent state. Both pieces
use the same four cuts around the opening. The example emits their
residuals and the joint once. The left and right widths can change
independently. Remote ends keep exactly their uncut triangles.

`assembly` requires an explicit connection and validates the common
station. A break keeps both returns. An undeclared meeting still reports
the conflict. Generate each complete detail state separately. If either
neighbour disappears, the active end keeps its entire finish. For a
combined diagnostic use `s.compatibility` and explicitly disjoint sets
of complete states. Preserve the geometric finding. This exercise
concerns co-oriented front finishes, without changing opposed backs,
support or collision. See [the ownership rule](../../spec/masonry.md#meeting-at-an-authored-section).

## Cost exercise

[workload.py](workload.py) compares two arrangements of 2048 triangles.
Each site contains k copies of a 100 × 80 mm rectangle at each of two
levels, 125 µm apart. Each rectangle has two halves. Site origins are
200 mm apart. All triangles share one batch. The inclusive near limit
is 125 µm. Within each site the bounds admit every pair. Opposite
halves touch along the diagonal only. Each qualifying pair covers
4000 mm². Per site expect 4k choose 2 candidates, 2k(k−1) exact pairs
and 2k² near pairs. The tests also reverse the input independently and
raise one upper triangle by 1 µm to cross the distance limit.

| Input | Sites | k | Candidates | Coplanar | Near | Total |
|---|---:|---:|---:|---:|---:|---:|
| Sparse | 512 | 1 | 3,072 | 0 | 1,024 | 1,024 |
| Dense | 64 | 8 | 31,744 | 7,168 | 8,192 | 15,360 |

Read `samples_ns` and `median_ms` for three passes. Time raw input
construction, conversion to Face and an exhaustive drain. A separate
traversal additionally serializes and hashes every finding. Its nested
encoding timer includes UTF-8, digest updates and byte counting. No
files are written in the timed loop. Times for these traversals overlap
in scope. Do not add them or attribute their difference to the solver.

A separate cProfile drain attributes inclusive time to entry preparation,
tree construction, candidate queries and exact pair calls when those
implementation labels exist. This includes profiler overhead. Sorting
and iterator dispatch are outside those four labels. Pair time includes
rejection, clipping and construction of findings. Another drain reports
the tracemalloc peak of Python allocations after conversion. It excludes
the source, input faces and process overhead. Counts and digests support
repeat checks. Timings and memory figures vary by host.

### One measured run

On macOS arm64 with CPython 3.12.12 and the local development wheel,
the medians of three passes were as follows, in milliseconds.

| Input | Setup | Conversion | Drain | Drain with encoding | Encoding within that traversal |
|---|---:|---:|---:|---:|---:|
| Sparse | 0.63 | 4.63 | 64.73 | 68.28 | 3.41 |
| Dense | 0.41 | 4.60 | 448.59 | 501.36 | 49.71 |

The independent profiled drain gave these inclusive milliseconds.

| Input | Prepare entries | Build tree | Query candidates | Test pairs and construct findings |
|---|---:|---:|---:|---:|
| Sparse | 7.82 | 16.28 | 44.00 | 91.50 |
| Dense | 8.00 | 16.17 | 112.23 | 1046.27 |

In this fixture the largest increase was in pair work. The profile
does not separate exact arithmetic from patch construction. The encoded
streams measured 146,743 and 2,106,248 bytes. Repeating the command
gave the same two stream digests and drain medians of 63.92 and
450.36 ms. These are observations for this arrangement and machine.

## Decisions

Adopt the bound triangle records and dual review as host patterns. Reuse
the existing panel primitive for an explicitly owned section. Neither a
new SDK object nor a placement delta format is needed to express these
cases. Reject a global angle tolerance, inferred winners and automatic
deletion across states. Defer any tilted-candidate search or new backend
until a bounded accuracy requirement or representative consumer workload
warrants it. The host retains camera, exposure, shader, temporal visibility,
collision and travel decisions.
