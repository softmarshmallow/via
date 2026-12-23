# 10 · What survives a cut?

The [editable rail](../../../../examples/appearance/rail/README.md#cut-turn-and-undo)
starts at 252 × 42 × 18 mm. Each view below uses the exported glTF and
its bound images in Blender 5.3. All 18 packs passed `via pack check`.

![Saw cut, 90 degree turn, closed joint and undo under matched lights](overview.png)

Rotate the right piece, then lay it flat again and move it 3 mm left.
The large chip turns with it. The pieces now meet at X = 100 mm.
The joined rail is 249 mm long. Undo restores the original 252 mm.

## Read the joint

Each panel pairs two straight-on views of X = 86–116 mm. The upper
view shows the saved marks. The lower view shows the bare walnut
along the bottom. The ticks locate the cuts within the 42 mm repeat.

![Three marks become two. The grain jumps from 16 to 19 mm within its repeat and undo brings back the middle mark.](saw.png)

| Observation | Left piece | Right piece |
|---|---:|---:|
| Where the cut planes meet in the assembly | 100 mm | 100 mm |
| Original X in the timber | 100 mm | 103 mm |
| Position in the walnut repeat | 16 mm | 19 mm |
| Adjacent original image column | 399 | 412 |
| Centre of that column in the timber | 99.875 mm | 103.125 mm |

The **3 mm saw loss** is between the cut planes. The nearest pixel
centres are 3.25 mm apart in the blank because each sits 0.125 mm
inside its piece. The [independent reader](check.py) matched the
original columns by comparing the 28-pixel strips in the visible
grain with the wood tile and reading the repeat from the mesh.
Running the grain continuously over the joint would give 16 mm on
both sides and erase the loss.

The saw takes columns 400–411 and the middle mark. The three marks
retain 16, 0 and 32 cream pixels. Undo restores 16, 16 and 32.

## Compare wear and history

![A plain cut compared with active edge wear and a saved fitting seat compared with the same fitting without history](history.png)

**Top row.** A separate cut removes 42 mm, one full repeat. An ordinary
crop gives the correct 840-column front. The departing scratch takes
214 cream pixels with it. Enable a 3 mm strip before the cut and the
cream edge moves from columns 996–1,007 to 828–839. The exposed bottom
strip stays bare. With the rule off, cutting exposes no extra primer.

**Middle and bottom rows.** Move the brass from X = 211 to 80 mm and
change the paint to red. Both cropped models have identical fittings.
Only the saved selection keeps teal. The artist chose a 6 × 20 mm
rectangle covering X = 208–214 and Y = 12–32 mm on the original face.
The trim leaves 2 mm, or 640 of its 1,920 pixels. Without a saved seat
there are zero teal pixels.

A [separate combination check](../../../../examples/appearance/rail/test_rail.py)
mounts the plate at X = 130 mm before the saw cut. It turns with the
right piece and reaches X = 127 mm after closing the gap. A cut through
or past the mounted plate requires moving or removing it first.

## Reproduce the checks

Use the [example environment](../../../../examples/appearance/rail/README.md#make-one)
from the Via root with a fresh output directory. The recorded run
used the local development wheel, Python 3.12.12, Pillow 13.0.0 and
Blender 5.3 Cycles on CPU. The renderer uses the same two lights for
each model. Only the camera and framing change between comparisons.

```sh
out=target/rail-edits
review=docs/reports/appearance/10
python examples/appearance/rail/rail.py "$out/models" --edits
python -m unittest discover -s examples/appearance/rail
python "$review/check.py" "$out/models"
for pack in "$out"/models/*/pack.toml
do
    via pack check "$pack"
done
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python "$review/render.py" -- "$out/models" "$out/views"
```

The [checks](check.py) inspect poses, surface coordinates, bindings,
end images and decoded colours independently of the source records.
Undo rebuilt the marked blank, the full-length worn rail and the original
teal rail byte for byte, including their bindings. The source end images
are reused by choice. No interior rings or new scratches are inferred.

[Measurements](measurements.json) · [Renderer](render.py) · [Six reference vectors and limits](../../../appearance/plan.md#cut-turn-and-reassemble) · [Roadmap](../../../appearance/roadmap.md)
