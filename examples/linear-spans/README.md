# Rails and overhead wire

Four posts carry two courses of timber slats and an overhead wire. Post B and C turn the run.
An opening between C and D omits both slats while the separate overhead wire continues. Each
slat uses [rail.gltf](rail.gltf), an original tinted fixture mesh with two named bearing nodes
and an offset pivot. The pack declares box collision. This asset first enters the build through
the [assembly export](../../spec/linear-spans.md).

Run from the checkout root after [installation](../../docs/install.md). Inspect the steps before granting trust.

```sh
via trust examples/linear-spans/world.toml
via build examples/linear-spans/world.toml --out runs/linear-base
via build examples/linear-spans/world.toml --change raise_b --out runs/linear-raised
via check runs/linear-raised
```

Look up `linear_spans` in each manifest's exports and open the listed folder's `spans.json`.
The base mounts lie 11 m (lower seat), 11.55 m (upper seat) and 11.9 m (tip) above the world datum. Raising post B by 0.4 m
refits all four incident slats and the B–C wire. The C–D wire and gate stay put. The `resag` change alters only
the midpoint of the B–C wire. The `close_opening` change fills both courses at the named opening. The `fixed` change
asks a 2.5 m slat to fit the diagonal 2.693 m bay and reports that member.

[parent.toml](parent.toml) imports this world at (16, 32) with a quarter turn and a 2 m lift.
The parent runs its own export against the joined features. Its named bearings, stock frame and all
three points of each wire follow the import. The model’s file remains in the child pack.

Run the fixture through a cold build, warm reuse, separate edits, the failure case and `via check`:

```sh
python3 examples/linear-spans/measure.py --via "$PWD/target/debug/via" --python "$PWD/sdk/python/.venv/bin/python"
```

The Python fixture tests additionally cover an oblique pair of source bearings, vertical members,
roll, reversed endpoints, zero sag, invalid input and atomic CLI writes:

```sh
python3 -B -m unittest discover -s lib/town -p test_linear_spans.py
```

After building both worlds, test the installed readers against the same two exports.
The Godot check saves and reimports a scene. Give it an unused writable folder for the scene.

```sh
python3 engines/gltf/test_linear_spans.py runs/linear-base runs/linear-raised
span_review_dir="$(mktemp -d)"
godot --headless --path engines/godot --script res://tests/test_linear_spans.gd -- "$PWD/runs/linear-base" "$PWD/runs/linear-raised" "$span_review_dir/assembly.tscn"
```
