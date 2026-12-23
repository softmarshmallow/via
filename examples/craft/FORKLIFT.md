# Marlin 28 · electric forklift

![A teal truck with an amber overhead guard, telescoping mast and two strapped timber cases on a raised pallet](previews/forklift.webp)

Fit a wider pair of forks. Pick up a different pallet and leave it on
two rack beams. Then try a skid that fits perfectly at full height but
blocks the blades on the way in.

## Pick up a load

Start in this folder with the [Craft setup](README.md#make-one).
The [drawing](forklift.py) uses millimetres, +Y up and +X forward.
Its origin is at grade. The truck rolls towards negative right in
[pack coordinates](../../spec/assets.md). Use asset `forklift`.

```sh
blender -b --factory-startup --python-exit-code 1 -P forklift.py -- build/truck
via pack check build/truck/pack.toml
via pack list build/truck/pack.toml
python compare.py build/truck/pack.toml heel cargo axle
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- forklift "$PWD/build/truck"
```

The `truck` drawing owns the cab, controls, battery cover and wheels.
The `mast` pivots at (820, 380, 0). Its inner guide rises half as far as
the carriage. The guide, cylinder, sheaves, chain pins and service loops
follow the lift. The hoses are redrawn at each height.

| Copy | Parts | Triangles | What changes |
| --- | ---: | ---: | --- |
| Close | 896 | 59,948 | Chain pins, deck fasteners, tread blocks and cab controls |
| Play | 675 | 43,364 | Coarser wheels, plain chains and deck boards |
| Far | 225 | 17,348 | Plain tyres, fewer guard bars, simplified cab and mast |

The painted steel, wheels, bent guards, shipping marks and straps are
modeled. Some finishes reuse the [turned map](../../ASSETS.md#craft).
Look at the cab with `forklift-detail`. Each view overwrites the images
in its output folder.

## Change the attachment

```sh
blender -b --factory-startup --python-exit-code 1 -P forklift.py -- build/wide --edit
blender -b --factory-startup --python-exit-code 1 -P forklift.py -- build/drums --edit --swap --drums --steel
python changes.py build/truck build/wide --protect load.brace
BLENDER=blender VIA_BIN=via python -m unittest -v test_forklift
```

- In `carriage`, `--edit` spreads the fork centres from 540 to 690 mm.
  Each blade, hook and lock moves 75 mm outwards. The cab, mast, load
  and three mounts stay fixed.
- `--swap` installs a side shift cylinder and 134 mm blades in place
  of the 108 mm pair. The cylinder is shown centred.
- In `pallet`, `--steel` fits a skid with folded sides and `--drums`
  trades both cases for four drums. Remove all flags to restore.
  The [tests](test_forklift.py) compare the rebuilt files byte for byte.

## Try independently built parts

```sh
blender -b --factory-startup --python-exit-code 1 -P forklift.py -- build/head --part carriage --edit --swap
blender -b --factory-startup --python-exit-code 1 -P forklift.py -- build/load --part pallet --steel --drums
blender -b --factory-startup --python-exit-code 1 -P forklift.py -- build/bay --part rack
blender -b --factory-startup --python-exit-code 1 -P forklift.py -- build/head --check-load build/load
```

These are separate packs with keys `carriage`, `pallet` and `rack`.
Use the views `forklift-carriage`, `forklift-pallet` and `forklift-bay`.
The read-only last command takes the carriage first. Keep each GLB
beside its paired JSON. It checks this drawing's local origins and axes
by placing the heel at X = 1100 mm and the pallet at X = 1170 mm with
parallel axes. Other assets can use Via packs independently.

Rebuild just the pallet with `--part pallet --jam`. It still passes
`via pack check`. Rerun the last command. The stop now reaches 80 mm
above the floor. The seated blade clears it by 6 mm, but the lowered
blade crosses `load.brace` during entry. Omit `--jam` to bring the
stop back to 43 mm. Missing required geometry makes the fit unknown.

## Which stop needs attention first?

Try two raised stops on the same pallet. Run the failures separately.

```sh
blender -b --factory-startup --python-exit-code 1 -P forklift.py -- build/both --jam --stop
blender -b --factory-startup --python-exit-code 1 -P forklift.py -- build/late --stop
```

The first command should report the right blade at −750 mm. Lower
that brace by dropping `--jam`. The left blade now reaches `load.stop`
at −350 mm. Remove `--stop` to finish the repair. Testing the entire
left path before the right used to report the later hit first. Both
blades now advance together in [travel order](CONSTRUCTION.md#which-part-hits-first).

## Follow the transfer

```sh
for pose in approach insert seat lift carry place deposit withdraw; do
  blender -b --factory-startup --python-exit-code 1 -P forklift.py -- "build/$pose" --pose "$pose"
done
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- forklift-pick "$PWD/build/approach" forklift-rack "$PWD/build/deposit" forklift-rack "$PWD/build/withdraw"
```

Read `POSES` from left to right. The first 1,100 mm of travel leaves
18 mm below the deck. Raise the heels to seat the blades, lift 370 mm
and tip the mast back 5° for travel. At the rack, level the mast and
hold the pallet 125 mm above the beams. Set it down at 850 mm, lower
the heels 18 mm and withdraw. The rack and pallet stay put. Add
`--drop` to `--pose deposit` to leave a 30 mm gap under one end.
Restore the height of `rack.beam1` to repair it.

Every complete export checks four bearing samples, a brace clearance
and 23 straight entry poses at 50 mm intervals on the separate modules.
It measures the grouped pose again at each detail level. Both ends of
each beam must meet the prescribed gap. Contact and wheel height use a
0.02 mm tolerance. The [access comparison](CONSTRUCTION.md#can-it-get-there)
explains what these checks can miss. These static models do not establish
continuous motion, handling safety, balance or load capacity.
