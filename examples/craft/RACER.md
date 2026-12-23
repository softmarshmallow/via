# Oriole 62 · Café racer

![Vermilion café racer with scalloped tank, cream number plate, laced wheels and twin upswept pipes](previews/racer.webp)

Make a longer tank for the road twin, then rebuild it as a scrambler.
Keep the engine, cradle and a rider's choice of side luggage through
the conversion. The [drawing](racer.py) works in millimetres. The
origin sits on the ground halfway between the road axles, +X forward,
+Y up, +Z towards the exhausts.

## Make the road twin

Use the [Craft setup](README.md#make-one) from this directory.

```sh
blender -b --factory-startup --python-exit-code 1 -P racer.py -- build/racer
via pack check build/racer/pack.toml
via pack list build/racer/pack.toml
python compare.py build/racer/pack.toml front rear crank saddle guard lamp
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- racer "$PWD/build/racer"
```

Open `close.glb` directly or use `racer` from the [pack](../../spec/assets.md).
The road front axle sits at (690, 310, 0) in the drawing. With the
pack's default axes that gives −690 mm right, 0 front and 310 rise.

| Road copy | Parts | Triangles | Construction |
| --- | ---: | ---: | --- |
| Close | 843 | 232,864 | Grooved shoulders, 40 spokes per wheel with heads and ferrules, drilled discs, bright edges on the cooling fins |
| Play | 622 | 125,144 | Smooth tyre shoulders, fewer drillings and fins, retain both rows of spokes |
| Far | 291 | 55,308 | Twenty heavier spokes per wheel, plain seat and pads, retain open silencers and pierced numerals |

These are authored static copies. Inspect the thin spokes and bright
trim in motion before choosing distances or reusing the distant copy
in a crowd.

## Fit three changes

```sh
blender -b --factory-startup --python-exit-code 1 -P racer.py -- build/long --edit
blender -b --factory-startup --python-exit-code 1 -P racer.py -- build/bag --custom
blender -b --factory-startup --python-exit-code 1 -P racer.py -- build/trail --custom --edit --swap
python changes.py build/racer build/long --protect motor.crank
python changes.py build/bag build/trail --protect side.1.wallet --protect side.-1.roundel
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- racer-wide "$PWD/build/racer" racer-wide "$PWD/build/trail"
BLENDER=blender python -m unittest -v test_racer
```

- **Length.** Move the tank's rear station from −125 to −245 mm in
  `draw`. Keep its nose at 345. The saddle yields 120 mm. In `tank`,
  sample the same shaped surface for the shell, knee pads, cream flashes
  and wing badges. A badge at 61.6% along the shell moves back 46.08 mm.
  Only tank and saddle parts change, 51 names in the close copy.
- **Luggage.** In `sides`, exchange the +Z number plate for a buckled
  wallet. The opposite plate stays on. The [test](test_racer.py)
  protects both sides through the next edit at every level.
- **Conversion.** Use `--swap` alone or with either change. Fit a
  shallower tank, longer seat, high bars, caged light, raised pipes
  and pierced heat shield. The front tyre grows from 620 to 700 mm in
  diameter. The wheelbase grows from 1,380 to 1,500 mm. The fork takes
  its angle from the new axle and fixed headstock. The combined change
  from the short tank with luggage leaves 503 close parts untouched.
  Omit all switches to restore the road twin.

For a closer view use `racer-detail`. To separate the ten service
groups, build with `--explode` and view with `racer-explode`. Only
translations change. The separated copy omits mounts and skips fit
checks. It is for inspection only.

## A good gap can still hide a collision

Run these failures separately. Each should stop before writing a pack.

```sh
blender -b --factory-startup --python-exit-code 1 -P racer.py -- build/low --misfit
blender -b --factory-startup --python-exit-code 1 -P racer.py -- build/hit --swap --low-lamp
```

The drawing checks the lowest vertex of each delivered tyre against
ground within 0.01 mm. It [samples](CONSTRUCTION.md#sections-and-joint-checks)
from tyre crown to guard along +Y above the front axle. Require
24 ± 0.02 mm on the road twin and 48 ± 0.02 mm on the scrambler.
Missing surfaces leave the gap unknown. Lowering the road guard
28 mm leaves its marker in place but measures −4 mm. Remove
`--misfit` to reseat it.

With the lamp left down, the scrambler still measures 48 mm.
A separate triangle check catches `front.guard` crossing `lamp.band`
in the far copy. Omit `--low-lamp` to raise the light. The drawing
chooses six pairs for this check, comparing the tyre and guard with
three lamp parts in the displayed pose. Other parts interpenetrate
as static scenery. For instance, the road guard edges enter the rubber
fork boots. Static measurements cannot establish suspension travel,
steering clearance, rider fit, strength or safe operation.

## Inspect the short tank

Build with `--swap` alone as well as the longer conversion. The short
scrambler exposed two folds in the narrow gold stripes near the shoulder.
In `tank`, changing the three cross samples of `"rule"` back to eleven
reproduces them on the close copy. The [test](test_racer.py) compares
each stripe triangle with its smooth shading normals on close and play.
Far omits the stripes. A deliberate back can share its front's normals,
so this artistic check belongs to these two strips. The writer separately
[preserves the maker's winding](CONSTRUCTION.md#preserve-a-face-through-export).
