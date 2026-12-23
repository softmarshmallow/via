# 09 · Change the finish on one rail

The [standalone example](../../../../examples/appearance/rail/README.md)
exports five ordinary models. Each uses the same 252 × 42 × 18 mm blank.
The two views below come from the exported files in Blender 5.3 with
fixed lighting. Read each comparison from top to bottom.

![Teal over walnut, red over walnut, ash replacing the walnut and a new pair of damage masks](rails.png)

**Look at the centre chip.** First its surround turns red. The cream rim
and the wood stay put. Ash then replaces the walnut inside the chip and
along the bare bottom strip. Only the fourth rail changes the marks.
The small dark right end still belongs to the original drawing.

![Two close views with identical scratches and different wood sections at the right end](ends.png)

**Only the right end changes here.** The artist supplies each section.
This demonstrates independent binding. It makes no claim that the rings
continue into an inferred interior. The scratches and chips change opaque
colour only. The mesh is flat there and roughness stays at 0.68.

## Check the files

The [independent reader](check.py) follows the triangles, texture
coordinates, samplers and material bindings on all six sides. It assembles
an expected front from the original PNGs with Pillow, without Via.
All **1,108,800** decoded pixels across the 20 bound images agreed.
The five glTF files were byte-identical. All five packs passed
`via pack check`. Rebuilding into a second directory reproduced all
35 files byte for byte on this machine.

| Change from previous row | Front pixels changed | Right end pixels changed |
|---|---:|---:|
| 01 · Original teal and walnut | — | — |
| 02 · Retint the top coat | 135,568 | 0 |
| 03 · Substitute ash | 30,111 | 0 |
| 04 · Replace both masks | 15,697 | 0 |
| 05 · Supply the ash section | 0 | 12,096 |

The first masks overlap at **1,887** pixels and the replacements at
**2,722**. Wood won every overlap. In a separate run, changing only the
undercoat to `#F5DFBC` changed exactly 3,665 exposed primer pixels.

**What the selections buy.** Set the original top colour to `#7C4524`.
That brown also occurs at 105 exposed walnut pixels in this drawing.
Replacing matching pixels in a flattened image would recolour all 105.
The recipe left them alone. A simple image is sufficient for viewing
or for a maker who already has the right selections. The game receives
ordinary images in either case.

## Repeat

Run from the Via root with the [example environment](../../../../examples/appearance/rail/README.md#make-one).
The recorded run used Python 3.12.12, the local development wheel,
Pillow 13.0.0 and Cycles on CPU. The comparison uses 32 samples,
an orthographic camera and Blender's Standard display transform.

```sh
out=target/rail-review
src=examples/appearance/rail
review=docs/reports/appearance/09
python "$src/rail.py" "$out/models" --compare
python "$review/check.py" "$src/art" "$out/models"
for state in start paint wood damage end
do
    via pack check "$out/models/$state/pack.toml"
done
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python "$review/render.py" -- "$out/models" "$out/views"
```

The [measurements](measurements.json) describe source pixels and bindings.
The [renderer](render.py) shows the result under lighting. These are separate
checks. The [roadmap](../../../appearance/roadmap.md) keeps recuts, artist
trials and Godot acceptance separate.
