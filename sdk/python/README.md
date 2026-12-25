# libvia · Via compiler and Python SDK

Build game worlds from TOML with the native Via compiler. Write generation, lint and
export steps in Python using [the step protocol](https://github.com/softmarshmallow/via/blob/main/spec/protocol.md)
(`via-step-1`). Make props for them offline with [Craft and Appearance](#author-an-object-offline).

## Install

Install [libvia from PyPI](https://pypi.org/project/libvia/) in an activated Python 3.11+ environment.

```sh
python -m pip install libvia==1.0.0a3
via --version
```

The package includes the native compiler and the Python SDK. Pip installs NumPy.
Wheels support macOS 11+, Windows and Linux with glibc 2.28+, each on x64 and ARM64.
See the [installation guide](https://github.com/softmarshmallow/via/blob/main/docs/install.md)
for version pinning and other setups.

```python
import via

print(via.__version__)   # Python package version
print(via.PROTOCOL)      # via-step-1
print(via.metres(1250))  # 1.25
print(via.runtime_path())
```

The wheel provides the `via` compiler, `via-terrain` worker and `via-cavern` authoring
command. The CLI reports the engine version, which is independent of the package version.
`via.runtime_path()` returns a `pathlib.Path` pointing to the installed `via/_runtime`
directory. It contains the native programs in `bin/`, libraries in `lib/`, Ford in
`examples/ford/`, the prop drawings in `examples/craft/` and `examples/appearance/` and the Godot reader in `integrations/godot/addons/via_loader/`.

Use `import via` in new code. Existing `import viasdk` scripts share the same step API,
including exception and class identities. `python -m via` runs the compiler.
`python -m viasdk` launches a step. The compiler supplies the matching SDK and uses
the wheel's Python environment unless you explicitly configure another interpreter.

## Author an object offline

Since 1.0.0a3, `via.craft` makes a static object without a world. The
installed Python runs the drawing. The wheel supplies the native geometry
program, so no modelling application is required.

```python
from via import craft

rows = [[(0, y, 0), (30, y, 0)] for y in (0, 6)]
arm = craft.grid("arm", "plain", rows, row_first=False)
copy = craft.encode([arm], {"tip": (30, 0, 0)})
craft.write_pack("build/arm", "arm", {"close": copy})
```

Check the result with `via pack check build/arm/pack.toml`. For the editable
drawings and `python -m via.craft` instructions, open
`via.runtime_path() / "examples/craft/USAGE.md"`. Ordinary pack users
need no authoring tools or construction records.

## Measure a surface for your own material

Since 1.0.0a3, `appearance.measure` answers offline point queries without
a world, Craft drawing or Via finish.

```python
from hashlib import sha256
import json
import via

m = via.library("appearance.measure")
panel = {"centre_mm": (0, 0), "half_mm": (50, 30)}
revision = sha256(json.dumps(panel, sort_keys=True).encode()).hexdigest()
face = m.Surface(source="panel", revision=revision, domain="front", frame="panel XY")
edge = face.boundary_distance((53, 34), m.Rectangle(**panel))
print(edge.distance_mm, edge.side)  # 5.0 outside
```

The same entry point supports `face.original_coordinates` for rigid pieces
and `face.directional_visibility` for weighted paths to parallel covers.
See the [SDK workflow](https://github.com/softmarshmallow/via/blob/main/docs/sdk-workflow.md#measure-a-surface)
for frames, precision and diagnostics.

To send the panel measurement to a studio, use the companion library.
Each call writes a new folder.

```python
t = via.library("appearance.transfer")
grid = t.Grid((-80, -60), (160, 120), (320, 240))
t.write("panel-data", face, grid, boundary=m.Rectangle(**panel),
        distance_range_mm=(-40, 60), margin_mm=3)
```

Open `panel-data/README.txt` for the image settings, units and protected
margin. The [handoff guide](https://github.com/softmarshmallow/via/blob/main/docs/sdk-workflow.md#hand-off-data-to-a-material-artist)
explains when a direct measurement is required.

## Paint a wooden face

`via.library("appearance.painted_wood")` can
flatten a wood tile, two colours and two registered damage masks into
opaque RGB. The [standalone rail](https://github.com/softmarshmallow/via/tree/main/examples/appearance/rail)
shows how to change an ingredient and bind a separate cut-end image.
Use `Piece(finish)` from that module to trim a face, saw out a strip
and read a turned or reassembled piece in the original material frame.
The editable drawings use Pillow to read and write PNGs. The library
itself does not require Pillow.

For replacement timber, use `via.library("appearance.recovery")` to
[review the requested outputs](https://github.com/softmarshmallow/via/blob/main/docs/sdk-workflow.md#review-an-uncertain-replacement).
The host supplies declared matches and checks each eligible delivery.
Permission to omit a missing scratch on one distant model leaves the
close copy and any pack requiring both on hold.

To put the result on a part drawn with `via.craft`, follow
[the four conventions between them](https://github.com/softmarshmallow/via/blob/main/docs/sdk-workflow.md#put-the-paint-on-a-craft-part).

Copy the drawings from the wheel into an empty working directory.
Follow `appearance/USAGE.md` for successive revisions, an independent
studio material and a generator with selected placement finishes.

```sh
python -IB -c "import shutil, via; shutil.copytree(via.runtime_path() / 'examples/appearance', 'appearance')"
```

`via.library("appearance.delivery")` selects a complete checked group
on a local filesystem. Each reader pins one directory.
`via.library("appearance.placement")` transforms points, groups compatible
deliveries and compares the intended and checked instances by full name.
The drawing supplies relationships, history and permissions.

## Build from Python

Use `from via import host` to build and check worlds from an installed
interpreter. Use `via.library("review.geometry")` to inspect geometry.
See the [host workflow](https://github.com/softmarshmallow/via/blob/main/docs/sdk-workflow.md)
for an edit, a restore and the limits of static review.

## Export a static GLB

Starting with `libvia==1.0.0a1`, the wheel includes the standalone glTF exporter.
Run these commands in an empty directory on macOS or Linux to export Ford.

```sh
python -IB -c "import shutil, via; shutil.copytree(via.runtime_path() / 'examples/ford', 'ford')"
python -IB -m via build ford/world.toml --out base
python -IB -m via check base
exporter=$(python -IB -c "import via; print(via.runtime_path() / 'engines/gltf/export.py')")
python -IB "$exporter" base --out base.glb
```

The script prints a JSON summary. Add `--pack DIR` if the top-level model directory
has moved. See the [installation guide](https://github.com/softmarshmallow/via/blob/main/docs/install.md#export-a-static-glb)
for PowerShell and exit codes.

Releases after 1.0.0a3 also hold `engines/usd/export.py`. It takes the same arguments and writes an
[OpenUSD stage](https://github.com/softmarshmallow/via/blob/main/docs/install.md#export-an-openusd-stage),
for example with `--out base.usdc`.

## Check the grade of a path

Copy [Ford](https://github.com/softmarshmallow/via/tree/main/examples/ford) into a new
working directory and check the base world.

```sh
python -c "from pathlib import Path; import shutil, via; shutil.copytree(via.runtime_path() / 'examples/ford', Path('ford'))"
cd ford
via build world.toml
via check build/ford
mkdir steps
```

The optional lint may be skipped until you grant trust. Append this table to `world.toml`.
The lint samples each lane every four metres and warns when the grade exceeds one percent.

```toml
[step.grades]
when    = "lint"
worker  = true                        # step.eval calls the engine
command = ["python", "-m", "viasdk", "steps/grade.py"]
params  = { every = 4, limit = 0.01 }
```

Create `steps/grade.py` beside the world file with these contents.

```python
import math

EXPLAIN = {
    "steep": "A lane rises or falls more steeply than `limit` between two samples `every` metres "
             "apart. Reroute it, grade the ground, or fix the join it crosses (an import's `lift`).",
}

def resample(pts, every):
    out, want, done = [pts[0]], every, 0.0
    for a, b in zip(pts, pts[1:]):
        seg = math.dist(a, b)
        while seg > 0 and want <= done + seg:
            u = (want - done) / seg
            out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
            want += every
        done += seg
    if math.dist(out[-1], pts[-1]) > every / 2:
        out.append(pts[-1])
    return out

def lint(step):
    every = float(step.params.get("every", 4)) * 1000        # millimetres, as the geometry is
    limit = float(step.params.get("limit", 0.01))
    (h,) = step.fields(["role:surface"], window=[0, 0, 1, 1]) # only to learn the surface's name
    lanes = step.features(select="kind:lane")
    for f, name in enumerate(lanes.names):
        pts = [tuple(map(int, p)) for p in lanes.points(f)]   # (n, 2) millimetres
        s = resample(pts, every)
        z = step.eval(f"= f('{h.name}')", x=[round(p[0]) for p in s], y=[round(p[1]) for p in s])
        worst, at = 0.0, s[0]
        for i in range(1, len(s)):
            g = abs(z[i] - z[i - 1]) / (math.dist(s[i - 1], s[i]) / 1000)
            if g > worst:
                worst, at = g, s[i]
        if worst > limit:
            step.warning("steep", "feature." + name, f"`{name}` climbs {worst:.3f} at its steepest",
                         f"reroute it, or raise `limit` ({limit:g})", data={"grade": round(worst, 4)},
                         position=(at[0] / 1000, at[1] / 1000), explain=EXPLAIN["steep"])
```

This example needs `worker = true` because `step.eval` sends a request to the engine.
A plain step reads preloaded inputs. Calling `step.eval` there raises `via.NotAWorker`.
The `step.ground` helper also uses `step.eval` to sample a surface.

Review the code before granting trust. From the copied world's directory run the following.

```sh
via trust world.toml
via build world.toml
via explain step.grades.steep world.toml
```

Both Ford lanes should produce `step.grades.steep`. If the lint is skipped, check whether
you granted trust for the current command and code folder.

## Reading kit pieces, attributes and terrain

```python
pieces = step.kit("structure/plain")          # pack.query of a taxon's pieces: id, taxon, tags,
                                              # bounds (mm), params, shared, decoded
pieces = step.kit("x", columns=("bounds", "sink", "footprint"))
fl = step.features(select=["hall"], columns=["storeys", "doors"])
a = fl.attrs(0, ["storeys", "doors"])         # past each `<name>?` null column, JSON decoded
z = step.ground([0, 1000], [0, 0])            # the terrain at points (mm), metres; None: no terrain
```

Each is also a function, `via.kit(step, taxon)`, `via.attrs(fl, f, names)` and
`via.ground(step, x, y)`, built on `step.pack`, `step.features`, `step.fields` and `step.eval`,
so a test's fake step that answers those serves. What a kit's `shared` table means, and what two
of them among one kit's pieces mean, stays the library's.

## Coordinates and bearings

| API | Units |
| --- | --- |
| `step.features(...).points(f)`, `step.eval(..., x=..., y=...)` | Integer XY in millimetres |
| `step.out.feature` with `path` or `region` | Integer XY in millimetres |
| `step.out.feature` or `step.out.instance` with `at` | Integer XY in millimetres and optional Z in metres |
| `step.out.instance` with `face` | Degrees clockwise from north |
| `step.instances()` | Integer XY in millimetres, Z in metres, `face` in integer millidegrees |
| Diagnostic `position` | Metres |

For example, `at=(2000, 3500, 4.5)` selects the surface nearest 4.5 m at XY (2 m, 3.5 m).
The surface determines the placement height. An instance written with `face=90` points east
and reads back as `90000` millidegrees.

## Common questions

- **`explain` is required.** The first `step.warning`, `step.error` or `step.info` of a code in a
  call carries its `explain` text; without it the build says `protocol.no_explain`. Keep one
  `EXPLAIN` table and pass its entry every time. `hint` is a required argument too.
- **Sampling along a path.** A smoothed route has vertices about 0.25 m apart. At that spacing
  a few centimetres of noise can dominate the grade. The example resamples by arc length first.
- **What an import brought.** `step.features(...)` lists an import's features too, under dotted
  names (`college.approach`). A diagnostic on one (`college.approach` or
  `feature.college.approach`) lands on the import, `import.college`, with `approach` in
  `data.place` (`spec/diagnostics.md` 6): the import's text, fixed there, not in this world. To
  lint only this world's own, filter them out (`"." not in name`) or select with `within=`. A path written with `route` is routed before a step reads it: a generate step at
  its layer or above reads the routed points (M7 close, `crossroads`).
- **A feature of no kind.** `step.out.feature(key, at=...)` with no `kind` writes none: a point or
  path a walk or a view names (a kindless path raises no `geom.unowned_crossing`). An empty kind
  is `authority.unknown_kind`.
- **Names in the returned document.** Inside it, `starts_at`, `ends_at`, `on.ref`, a kind's `names`
  attributes and `surface` name the document's own keys first (`protocol.md` 5), and the Godot
  loader reads a bookmark's `along` the same way: write `along = "walk"` for the key `walk`.
  What the step returns is seen by a step a layer above it, never by another step of its layer.
- **A step that reads stated facts.** A generate step that reads features the text states (a
  weir, to place a building beside it) needs a lint that names it in `checks`, or the build says
  `authority.unchecked` (`authority.md`).
- **Seeing what it said.** `via explain step.<id>.<code> WORLD` prints a step's `explain` text from
  the world's last build (add `--out DIR` if it built elsewhere).
- **Reference.** Every call and its arguments: `protocol.md` 8's table, and the docstrings in
  `viasdk/_step.py`. A worked generate step: `protocol.md` 9. Steps that use most of it: `lib/`.
