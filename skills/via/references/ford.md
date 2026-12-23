# Move a crossing and verify the result

Use the installed 1.0.0a3 wheel in a fresh scratch directory. Save the
block as `move.py` there and run `python -IB move.py`. It copies Ford once,
uses a disposable profile and leaves all three builds for inspection.
No step trust is required for this comparison.

```python
import json
import os
from pathlib import Path
import shutil
import via
from via import host

profile = Path("profile").resolve()
profile.mkdir()
os.environ["VIA_CONFIG_DIR"] = str(profile)
os.environ.pop("VIA_LIB", None)
world = shutil.copytree(via.runtime_path() / "examples/ford", Path("ford")) / "world.toml"

base = host.build(world, out="base", store="store")
move = host.build(world, out="move", store="store",
                  changes=["downstream"], against=base.path)
undo = host.build(world, out="undo", store="store")

def crossing(build):
    rows = json.loads((build.path / "features.json").read_bytes())["features"]
    features = {row["name"]: row for row in rows}
    assert len(features) == len(rows)
    at = features["ford"]["at"]
    assert features["lane_west"]["points"][-1] == at
    assert features["lane_east"]["points"][0] == at
    print(build.id, at[:2], build.diagnostics["lints"])
    return at, features["beck"]["points"]

before, after, restored = map(crossing, (base, move, undo))
assert before == restored and before[0][:2] != after[0][:2]
assert before[1] == after[1]
report = json.loads((move.path / "changes.json").read_bytes())
assert report["against"]["id"] == base.id
assert report["against"]["key"] == base.manifest["run"]["key"]
assert move.manifest["run"]["changes"] == ["downstream"]
assert any(e["table"] == "instance" and e["name"] == "cottage"
           and "moved" in e["what"] for e in report["entries"])
assert base.id == host.check(undo.path).id != move.id
assert base.manifest["run"]["inputs"] == undo.manifest["run"]["inputs"]
assert base.manifest["files"] == undo.manifest["files"]
```

Read `ford/world.toml`. The named change moves `ford` from 0.55 to 0.80
along `beck`. Both lanes refer to the crossing. The cottage is offset from
the west lane. Expect the crossing's east and north coordinates in metres
to go from (153.630, 115.480) to (155.734, 51.602) and back. Inspect
`move/changes.json` for causes and bystander changes. For a plan comparison
run `python -IB ford/plot.py base move comparison.svg`.

Read each `diagnostics.json`. A skipped `checks` lint (`ran: false`) leaves
its findings unknown. Review commands and code before authorizing trust.
A failed `host.build` can raise `host.CommandError`. Inspect its
`diagnostics` if present and `stderr`. Keep partial outputs unselected.

For CLI-only installations, copy the same fixture to a new directory.
Use `python -IB -m via build ford/world.toml --store store --out base`,
then repeat with `--out move --change downstream --against base` in place
of `--out base`, then with `--out undo` alone in its place. Run
`python -IB -m via check DIR` on each output before using it. Choose a
separate store per toolchain. Pass it explicitly via `--store` or `store=`.
Setting `VIA_DEV_STORE` alone does not select the compiler store.
