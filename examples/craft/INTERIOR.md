# The Cartographer’s Room

![A jade apartment with a broken plaster corner, exposed timber laths, brass pipes, a writing desk and a tall fanlight](previews/interior.webp)

Strip the plaster to find the studs. Fit a doorway between the services,
or break the corner through both walls. Look past the torn edge to see
the copper riser. On the opposite wall, lift out a complete window to
use in another room.

## Make the cutaway

Start in `examples/craft` with the [Craft setup](README.md#make-one).
The [drawing](interior.py) uses millimetres, +Y up and +Z into the room.
The floor spans 4.8 × 3.42 m and the head plate reaches 3.33 m.

```sh
blender -b --factory-startup --python-exit-code 1 -P interior.py -- build/interior --swap
via pack check build/interior/pack.toml
via pack list build/interior/pack.toml
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- interior "$PWD/build/interior"
```

Open `build/interior/close.glb` or select asset `interior` in the
[pack](../../spec/assets.md). Try the `interior-detail` view for a closer
look at the tear. Each capture writes into the supplied folder.

## Change the construction

```sh
blender -b --factory-startup --python-exit-code 1 -P interior.py -- build/intact
blender -b --factory-startup --python-exit-code 1 -P interior.py -- build/peel --strip
blender -b --factory-startup --python-exit-code 1 -P interior.py -- build/cut --edit
blender -b --factory-startup --python-exit-code 1 -P interior.py -- build/window --sash
python changes.py build/intact build/interior --protect desk.top
python changes.py build/intact build/cut --level far --protect supply.hot
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- interior-sash "$PWD/build/window"
BLENDER=blender VIA_BIN=via python -m unittest -v test_interior
```

| State | Construction decision | What to look for |
| --- | --- | --- |
| Intact | Two plaster faces enclose laths, studs and a waste pipe | Repeating block prints stop at the switch and pipes |
| `--strip` | Punch the `PEEL` outline through the finish and undercoat only | A thin chalk lip around the opening and continuous boarding behind |
| `--edit` | Shorten the uprights, cut every layer and fit the lintel | Skirting stops at the trim. The riser stays to the right |
| `--swap` | Draw both tears from `EDGE`, then vary the reach of each layer | Splinters, hanging cable, broken pipe, exposed stud ends and debris |
| `--sash` | Draw the same fanlight in its own frame as asset `fanlight` | Sill, case, glazing and radial bars travel together |

Follow `wall` from the rear coat to the face, then the framing.
Move one interior point of `EDGE` to change the silhouette. Each lath
keeps its name by height as its end changes. A broken stud keeps its
lower owner and gains a separate crown. The drawing leaves the desk,
heating lines, switch and fanlight alone. Removing all flags rebuilds
the intact room. These are independent static choices.

The window mount starts at (0, 840, 0) mm. A 90° turn around +Y and a
translation of (−2400, 0, 1710) mm put it on the west wall. These
are drawing coordinates. The pack reports the placed window at
(2.4, 1.71) m in plan with a rise of 0.84 m. The lamp,
landscape, compass rug and book covers use modeled detail and the
[existing finish inputs](../../ASSETS.md#craft).

## Check the result

The breached room has 61,352 triangles up close, 46,914 at play
distance and 25,576 in the far copy. Play simplifies the ornaments
and trim. Far drops the wall prints and doubles the lath pitch from
49 to 98 mm. The tear, doorway when selected, and window remain.
The engine chooses when to change copies.

[The regression](test_interior.py) checks the packs, compares owners
and mounts at each level and restores the intact files byte for byte.
With NumPy in the test interpreter it also compares every exported
window triangle in the two frames within 0.001 mm. The drawing itself
checks the delivered triangles before writing any pack.

* Probe the sill under both sides of the case and the head plate above
  the stud at x = 1190 mm. Allow 0.1 mm at each seat. Try `--missing`
  to lose the sill or `--swap --stump` to lose the far stud crown.
* Reserve 800 × 2,000 mm through the passage, from 24 mm above the floor.
  `--edit --block` leaves a lath across it in the far copy.
* Check a box through each side of the breach at mid-height.
  `--swap --patch` puts plaster across the return in the play copy.
  A ray also checks the first exposed face at a selected lath.

These are local witnesses. Triangle bounds can over-report a tilted
face near a box. The probes establish neither continuous support nor
structural strength. Fragments are posed by hand and may intersect.
Collision, walkability, dynamic destruction and the timing of swaps
stay with the game.

## What carries over

One shared frame keeps the insert, its mount and its seat probes
together. Removing it would duplicate the quarter turn across all
three. A paired export record keeps the original owners visible after
grouping by finish. A pack check alone cannot tell that a distant
lath blocks a passage or that a stud end was lost.

The shape of a tear, how much lath survives and which pieces may
disappear depend on this wall. Two local opening checks and explicit
layer outlines suffice here. General fracture rules would need evidence
from other constructions, especially angled openings where a box test
can reject a valid cut.
