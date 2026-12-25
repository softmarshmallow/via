---
name: via
description: Author, edit and review game worlds with Via (libvia). Use for Via world.toml files, terrain, routes, modular placement, Python steps, build comparisons, Godot bindings and spatial checks. In projects using Via, check its capabilities before writing a generator or geometry test, even when the request names only the desired scene change.
---

# Author with Via

Start from the requested change. Identify the authored decision, the things
that should follow it and one neighbour that must stay put. For example,
move a crossing on its stream, keep the lanes attached and leave the
stream fixed. Find the world's includes, active changes, pack, steps and
reader before editing. Preserve the project's existing build command.

## Identify the tool that will do the work

Use the project's interpreter and lock. For a new, isolated trial with
installation authorized, use Python 3.11+ and
`python -m pip install --only-binary=:all: libvia==1.0.0a3`.
This is the public alpha used below. Keep an existing project's pin.

Run `python -IB -m via --version` and `python -IB -m via --help`.
The CLI reports the **engine** version. Run this probe with the same
interpreter (`python -IB`) to identify the **package** and its resources.

```python
from importlib.metadata import distribution
from importlib.util import find_spec
from pathlib import Path
import inspect, json, sys, via

dist = distribution("libvia")
print(sys.executable, dist.version, via.__version__, via.PROTOCOL, via.__file__)
assert dist.version == via.__version__
assert Path(via.__file__).resolve() == dist.locate_file("via/__init__.py").resolve()
root = via.runtime_path()
marker = json.loads((root / "via-distribution.json").read_bytes())
print(root, marker["version"], marker["commit"], "local" in marker)
print(sorted(p.parent.name for p in (root / "lib").glob("*/kinds.toml")))
if find_spec("via.host"):
    from via import host
    print(inspect.signature(host.build))
else:
    print("No via.host")
if hasattr(via, "library"):
    print(inspect.signature(via.library("review.geometry").clearance))
else:
    print("No via.library")
```

Compare with the actual build process, including subprocesses. Check
interpreter, package path, compiler, profile, explicit program registrations,
library overrides (`VIA_LIB`, `--lib`) and pack. A local wheel can share a
release version. Record its fingerprint or archive digest when available.
Resolve mismatches before comparing results. If the host or helper is absent,
use confirmed CLI operations or report the gap. A source SDK alone may lack
the wheel runtime. Never fill in missing imports from another checkout.

## Choose one owner for each calculation

Look for a matching operation **before** coding a second implementation.
Read `examples/ford/world.toml` and relevant `lib/*/kinds.toml` declarations
under `root`. Check CLI help and inspect the public callable's signature.
For asset facts, `python -IB -m via pack list PACK` takes a file path.
For Ford pass the full path to `lib/packs/primitive.toml` under `root`.
Try a positive and negative case with the project's inputs and units.

| Need | First place to look |
|---|---|
| Terrain, water, roads | Fields, formulas and the installed land, water and ways kinds. Use a route with elevation and `max_grade` for a grade-constrained search. Use `road_section` for a prescribed profile and check the finished shoulders after other terrain writes. |
| Connected or repeated parts | Use `on` with `ref`, `t` and offset for a relative placement. Attach paths with `starts_at` and `ends_at`. Check runs along paths, sets, scatter and the building and masonry kits. |
| A street of modular buildings | Check the installed `lib/building/README.md` and pack dimensions. For compatible lots the `lib:building/row.py` generate worker emits building features. Run `lib:building/lay.py` in a higher layer to read them and fit the kit. |
| Compile, check or explain | Use `from via import host`, then `host.build` and `host.check`, or the interpreter's Via CLI. Use `merge` for effective input and `explain` for a diagnostic or a build node. Follow the [Ford edit and restore](references/ford.md) for a runnable comparison. |
| Ground contact, headroom, reservations, sightlines or competing finishes | Use the [assembled geometry guide](references/assembly.md) to select a public `via.library` operation, supply final transforms and test its limits. |
| Draw a prop or paint its surface | In the wheel since 1.0.0a3. An older pin has neither, so check `find_spec("via.craft")` first. Copy `examples/craft` and `examples/appearance` from `root` and start with each `USAGE.md`. They run offline, never in a step, and end in an ordinary pack. |
| Deliver a checked build | Find `engines/gltf/export.py` for static GLB, `engines/usd/export.py` for OpenUSD (after 1.0.0a3) or `integrations/godot/addons/via_loader/` for the Godot reader under `root`. Verify the resource exists. Test bindings and reloads in the consuming engine. |

Keep the consumer's design decisions, stable IDs, art, exceptions, runtime
policy and gameplay in its source. Give each join one named owner. Bind asset
IDs through the pack. Key overrides by authored names, never by batch index.
Let Via derive dependent positions. Use the same results for meshes,
collision and reports. If an operation only
partly fits, isolate the missing part with a failing example. Keep any
independent oracle in tests. Avoid two production calculations for the same fact.

## Work in the right context

- **Host.** Use public `via` entry points. A file shipped under `lib/` can be
  data, a step or an implementation detail. For example, 1.0.0a3 ships
  `lib/ways/sections.py` but rejects `via.library("ways.sections")`.
  Avoid private runtime imports and search-path injection.
- **Step.** Use a declared generate, lint or export step for work requiring
  build context. A plain step reads supplied data. For engine queries set
  `worker = true`, inspect `step.methods` and check phase support, e.g.
  `step.supports("surface.terrain_at")`. Query finished surfaces in lint or
  export. In a generate step use `step.kit` to query the pack and
  `step.out.instance` to place a named piece. Read `step.features` and
  preserve holes and separate pieces with `rows.rings(i)`. World TOML
  positions use metres. SDK plan coordinates use mm, elevations metres
  and instance readback angles millidegrees.
  `step.out.instance` takes facing in degrees. Keep missing data distinct
  from ambiguous selectors, refused calls and unavailable worker methods.
- **Examples.** Ford ships in the wheel. Bellport and the hillside exchange
  illustrate consumer choices in the repository. Their generators, checks
  and playable scenes are separate from the installed API.

For a world using the ways library's `road_section`, the shipped worker
checks five strips of the finished surface. Declare it in the world.

```toml
[step.sections]
when = "lint"
worker = true
command = ["python", "-m", "viasdk", "lib:ways/sections.py"]
```

## Close the edit

Build into fresh outputs with the same inputs, seed and toolchain. Compare
one named change against the checked base, then restore. Verify the affected
IDs, unchanged neighbours, input digests and deliverables. Keep placement
changes distinct from changes inside an exported assembly. Steps run with
your permissions. Grant trust only when authorized, in a project profile
after reviewing commands and code. Read the build's `diagnostics.json` and check
each required lint by name and `ran` flag. A later `host.check` validates
files and can report an empty lint list. Retain the last good selection
through any failure.

For a visible or playable change, inspect the same eye-level views at joins
and exercise the real route after binding. Report the commands, revisions,
build IDs, measured effects, restoration result and skipped checks. Separate
static findings, rendered observations and play/export evidence. Missing,
stale or mismatched evidence leaves the corresponding claim open.
