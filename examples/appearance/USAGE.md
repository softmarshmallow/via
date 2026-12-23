# Make a finish offline

Use `libvia` 1.0.0a3 or later. The wheel carries these drawings. In an empty
directory, with that Python environment active, add the optional PNG reader
and copy your own editable set.

```sh
uv pip install --python python "Pillow>=10.1"
python -IB -c "import shutil, via; shutil.copytree(via.runtime_path() / 'examples/appearance', 'appearance')"
cd appearance
```

If you already have this folder, run the remaining commands from here.
Keep original art and edited inputs separately. Use a new destination for
each standalone drawing. Only the versioned rail and landing use a shared
destination for successive edits.

## Start with a painted rail

```sh
python rail/rail.py teal
python -IB -m via pack check teal/pack.toml
python rail/rail.py red --top '#973F2D' --wood rail/art/ash.png --end rail/art/ash-end.png
python rail/rail.py joined --marks --saw 100 103 --join
```

Open `teal/rail.gltf` and `red/rail.gltf` in a glTF viewer. Inspect the
cream rim of the central chip. The cut removes a 3 mm strip including
one small scratch. The two adjacent sections still read positions 100 and
103 mm in the original timber. Try `--turn` in place of `--join`.
Keep each model with all its PNGs. Use `--help` for ingredient switches.

The 252 × 42 mm face takes two registered binary greyscale masks at
1,008 × 168. White reveals cream or wood. Wood repeats every 42 mm
from a 168 × 168 tile. Each end takes its own 168 × 72 section.
Use opaque 8-bit RGB PNGs for colour. See [source credits](rail/ASSETS.md).

## Replace a checked pair

```sh
python rail/versions.py saved --original --seed rail_wear_7
python rail/versions.py saved --offset 128 --seed rail_wear_7
python rail/versions.py saved --show
python rail/versions.py saved --original --seed rail_wear_7
```

The second command explicitly moves a saved stroke to ash. Each successful
command prints the selected directory. Read its `pack.toml` and every relative
file from that **same directory**. The last command reconstructs walnut.
Try `python rail/versions.py saved` with no offset. This should refuse the
uncertain replacement. The JSON on standard error names the input, earlier
revision, held outputs and repair. Check `--show` for the earlier result. For labelled
previews and a distant-only exception run `python rail/replace_rail.py cases --demo`.

Use one writer per local destination. Never edit a revision or its selector.
Keep old directories until all readers have finished. After interruption,
check `--show` and retry the current drawing. A leftover directory alone
does not indicate success. This covers a stopped process on a local
filesystem with atomic replacement. It gives no power-loss guarantee.

## Give a studio data

Pick a flat rectangular face, its width and height, and a centred rectangular
plate. Use whole millimetres. The example maps one opaque RGB8 PNG to the
whole face. Prepare your own image at the intended aspect ratio.

```sh
python studio.py handoff --image rail/art/walnut.png --size 160 120 --plate 100 60 --margin 3 --density 2
python -IB enamel.py handoff finish
python -IB -m via pack check finish/pack.toml
```

Give the entire `handoff` directory to the artist. It contains the input,
signed distances, original coordinates, visibility, sample table, registration
and decoding instructions. `enamel.py` is an independent material reader.
It needs Python, NumPy and Pillow. The drawing puts a mountain scene inside
the plate and varies gloss outside it. Look at `finish/studio.gltf` with
both PNGs beside it. In `finish.png` the green channel carries roughness
and blue carries metalness. The artist can also bind these two maps to
their own matching face with full-frame UVs.

Run again into new directories with a different `--image` and `--margin 7`.
The dull band in green should widen without moving the plate. The margin
is a minimum with nearest sampling. The printed threshold includes room
for a whole cell and decoding error. Filtering, rescaling and mip levels
can cross that boundary. Use a direct measurement or geometry for an
exact edge. The [human-directed trial](TRIAL.md) compares a coding agent
making the same edits with and without Via Appearance.

## Change selected copies on rebuild

Read [the generator](landing/steps/row.py) before granting it local execution.
The commands below use a dedicated profile. On Windows set `VIA_CONFIG_DIR`
to a new absolute directory in your shell.

```sh
export VIA_CONFIG_DIR="$PWD/landing-profile"
python landing/landing.py site --raised --rebuild --trust
python landing/landing.py site --raised --rebuild --trust --select west 'row#middle' --west 500
python landing/landing.py site --raised --rebuild --trust --select west 'row#middle' --west 500 --middle -500
python landing/landing.py site
```

The last line just reads the selected path. Open its `report.json` and
check the assignments. The two selected copies have different covers.
The ordinary copy keeps its original finish. Return the middle cover
to zero, then the west cover to zero. The three compatible assets
should become two, then one. Try `--clean-middle` to change the saved
spill independently. Use `--raised` consistently to keep the panels
above the terrain and the cover gap at 2,500 mm.

Only a requested rebuild prepares selected finishes. A failed assignment
holds the combined scene. Read the attempt's report and checked
`standalone.toml` for unaffected models. The selected directory still
identifies the last complete scene if one exists. Keep `build`, `models`,
`pack.toml` and the drawing together when moving the example.

These are ordinary models, textures and checked builds. Games can still
use a supplied glTF and its images directly. Via adds no game shader,
live weather simulation or automatic artistic history.
