# Craft · Cinder 4

![Brass crank with two openings above a teal hopper on a walnut hand mill](previews/cinder.webp)

Make a hand mill, lengthen its crank and swap a fitting. The complete drawing
lives in [mill.py](mill.py). The [pack](../../spec/assets.md) takes three
ordinary GLBs. You can use the same contract for independently made models.

[Via Craft](../../docs/charter.md#via-craft) is Via's optional offline authoring layer.
Use the checkout below or [copy these drawings from a wheel](USAGE.md).
The [Python SDK](../../spec/craft.md) supplies the shapes, frames, static export
and inspection. The drawings choose dimensions, finishes and fit requirements.
Start with the [plain Python panel](../../spec/craft.md#1-one-drawing) to make
an object without Blender or this gallery.

Start here for replaceable parts. Then try [Meridian Arc 17](MERIDIAN.md)
for a precision fit or [Rush](RUSH.md) for a woven form. For larger models
try the [cathedral](CATHEDRAL.md), [tourer](TOURER.md), [banyan](BANYAN.md)
or [sailing ship](SHIP.md). To change a form or pose, choose the
[sea hunter](LEVIATHAN.md), [ceremonial coat](REGALIA.md),
[orbital shipyard](SHIPYARD.md) or [locomotive](LOCOMOTIVE.md).
Swing a [double door](DOOR.md), press its lever and check for
[a sign in the swing](DOOR.md#a-stand-in-the-swing).
For [three detail levels](CONSTRUCTION.md#refit-at-three-distances), refit
an [excavator](EXCAVATOR.md), [corner shop](STOREFRONT.md),
[tool kit](POWERKIT.md) or [pump station](PUMP.md).
To check [access](CONSTRUCTION.md#can-it-get-there), turn a [lens](CAMERA.md),
extend a [fire escape](ESCAPE.md), open an [apartment wall](INTERIOR.md)
or lift a [pallet](FORKLIFT.md).
To [redesign a finished object](CONSTRUCTION.md#redesign-a-finished-object),
rebuild a [motorcycle](RACER.md), fit [armour](ARMOUR.md), carve an
[archtop](GUITAR.md) or change a [typewriter keyboard](TYPEWRITER.md).
[Review a construction edit](CONSTRUCTION.md) or try the
[bend and joint checks](CONSTRUCTION.md#sections-and-joint-checks)
and [ordered access and export checks](CONSTRUCTION.md#ordered-access-and-export-checks).
The small [carrier test](#a-copy-with-the-right-plan-and-the-wrong-height) below is
a separate diagnostic fixture.

## Make one

Start in `examples/craft` with [Via](../../docs/install.md), Python 3.12 with NumPy
and Blender on PATH. Only the drawing step needs Blender (tested with 5.3
and its bundled NumPy and mathutils). Godot is optional. The scripts and
[original finish inputs](../../ASSETS.md#craft) travel together. No other
models or precomputed builds are needed.

```sh
blender -b --factory-startup --python-exit-code 1 -P author.py -- build/mill
via pack check build/mill/pack.toml
via pack list build/mill/pack.toml
python compare.py build/mill/pack.toml foot mouth pivot socket hand
via build build/mill/counter.toml --out build/display
```

Open `build/mill/close.glb` directly or use the generated pack with a
world. The last command places one `mill` on a flat counter using
[counter.toml](counter.toml), copied beside the pack. The pack names
`play.glb` and `far.glb` in descending order of detail. Keep the files
available to the reader. The engine chooses when to switch.

## From a blank drawing to a replacement part

Start with one board. In `cabinet`, this draws the case in front elevation
at (0, 59) mm, 129 by 94 mm, with rounded corners. It runs from −63 to
+63 mm in depth with a 2 mm bevel.

```python
yield plate("case", "wood", rect(0, 59, 129, 94, 5), -63, 63, 2, steps=roll)
```

1. Add the drawer in front and turn the punched grilles to face each side.
   In [shapes.py](../../sdk/python/via/craft/shapes.py), `plate` accepts a boundary and separate holes.
   Keep their bevels clear of each other. These drawings use simple contours.
2. Follow the hopper wall down and back up in `hopper`. Each station of
   `turn` is a distance along the axis and a radius, in mm. The drawing
   requests smooth shading where needed. [Finishes](finishes.py) bind the
   shipped colours and maps independently of the profiles.
3. Bend the outline of the lever around its two windows. The mill origin
   is on the foot plane, +Y up, +Z out of the drawer. `mill` sets the
   pivot and places the socket at the selected reach (103–150 mm).
4. Draw the fitting about its **own** origin, where the ferrule meets
   the lever. The local axes match the mill. Reuse the pin and ferrule,
   then choose the dark pear with rings or the walnut barrel with a band.
   To design another grip, start at `fitting` and preserve the seat and
   hand position. The mill adds the socket translation once.

Record the original facts in the output folder. Change the construction,
inspect the differences and restore it without accepting the edit.

```sh
via pack accept build/mill/pack.toml
blender -b --factory-startup --python-exit-code 1 -P author.py -- build/mill --reach 132 --grip barrel
via pack check build/mill/pack.toml
python compare.py build/mill/pack.toml foot mouth pivot socket hand
blender -b --factory-startup --python-exit-code 1 -P author.py -- build/mill
via pack check build/mill/pack.toml
```

The arm grows from 110 to 132 mm. The grip assembly travels 22 mm with
it. The cabinet, hopper and pivot stay fixed. Changing the grip alone
leaves the arm fixed too. Via's asset coordinates are right, front and
rise. Under the default axes the socket moves from (−110, 0, 201) to
(−132, 0, 201) mm. The hand is 23 mm higher.

## Inspect the builds

```sh
blender -b --factory-startup --python-exit-code 1 -P author.py -- build/run --verify
python changes.py build/run/base build/run/long --protect case
python changes.py build/run/long build/run/barrel --level play --protect arm
BLENDER=blender python -m unittest discover -v -s .
godot --path viewer --script capture.gd --rendering-method gl_compatibility --audio-driver Dummy -- "$PWD/build/run/base" "$PWD/build/run/long" "$PWD/build/run/barrel" "$PWD/build/run/undo"
```

The first command saves four versions and demonstrates three expected
rejections. The next two compare the construction before grouping.
A longer arm moves each grip part. Replacing the grip leaves the arm
alone. The tests build afresh, compare individual parts and require
byte-identical GLBs and records on undo. Set `VIA_BIN` to select an
executable for tests and comparison. Without `BLENDER` the carrier
exercise still runs, as do the mesh and record controls if NumPy is
available. With Blender, NumPy and the installed Via wheel the suite
replays all 24 drawings, including the optional review checks.

The optional [viewer](viewer/capture.gd) needs a display (tested with
Godot 4.7). It imports each GLB directly, prepares mipmaps and writes
matched PNGs beside it at all three scales. The numbers are projected
pixels per 260 mm in an orthographic view.

| File | Intended view | Drawing choices | Base parts | Triangles |
| --- | ---: | --- | ---: | ---: |
| close | 620 | Full wall profile, index marks, rolled edges, knurl | 108 | 52,848 |
| play | 180 | Fewer radial steps, simpler bevels, reduced maps, omit index and knurl | 77 | 24,600 |
| far | 54 | Keep selected wall stations, openings and main bands, omit fine fittings, retain two small images | 41 | 10,416 |

At distance the lettering and thin trim lose definition. Judge silhouette
and openings at each size. Still images say little about shimmer, switching
in motion or frame cost.

[Export](export.py) records local geometry, finish name and translation for
each named part before grouping this **static** object by finish. The JSON
beside each GLB includes its SHA-256 and triangle ranges for that build.
Compare part names across edits. Never reuse a triangle index from another
build. A moving crank would need separate movable meshes.

[Fit checks](fit.py) read back the grouped positions and indices in this
writer's fixed mesh frames. Four samples 4.5 mm off the pin axis require
both bearing faces at the socket plane within 0.01 mm. A hollow seat
fails even when the marker survives. Six samples over the lip require
9 mm clearance with the same tolerance (11 mm here, −7 mm with the
deliberately lowered bridge). Raising the bridge 100 mm puts it beyond
the 160–240 mm sample window. That distance is unknown. Rays check both window centres and the
feed down to the insert at 116 mm. These samples leave the space between
rays, strength, arbitrary imports and moving clearances unverified.

### Inspect competing draw surfaces

After making the mill, use a [development wheel](../../docs/distribution.md#local-wheel-development)
containing both `via.craft` and `via.library("review.surfaces")`.
The published 1.0.0a2 wheel has the review library alone.

```sh
python surfaces.py build/mill
python surfaces.py build/mill --level play --limit 2
```

Use any of the 24 drawing folders and a level it actually exports.
Keep the GLB and its matching JSON together. Start with `same.groups`
in the report. Find the two named parts, inspect the witness and
decide whether both finishes can draw together. Read `opposed`
separately. The [measurement and its limits](CONSTRUCTION.md#what-a-surface-count-means)
explain why a count alone cannot settle a visible defect. This read-only
command is optional. It changes no model or pack check.

## A copy with the right plan and the wrong height

[Carrier](carrier.py) draws a short open-ended grip. Only `mount_grip`
is required. The close copy also carries cosmetic `mount_trim`.
The two marked comparisons below should stop with a diagnostic.

```sh
python carrier.py build/carrier
via pack accept build/carrier/pack.toml
python compare.py build/carrier/pack.toml grip
python carrier.py build/carrier --lift 30
via pack check build/carrier/pack.toml
python compare.py build/carrier/pack.toml grip  # expect +30 mm rise
python carrier.py build/carrier --missing
python compare.py build/carrier/pack.toml grip  # expect unknown
python carrier.py build/carrier
python compare.py build/carrier/pack.toml grip
```

The three parent heights are 0, 100 and 200 mm. The local marker heights
are 206, 106 and 6 mm. All three resolve to 206 mm. Lifting the middle
parent leaves its local marker unchanged and moves its top to 236 mm.
The accepted pack reports `asset.remodelled` and `asset.untextured` as
information. The plan bounds and origin pivot still agree. Under
[assets §3.3](../../spec/assets.md#33-lower-detail-copies) the main
model supplies the mount facts.

[Compare](compare.py) asks `via pack list` to measure **each file as a
main model**. It compares required positions, including rise, after Via
resolves the node hierarchy and rounds to millimetres. Allow zero further
difference. An absent required marker is unknown and stops the comparison.
This exercise covers static translations, default axes, unit scale and
a shared origin pivot in these single-asset packs. It rejects alternative
pack settings. Rotated or scaled hierarchies, skinning, attachment direction
and submillimetre agreement are outside the demonstrated check.

## Why an example

[Challenge 142](../../docs/challenges.md) concerns the second edit.
Applying [doctrine §4](../../docs/doctrine.md), the existing asset and
instance already express the handoff. Remove the local fitting frame and
each pin, ring and button must account for reach. Remove the comparison and
the 30 mm lift has no position diagnostic. Remove the face samples and
the hollow seat keeps its marker. All three checks depend on decisions the
maker supplies. Ordinary functions and the existing measurements suffice.

The maker owns shape, protected joints and simplifications. Via carries
pack facts and changes to them (R30, R75). A meeting of instance mounts
(R76) answers a different question from bearing on finished faces (R81).
The engine owns motion and display. [Challenge 156](../../docs/challenges.md)
shares the arithmetic and the construction record through `via.craft`.
The mill's bearing decision stays in [fit.py](fit.py). A supplied model
can enter the same pack with no drawing or record.


## Reproduce the gallery

Run from this folder. Use Blender 5.3 with its bundled Python and a
displayed Godot 4.7 session. These optional tools stay outside Via.
[Preview](viewer/preview.gd) imports the actual GLBs and uses the
[inspection studio](viewer/capture.gd) with fixed cameras.
No post-processing tool or downloaded input is needed.

```sh
blender -b --factory-startup --python-exit-code 1 -P author.py -- build/cinder
blender -b --factory-startup --python-exit-code 1 -P meridian.py -- build/meridian
blender -b --factory-startup --python-exit-code 1 -P rush.py -- build/rush
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- cinder "$PWD/build/cinder" meridian "$PWD/build/meridian" rush "$PWD/build/rush"
```

For the remaining drawings, start with the commands below. Add
`--edit` after the output directory to change the construction. Omit
it to restore the original. To compare two versions, use different
folders and pass the same drawing name before each folder to the viewer.

```sh
for name in cathedral tourer banyan ship; do
  blender -b --factory-startup --python-exit-code 1 -P "$name.py" -- "build/$name"
  via pack check "build/$name/pack.toml"
done
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- cathedral "$PWD/build/cathedral" tourer "$PWD/build/tourer" banyan "$PWD/build/banyan" ship "$PWD/build/ship"

for name in leviathan regalia shipyard locomotive door; do
  blender -b --factory-startup --python-exit-code 1 -P "$name.py" -- "build/$name"
  via pack check "build/$name/pack.toml"
done
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- leviathan "$PWD/build/leviathan" regalia "$PWD/build/regalia" shipyard "$PWD/build/shipyard" locomotive "$PWD/build/locomotive"
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- door "$PWD/build/door"
for name in excavator storefront powerkit pump; do
  blender -b --factory-startup --python-exit-code 1 -P "$name.py" -- "build/$name"
  via pack check "build/$name/pack.toml"
done
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- excavator "$PWD/build/excavator" storefront "$PWD/build/storefront" powerkit "$PWD/build/powerkit" pump "$PWD/build/pump"

for name in camera escape forklift; do
  blender -b --factory-startup --python-exit-code 1 -P "$name.py" -- "build/$name"
  via pack check "build/$name/pack.toml"
done
# For the apartment card, use the broken corner. Drop --swap for the intact room.
blender -b --factory-startup --python-exit-code 1 -P interior.py -- build/interior --swap
via pack check build/interior/pack.toml
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- camera "$PWD/build/camera" escape "$PWD/build/escape" interior "$PWD/build/interior" forklift "$PWD/build/forklift"

for name in racer armour guitar typewriter; do
  blender -b --factory-startup --python-exit-code 1 -P "$name.py" -- "build/$name"
  via pack check "build/$name/pack.toml"
done
godot --path viewer --script preview.gd --rendering-method gl_compatibility --audio-driver Dummy -- racer "$PWD/build/racer" armour "$PWD/build/armour" guitar "$PWD/build/guitar" typewriter "$PWD/build/typewriter"
```

For the last twelve drawings, append `-detail` to a camera name to
inspect one joint or feature. For example, use `pump-detail` with
the same folder. This overwrites that folder's close images. Copy
the GLB to a second folder first to keep both views. For longer
assemblies use `excavator-wide`, `storefront-wide` or `storefront-row`.
The separate Kiln tool cameras are `hammer` and `impact`.

For the last four drawings, use `--explode` in a separate build folder
and append `-explode` to the view name. These static arrangements omit
mounts and fitting checks. Use `racer-wide` and `typewriter-wide` to keep
the longer models in frame for matched comparisons. The guitar camera
turns about its viewing axis so that the neck fits on the diagonal.
The model keeps its own upright frame.

Each output folder contains a 960 × 840 `close.webp` and a separately
rendered 320 × 280 `close-card.webp`. Review both at actual size. Keep
both in [previews](previews) under the drawing name, for example
[`cinder.webp`](previews/cinder.webp) and [`cinder-card.webp`](previews/cinder-card.webp).
Keep each command's drawing order for comparisons. Changing the capture
sequence or graphics driver can change the pixels. The viewer also renders
available detail copies at the same framing.

To use a pack, keep the exported folder together. The counter world in
the first example shows the two references to change. Set `pack` to the
relative path of the new `pack.toml` and `instance.display.asset` to
`rush` or `meridian`. Rush stands on its foot. Meridian is drawn about
its spindle, so read the pivot note in its guide before placing it.

The three small props share the plate and turning operations, static writer
and triangle readback. Otherwise each would have to repeat the mesh
grouping, face ranges and pack layout. The sweep, casting repair and
fitting decisions stay with their drawings ([challenge 143](../../docs/challenges.md)).
No part of the viewer chooses an engine's switching policy.


## From a fitting to a building

The [four larger drawings](../README.md#work-at-a-larger-scale) use the
same static writer and read back the delivered triangles. Each owns its
palette, dimensions and fit tests. Removing that shared path would repeat
the pack layout, material bindings and mapping back to named parts four
times. Sharing a clearance rule would confuse an intentional stone inset
with a gap under a roof fitting ([challenge 144](../../docs/challenges.md)).

The preview scales a temporary copy to the studio's shadow range. The GLBs
keep their actual metres. For a placement exercise, copy [counter.toml](counter.toml)
beside a new pack, use the drawing name as the asset key, set the extent to
`[0, 0, 200, 200]`, resolution to `1` and the instance position to
`[100, 100]`. Read each drawing's origin before choosing a surface height.
These are detailed static inspection models. Choose collision shapes,
distance copies, animation and performance budgets for the intended scene.
