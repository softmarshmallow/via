# Folio 42 · Desk and ledger typewriters

![Petrol enamel typewriter with exposed typebars, two pierced ribbon spools, ivory keys and a newspaper proof](previews/typewriter.webp)

Give the proofreader a red Q with a raised touch bar. Extend the
carriage for wider paper. Now replace the entire keyboard. The red
insert should follow Q into a different bank. Keep the reels, basket
and extended carriage.

## Make and change it

Use [Craft setup](README.md#make-one) in this directory. The
[drawing](typewriter.py) works in millimetres, with +Y up, +Z towards
the typist and the origin at desk height between the sides.

```sh
blender -b --factory-startup --python-exit-code 1 -P typewriter.py -- build/desk
blender -b --factory-startup --python-exit-code 1 -P typewriter.py -- build/proof --custom
blender -b --factory-startup --python-exit-code 1 -P typewriter.py -- build/wide --custom --edit
blender -b --factory-startup --python-exit-code 1 -P typewriter.py -- build/ledger --custom --edit --swap
via pack check build/ledger/pack.toml
via pack list build/ledger/pack.toml
python changes.py build/wide build/ledger --protect carriage.platen
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- typewriter-wide "$PWD/build/desk" typewriter-wide "$PWD/build/ledger"
```

Use asset `typewriter` with its pack. For an isolated drawing open
`close.glb`. To separate the assemblies, pass `--explode` to a fresh
folder and use the `typewriter-explode` view. That copy omits mounts
and fit checks. Rerun the first command to restore the desk machine.

## Where the decisions live

- `keyboard` orders the letters. Each legend identifies one key on this
  machine. The desk keys have 20 mm pitch. The ledger bank adds six
  unequal keys. Widening TOTAL to 50 mm in the old 36 mm pitch put it
  through TAB. Now `FUNCTIONS` supplies both the cup widths and the
  register, with 3 mm between keys. Try changing just the width of NET.
  Repeated legends would need independent names.
- The longer carriage has a 322 mm cylinder instead of 242 mm.
  Both knobs travel 40 mm outwards. The strike point stays put.
  The ledger layout adds 22 mm in depth and changes the casting,
  vents and alphabet order. Q moves by (5, −16, 44) mm in drawing
  axes. Its insert and touch bar keep their local shapes.
- Look behind the paper. An early bail let each roller protrude through
  it by 2.09 mm. The flat continuation of the wrap now locates both
  rollers. Keep one radial station on the contact normal even at a
  distance. Both copies of the sheet face out, one on either side.

The [test](test_typewriter.py) inspects the grouped copies at all
three levels. Each insert must sit on its cup, each end bush against
the cylinder and each roller on the sheet within 0.01 mm on its probe.
Allow at least 1 mm between neighbouring cup bounds in the same row.
Try `--misfit` on a fitted machine. The unchanged marker cannot hide a
2 mm lift. Remove the flag to seat the Q again.

Try turning one roller by 1° about its local Y axis before placing
it. The centre probe still passed in a ledger build with the right
roller tilted, while one end entered the paper by 0.093 mm. The test
also measures the closest roller vertex against the plane of the
flat upper sheet on the desk and ledger machines. Use this check
only where the paper is flat. As on the [visor](ARMOUR.md#fit-the-ornament),
keep the samples under the fitting when reducing detail and measure
the resulting copies independently.

The close model has 88,323 triangles. Play drops the ticks and knob
ribs and uses 53,167. Far omits lettering, reduces the typebar count
and keeps all key seats in 33,912. The [camera](CAMERA.md) and this
drawing share [original pen strokes](lettering.py). The typebars,
tape and levers depict one static arrangement. The checks leave the
actual printing action, mechanical linkages and unsampled contacts
unverified.
