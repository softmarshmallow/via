# The Copper Hour · corner shop

![A gilded clock and copper lanterns above a recessed tea shop entrance with bowed glass displays and red striped blinds](previews/storefront.webp)

A customer steps off the corner, crosses the chequered tiles and
reaches the counter. The clock reads four. Both streets have their
own windows. The hanging cup sign marks the end of the longer run.

## Make the shop

Use the [Craft setup](README.md#make-one) from this directory.

```sh
blender -b --factory-startup --python-exit-code 1 -P storefront.py -- build/storefront
via pack check build/storefront/pack.toml
via pack list build/storefront/pack.toml
python compare.py build/storefront/pack.toml entry till west court east lane
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- storefront "$PWD/build/storefront"
```

Open `close.glb` or use `storefront` in the [pack](../../spec/assets.md).
The pivot is at the centre of the entrance, Y up and +Z towards the street.
The floor slab extends 110 mm below it. The [drawing](storefront.py)
uses millimetres. The central frontage is 2,400 mm wide. Two runs return
at 45° on either side, 4,040 mm to the west and 3,460 mm to the east.
Each bay owns its outer pilaster. The entrance owns the two inner posts.

## Edit a run and change the tenant

```sh
blender -b --factory-startup --python-exit-code 1 -P storefront.py -- build/wider --edit
blender -b --factory-startup --python-exit-code 1 -P storefront.py -- build/stationer --swap
blender -b --factory-startup --python-exit-code 1 -P storefront.py -- build/row --inline
blender -b --factory-startup --python-exit-code 1 -P storefront.py -- build/folded --fold
python changes.py build/storefront build/wider --protect court.glass
python changes.py build/storefront build/stationer --protect west.glass
BLENDER=blender python -m unittest -v test_storefront
```

| Decision | Expected result in all three copies |
| --- | --- |
| Insert a 1,540 mm middle bay with `--edit` | The west end window and blade sign move together. The entrance, court bay and east run stay fixed. Return walls, floor and cornice refit. |
| Exchange the lease with `--swap` | Replace tea tins with ledgers and ink bottles. Recut the gilt lettering and sign, bind blue canvas. Only parts under `.tenant.` can change. |
| Unfold both runs with `--inline` | A straight shop reuses the same display assemblies. The drawing supplies a rectangular floor and a third party wall. |
| Raise the blinds with `--fold` | Shorter canvas sections carry scalloped valances. The trays, glazing and signs stay in place. |

The switches combine. Omit them to restore the original. The [regression](test_storefront.py)
compares its files byte for byte and checks the named positions on every
copy through Via. The play copy reduces the bowed profiles, clock and
stock and omits carved petals and back shelf goods. The far copy keeps
the opening, signs, trays and striped silhouette but drops the tiles,
small trim, interior cabinetry and finish maps. The engine selects copies.

## Break a fit

Run these separately. Each must stop before writing a new pack.

```sh
blender -b --factory-startup --python-exit-code 1 -P storefront.py -- build/lift --edit --lift
blender -b --factory-startup --python-exit-code 1 -P storefront.py -- build/blocked --block
```

- The west tray marker is correct but the delivered tray sits 22 mm
  above the sill. Remove `--lift` to reseat it. Two probes per bay must
  find both surfaces with a gap within 0.01 mm of zero.
- The sample shelf reaches 70 mm into the entrance. Twenty-seven rays
  across the entrance at three heights missed it. Remove `--block`.
  This drawing conservatively reserves a 1.2 m wide and 2.1 m high
  passage for the approach to the counter. Even the axis-aligned bounds
  of each delivered triangle must stay outside it. Angled details that
  actually miss the passage can still fail this rule. Separate downward
  rays check the floor at 162 points, allowing the 4 mm tile height.

## Where the decisions live

Without `wings`, inserting the bay would require moving the outer window,
its tray datum, the contact probes and the end of the room separately.
The [shared frame](CONSTRUCTION.md#carrying-a-rigid-assembly) carries them
from one station. It cannot choose which side owns a shared pilaster or
infer an empty customer aisle. Those choices belong in the drawing.
A successful pack measurement can coexist with an obstructed route.

The model depicts static poses. The roof vent and lanterns are decorative,
and the rear and return walls suit an attached shop. Floor samples leave
intervening surface quality unknown. These checks do not certify collision
shapes, entry from a particular pavement, continuous awning travel or a
player controller.
