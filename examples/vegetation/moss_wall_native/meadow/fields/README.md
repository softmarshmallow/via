# Meadow field recipe

The demo ships with `../fields.png`. Only regeneration needs Via, NumPy and Pillow.
From the Via checkout root, with a debug CLI built, run

```sh
python3 examples/vegetation/moss_wall_native/meadow/fields/bake.py
python3 examples/vegetation/moss_wall_native/meadow/fields/bake.py --check
```

For another checkout, pass `--via /path/to/via --lib /path/to/lib`.
The script builds the self-contained world in a temporary directory and reads
the scalar arrays listed in Via's build manifest. The PNG stores linear data.
Sample without sRGB decoding or repeat. Its 257 posts on each axis span
−16 to +16 metres inclusive in 0.125 m increments. Via east and north
map to Godot X and −Z. The exporter reverses rows, so texel (0, 0) is
Godot (X, Z) = (−16, −16). Use `uv = ((xz + 16.0) * 8.0 + 0.5) / 257.0`
for normalized texture sampling.

| Channel | Via field | Meaning |
| --- | --- | --- |
| R | cover | Grass density multiplier, tagged for Via vegetation consumers |
| G | pigment | World-fixed colour variation, independent of cover and wear |
| B | wear | Soil exposure, strongest in the centre of the walk |
| A | — | Always 255 |

Edit the footpath points in metres or add another building-library footpath.
Distance to the nearest path drives the union of worn areas. Two noise scales
roughen the verge. The separate pigment seed changes colour without moving
the path or changing cover. The check compares the committed pixels, builds
with one and four threads in separate stores, checks the path and outer edges,
then changes the pigment seed and adds a spur in temporary variants.
