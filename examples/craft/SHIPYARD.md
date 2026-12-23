# Orris orbital shipyard

![Two habitat wheels and blue radiators behind a half-plated courier held between four orange cranes](previews/shipyard.webp)

Slip a new span into an orbital shipyard without taking the courier
off its stands. Its open flank exposes the pressure tube, fuel lines
and frames. Follow the two feet down to the yellow shoes. They have to
stay seated through a change of pose.

## Build and inspect

Use the [Craft setup](README.md#make-one) from `examples/craft`. The
[drawing](shipyard.py) produces one static inspection model. The tile,
metal and cell colours share the existing [turned finish](../../ASSETS.md#craft).
The window strips, cooling fins and antenna clusters are geometry.

```sh
blender -b --factory-startup --python-exit-code 1 -P shipyard.py -- build/yard
via pack check build/yard/pack.toml
via pack list build/yard/pack.toml
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- shipyard "$PWD/build/yard"
```

Open `close.glb` directly or use `shipyard` from the generated [pack](../../spec/assets.md).
The axle runs along model +X. The pivot is the hub of the larger wheel.
Under the default pack axes the aft receiver is 300 m right and the end
of the slip is 1,300 m left. Leave space below the pivot.

## Exchange the production bay

```sh
blender -b --factory-startup --python-exit-code 1 -P shipyard.py -- build/refit --edit
via pack check build/refit/pack.toml
python changes.py build/yard build/refit --protect home.outer.track --protect hub.axle
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- shipyard "$PWD/build/refit"
BLENDER=blender python -m unittest -v test_shipyard
```

Compare the two `close.webp` views. The white tanks give way to red furnaces.
An extra 160 m of truss takes the journal from 430 m to 590 m. The loaded
slip rolls −54° about X. The wheels, axle and radiator banks remain fixed.
Remove `--edit` to restore the original. The [test](test_shipyard.py) checks
the protected parts, all four mounts, the carried triangles and byte equality
on restoration.

The station numbers in `STATIONS` are local to the unextended dock.
`supports` locates each pair of cranes at its station. `carry` rolls the
slip, courier and cranes together and applies the extension once. Without
that outer transformation, the runway, supports and ferry would each have
to reproduce the journal movement. Try changing the length in `draw`.
`insert` derives the new centre web and the cuts for both sets of braces.

## Break the fit

Both commands should stop before writing the model.

```sh
blender -b --factory-startup --python-exit-code 1 -P shipyard.py -- build/loose --edit --unseat
blender -b --factory-startup --python-exit-code 1 -P shipyard.py -- build/foul --edit --overreach
```

* `--unseat` leaves the second foot 430 mm high even though its mount is
  correct. Lower it onto the shoe. At each station, `inspect` tests the
  exported faces 8 m either side of centre along both local X and Z.
  The four gaps and the shoe's distance from the intended bearing
  plane 70 m below the axis must be within 0.5 mm. A missed face leaves
  the fit unknown.
* `--overreach` drives the near torch through `ferry.seal1`. Retract the
  clamp. The drawing checks triangle crossings between the courier and
  dock except the inserted feet, and between the workshop and cooling
  booms. Those checks caught a fairing through a claw and a feed through
  the tank bank during authoring. The booms now attach behind the shop.

## What a rotation costs

The [construction report](CONSTRUCTION.md) records translation separately.
The writer bakes orientation into the local points and normals. Thus all
503 parts riding the dock report `reshaped` and `reshaded`. Set the refit
angle in `draw` to zero and repeat the comparison. The same 503 parts now
only move. Restore −54° before running the test.

To tell the two cases apart, the test removes the **declared** extension
and roll from each delivered triangle. The indexed corners must agree
within 0.15 mm per coordinate for this kilometre-scale float32 export.
This works because each carried part keeps its identity and triangle
order. A retessellation would need different evidence.

On one Blender 5.3 run the rolled seat samples gave positive gaps of
0.002 to 0.006 mm. An intersection test alone could miss those seats.
The allowance belongs to this drawing. These static checks cannot
establish full support, containment, motion between poses or load capacity.
The pack carries mount positions. It does not reconstruct the crane hierarchy.
