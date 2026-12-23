# Aster Vale · open grand tourer

![Ruby two-seater with a swept ivory flank, laced wheels, fluted seats and a chrome-edged bonnet scoop](previews/tourer.webp)

Fit a removable hardtop to a curved body. Keep the open car intact, down
to the two little chrome pads behind the seats. Together with the top of
the windscreen these pads define where the new coachwork can land.

## Start with the body

Use the [Craft setup](README.md#make-one) in `examples/craft`.

```sh
blender -b --factory-startup --python-exit-code 1 -P tourer.py -- build/tourer
via pack check build/tourer/pack.toml
via pack list build/tourer/pack.toml
```

Open `build/tourer/close.glb` or use asset `tourer` from this pack. The
pivot is on the ground between the axles. The nose points along +Z.
The drawing uses millimetres, with +X to the car's left and +Y up.

1. Read a row of `STATIONS` in [tourer.py](tourer.py). At 1,340 mm
   forward, the body extends 880 mm each side. The bonnet edge is 767 mm
   high and the wing crests at 954 mm. `section` interpolates between rows.
2. Follow `wing` from the bonnet edge over the crest. `coach` skins both
   sides down to the wheel openings. The door lines and tapered insert
   follow that skin. `wheels` turns a tyre profile and laces each rim in
   two opposing ranks.
3. Follow `screen` up to the header. In `hardtop`, the crown meets the
   same curve, with room for a rolled front lip. The rear pillars run
   down to the back window rail. Two feet meet the named sockets.

## Fit the ivory roof

```sh
blender -b --factory-startup --python-exit-code 1 -P tourer.py -- build/closed --edit
via pack check build/closed/pack.toml
via pack list build/closed/pack.toml
python changes.py build/tourer build/closed --protect boot
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- tourer "$PWD/build/tourer" tourer "$PWD/build/closed"
BLENDER=blender python -m unittest -v test_gallery.Gallery.test_tourer
```

Compare the two `close.webp` images. Height increases from 1,259 to
1,300 mm. Both packs keep the same wheelbase of 2,590 mm. Via reports
`seat_l` and `seat_r` at (−508, −870, 842) and (508, −870, 842) mm
in right, front and rise. The regression compares every original part
in `close.json` and requires byte-identical files on restoration. Omit
`--edit` to restore the open car.

Try a deliberate failure on its own. The markers stay put while the
roof lifts 6 mm. The drawing rejects the gap before writing a pack.

```sh
blender -b --factory-startup --python-exit-code 1 -P tourer.py -- build/gap --edit --lift 6
```

The drawing checks exported triangles separately from Via's pack checks.
At four points per foot it requires the deck to pass through the socket
depth and the bearing faces to meet at 842 mm within 0.01 mm. The front
lip deliberately overlaps the header by at least 18 mm at three samples.
Each tyre must touch the ground. Thirteen radial samples per wheel require
25 mm of room beneath the arch return in the wheel's centre plane.

This is a static inspection model with one authored level. The checks
leave intervening geometry, suspension travel and physical strength
untested. Trim and vents are applied details. The shell has no working
doors or running gear. The viewer controls glass blending and reflections.

[All drawings and preview instructions](README.md#reproduce-the-gallery)
