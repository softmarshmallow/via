# Relay 12 · switchback fire escape

![Yellow handrails trace two flights past factory windows, a clock and an orange door, with a caged ladder hanging over the alley](previews/escape.webp)

Take the steps from the lower red door to the clock and back up the
wall. Insert a rest halfway along the return. The upper landing and
doorway must follow while the first flight, ladder and turn stay put.
Then try a taller building and a left-handed approach.

## Draw one wall and a loose flight

Use the [Craft setup](README.md#make-one) from this directory. The
[drawing](escape.py) uses millimetres with Y up and +Z out from the
building. The numbered plaque, running bond, opening lights and folded
channels are geometry. The metal reuses the [turned finish](../../ASSETS.md#craft).

```sh
blender -b --factory-startup --python-exit-code 1 -P escape.py -- build/escape
via pack check build/escape/pack.toml
via pack list build/escape/pack.toml
python compare.py build/escape/pack.toml foot head porch turn exit
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- escape "$PWD/build/escape"
blender -b --factory-startup --python-exit-code 1 -P escape.py -- build/flight --flight
python compare.py build/flight/pack.toml foot head
```

Open either `close.glb` or use asset `escape` or `flight` in its
[pack](../../spec/assets.md). The loose first flight keeps the building's
origin at grade. Its foot is 2,400 mm up. The two mounts in pack
coordinates (right, front, rise) are (1400, 1930, 2400) and
(−1400, 1930, 4200) mm. The complete assembly adds the three landing
crossings, 8 mm above their grate decks.

| Wall copy | Parts | Triangles | Construction |
| --- | ---: | ---: | --- |
| Close | 3,078 | 98,152 | Rivets, full brick courses, open grates, rail sockets and pickets |
| Play | 1,468 | 50,544 | Fewer brick faces and bars, omit studs and post flanges |
| Far | 634 | 21,600 | Keep open grates, handrails, ladder cage and cantilevers, drop pickets and brick courses |

## Refit the assembly

```sh
blender -b --factory-startup --python-exit-code 1 -P escape.py -- build/rest --edit
blender -b --factory-startup --python-exit-code 1 -P escape.py -- build/foundry --swap
blender -b --factory-startup --python-exit-code 1 -P escape.py -- build/works --works
blender -b --factory-startup --python-exit-code 1 -P escape.py -- build/retracted --stow
python changes.py build/escape build/rest --protect first.step6.spine
python changes.py build/escape build/retracted
BLENDER=blender python -m unittest -v test_escape
```

- Follow `route` through `flight` and `platforms`. Ten 280 mm treads
  span each climb. Inserting 1,120 mm after five return steps moves
  the last five and the exit by −1,120 mm in drawing X. The new
  `rest` mount marks the middle. The door, bed and brick cutback
  move along the wall.
- Exchange has a 180 mm rise and a wall at Z = −335 mm. Foundry raises
  each step to 198 mm and recesses its wall to −640 mm. Works reverses
  the approach at −472 mm. Refit the brackets, grips and thresholds
  to the wall while holding the grate depths fixed.
- Stowing the ladder raises just its two sliding rails and six rungs
  by 1,200 mm. Draw rungs at local zero before translating them.
  Baking the position into their vertices reports a change of shape.
- Omit all switches to restore. The [tests](test_escape.py) compare all
  files byte for byte and check the loose flight against every first
  flight part before grouping at all three levels.

## Test the delivered structure

Try each fault separately. All three must stop before export.

```sh
blender -b --factory-startup --python-exit-code 1 -P escape.py -- build/loose --loose
blender -b --factory-startup --python-exit-code 1 -P escape.py -- build/short --short
blender -b --factory-startup --python-exit-code 1 -P escape.py -- build/low --low
```

`inspect` reads the grouped GLB triangles at each level. Sample two
contacts per shoe on the six cantilevers and check the grip end centres
of each flight against their joins within 0.1 mm. The cap check relies
on this drawing's [spar](shapes.py) end triangles. The loose turn shoe
misses its bed by 72 mm. Pull it back. The short grip stops 532.6 mm
early. Extend it to the specified join. The duct over the sixth tread
leaves 1,860 mm of the requested 2,050 mm. Raise it.

With NumPy and the Python distribution of Via installed, check between
the 29 foot and overhead samples as well. The host test skips without
`libvia` or NumPy.

```sh
python escape.py build/escape --review
python escape.py build/rest --review
```

The drawing converts the delivered parts to integer millimetres and
calls `via.library("review.geometry").clearance` for seven straight
segments, nine with the rest. Follow a 520 mm wide strip up the two
climbs and across the turn. Test for overhead obstructions and centre
support on the grate spines and crossing plates. The sloped line sits
10 mm above the nominal climb. Allow one riser of support deviation on
a slope and 12 mm on flats. Tread fittings are excluded as obstacles.
The [regression](test_escape.py) moves a service lip between two sample
points and removes a bearing strip separately. Expect a headroom
failure and a support failure respectively.

Removing the local route would repeat the split, hand and setback
decisions in the steps, beams, rails and landing positions. Via already
provides the triangle query. The drawing still has to identify the
bearing members, group the obstructions and choose the allowances.
A solid grate and one with a narrow centre strip can give the same
support result. Full foot contact, a structural load path and building
safety remain unproven. The route stops on the decks beside closed
doors. Ladder travel, player collision and detail switching belong to
the host.
