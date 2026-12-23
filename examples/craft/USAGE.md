# Craft in a wheel

Use a platform wheel containing Craft and its geometry program. The published 1.0.0a2 wheel
predates Craft. Check the actual environment before starting. Copy the
drawings into a new directory so edits survive an upgrade.

```sh
python -c 'import via.craft, shutil; from via.craft.shapes import triangulate; print(via.craft.__file__); shutil.copytree(via.runtime_path() / "examples/craft", "drawings", ignore=shutil.ignore_patterns("__pycache__"))'
cd drawings
python -m via.craft author.py build/mill --verify
python changes.py build/mill/base build/mill/long --protect case
python changes.py build/mill/long build/mill/barrel --protect arm
python changes.py build/mill/base build/mill/undo
via pack check build/mill/base/pack.toml
via pack list build/mill/base/pack.toml
via build build/mill/base/counter.toml --out build/display
via check build/display
```

The launcher runs trusted Python with the current interpreter. Use
`python` and `via` from the same environment. This wheel supplies the
geometry program for cutting parts and checking the delivered triangles.
Regenerate the base and its edits with the same tools before comparing
records. A change in triangulation can change triangle numbers and hashes.

Open `build/mill/base/close.glb` in a viewer. In `mill.py`, follow the arm
from 110 to 132 mm. Its grip moves 22 mm while the cabinet stays fixed.
The barrel swap keeps the reach. The restored comparison has two empty
dictionaries. The three deliberate rejections check the delivered fit
even when the socket marker stays put. To keep one version, run
`python -m via.craft author.py build/custom --reach 132 --grip barrel`.

Use `python surfaces.py build/mill/base --level play` for optional static
inspection. A pair of triangles can identify a joint worth checking.
Only a running host can show flicker. For a matched preview with Godot 4
and a display, run the following from the copied folder.

```sh
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- cinder "$PWD/build/mill/base"
```

## Other drawings

Substitute any entry point below for `author.py`. Start with
`python -m via.craft door.py --help` for the drawing's options.
Use a separate output folder per edit. Each drawing chooses its own
levels and checks. The counter scene belongs to the mill.

| Study | Drawing files |
| --- | --- |
| Precision and weave | `meridian.py`, `rush.py` |
| Large assemblies | `cathedral.py`, `tourer.py`, `banyan.py`, `ship.py` |
| Form and pose | `leviathan.py`, `regalia.py`, `shipyard.py`, `locomotive.py` |
| Rigid frames and fittings | `door.py`, `excavator.py`, `storefront.py`, `powerkit.py`, `pump.py` |
| Access | `camera.py`, `escape.py`, `interior.py`, `forklift.py` |
| Redesign | `racer.py`, `armour.py`, `guitar.py`, `typewriter.py` |

The small `carrier.py` fixture tests a missing or displaced mount.
Keep the original finish files with the drawings. See the Craft entry in
`ASSETS.md` at the installed runtime root for provenance. Independent
drawings can use `from via import craft` without these files.

Run the full suite, including all 24 drawings and their fit checks,
from the copied folder. Set `VIA_BIN` if `via` is outside PATH.

```sh
python -IB -m unittest discover -v -s .
```
