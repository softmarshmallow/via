# Tideway No. 8 · twin lift pumps

![Two turquoise scroll pumps with red handwheels between blue and ivory headers, a grated gallery and a numbered switch cabinet](previews/pump.webp)

Trace the blue intake through a reducing neck and scroll to the high
discharge. On the right, move the pump, widen its intake and run a
bypass around its valve. Exchange the drive without moving the pump
again. Both edits leave the west bank and the switch cabinet in place.

## Draw a station

Use the [Craft setup](README.md#make-one) from this directory. The
[drawing](pump.py) uses millimetres with Y up and +Z towards the low
header. The origin sits underneath the centre of the 5.91 × 4.44 m slab.
The castings, bolted rings, clock faces and cabinet number are geometry.
The paints reuse the original [turned finish](../../ASSETS.md#craft).

```sh
blender -b --factory-startup --python-exit-code 1 -P pump.py -- build/pump
via pack check build/pump/pack.toml
via pack list build/pump/pack.toml
python compare.py build/pump/pack.toml intake outlet west east
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- pump "$PWD/build/pump"
```

Open `build/pump/close.glb` or use asset `pump` in its ordinary [pack](../../spec/assets.md).
The pack axes give the inlet at (2760, 1720, 430) and outlet at
(−2760, −1120, 2600) mm in right, front, rise order. The other two
mounts locate the fixed lower flange of each valve.

## Two independent refits

```sh
blender -b --factory-startup --python-exit-code 1 -P pump.py -- build/bypass --edit
blender -b --factory-startup --python-exit-code 1 -P pump.py -- build/powered --swap
python changes.py build/pump build/bypass --protect west.scroll --protect switch.box
python changes.py build/pump build/powered --protect east.scroll
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- pump "$PWD/build/bypass" pump "$PWD/build/powered"
BLENDER=blender python -m unittest -v test_pump
```

- `--edit` moves the east bank 500 mm along the fixed headers. Its
  inlet grows from 266 to 314 mm outside diameter. Follow `r` in
  `bank` through the reducer, bend and sleeve. The scroll retains its
  local shape. The close report lists 229 moved parts, seven of which
  also change shape, and six new parts in the copper bypass.
- `--swap` exchanges the east handwheel and motor for a powered valve
  and a longer drive. The fan and aft foot follow the extra 310 mm of
  casing. Only `east.drive.` and `east.valve.` members change.
- Combine both switches. Omit them to restore. The [test](test_pump.py)
  checks both edit orders by comparing the four outputs, measures all
  four mounts in each copy and expects byte-identical restoration.

| Copy | Parts | Triangles | Author's choice |
| --- | ---: | ---: | --- |
| Close | 890 | 96,132 | 32-sided pipe bends, flange studs and gauge ticks |
| Play | 634 | 57,324 | 20 sides, fewer fins and grate bars, no studs or ticks |
| Far | 230 | 21,436 | 12 sides, solid gallery deck, omit conduit runs and trim |

The viewer uses matched framing. The engine chooses switching distances.

## Catch failed joints and crowded services

Run each command separately. Both should fail before writing a pack.

```sh
blender -b --factory-startup --python-exit-code 1 -P pump.py -- build/lift --lift
blender -b --factory-startup --python-exit-code 1 -P pump.py -- build/foul --edit --crowd
```

`inspect` reads the grouped GLB triangles at every level. Sample four
points per valve end for a 4 ± 0.1 mm gasket allowance and one point
per motor pad for contact within 0.1 mm. A missed surface stops the
check. Lifting one lower face by 12 mm gives a 16 mm gap even with the
correct marker. Restore the flange. Extending the bypass instead leaves
all 16 seal readings intact. Shorten its lateral reach to leave at
least 60 mm to the cabinet. The regular refit gives 65.5 mm including
the bleed fitting and the cabinet canopy. This conservative X allowance
can reject parts separated along another axis.

The same distinction matters on the upper header. A tag centred at
X = 1255 mm occupies the moved tee's station. Its east strap overlaps
the tee by 192 mm along X in the refit. Moving the tag to 380 mm clears
both positions. Keep the drawing's separate side check. Correct joints
alone leave that interaction untested.

## Where the drawing stops

Removing `tube` would repeat the tangent and ring construction for the
inlet, discharge, bypass and cables. The shared [grid](shapes.py) already
owns triangle indexing. This drawing supplies planar right angles, the
plane normal and enough straight stock for the bend radius. It neither
finds a route nor resolves an arbitrary three-dimensional junction.

Branch shells deliberately enter the headers. These static surfaces
do not form a continuous internal bore. The probes establish sampled
fits only. Fluid flow, electrical behaviour, structural loads, operating
clearance for a player and collision are outside the drawing.
