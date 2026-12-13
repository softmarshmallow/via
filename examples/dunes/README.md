# Dunes on a gravel plain

The three columns use the same 256 × 256 m gravel bed and a broad crest. Start with isolated
wind-shaped crescents (barchans), widen them into connected ridges by increasing
sand supply, then return to low supply and turn the wind. Wind bearings point
in the direction the sand travels. Supply is a dimensionless shape control.

| Left to right | Supply | Wind toward | Bare gravel | Thin sand (0–6 cm, excludes bare) | Sand deeper than 0.5 m | Connected patches deeper than 0.5 m |
|---|---:|---|---:|---:|---:|---:|
| Low | 0.18 | East | 40.1% | 25.5% | 28.6% | 14 |
| Higher | 0.65 | East | 18.3% | 21.0% | 53.0% | 6 |
| Turned | 0.18 | North | 36.1% | 30.4% | 28.1% | 13 |

![North-up plans above and fixed ground-level views below, in the order low, higher and turned](review/comparison.jpg)

The upper row is orthographic and north is up. In the left column, look for
two horn tips pointing right with gravel between them. In the middle, several
neighbours share a low saddle. On the right the tips point up. The lower row
uses the same 45 mm lens at (80, 190) m, 1.68 m above bare gravel, looking
southwest. About 35 m straight ahead, at (58.5, 162.5) m, the measured sand
thickness is 0.00, 2.85 and 0.58 m respectively. The low and turned crops
intersect different portions of dunes at their borders.

At the foot of each dune, centimetres of sand spread over some of the gravel
and leave other patches exposed. Turning the wind also changes the alignment of
these deposits. In the low-supply view, 77 of the 641 terrain samples within
the first 20 m of the viewing wedge carry a deposit under 6 cm deep. The sharp control has
128 such posts in the same wedge.

![View across a dune shoulder. Left to right: low supply, higher supply, rotated wind](review/shoulder-comparison.jpg)

The shoulder camera stands at (132, 90) m on the plan, 2.50 m above the
original sharp surface. Its world position is locked across all three renders.
It looks 7° west of north, pitched 4° down, through a 49 mm lens on a 36 mm
sensor. Compare how much ground is visible between the near crest and the
next dune. The reference for this composition is [Daniel Mayer's photograph
from a dune ridge at Mesquite Flat](https://commons.wikimedia.org/wiki/File:Mesquite_Sand_Dunes.JPG).
The distant mountains in the photograph lie outside the scope of this 256 m study.

## Crossing the crest

The fourth build, `sharp`, uses the low-supply recipe with
`brink_offset_ratio=0`. The other three use `1.8`. Keep the same seed, wind
and supply when comparing `sharp` with `low`. See the [land library contract](../../spec/dunes.md#summit-and-brink).

![Four eastward stations on the same dune, with the sharp profile above the broad shoulder](review/walk-comparison.jpg)

Walk east along northing 139 m. From left to right the stations lie at
108, 116, 121 and 136 m east. The camera looks across the lee at bearing 153°,
pitched down 17°, with a 22 mm lens on a 36 mm sensor. Each camera stays
1.68 m above its own terrain. At 121 m the upper row has descended about 3 m
and looks along the steep face. The lower row is still on the gently falling
shoulder. At 136 m the sharp case reaches the plain and the broad case
is still descending. The walk uses the compiled terrain and its matte
material weights.

Sample the same cross-section every metre. Measure the fall between the posts
2 m ahead and 2 m behind each sample. From the sampled summit to the first
descent steeper than 20°, the sharp case measures 1 m and the broad one 13 m.
This threshold lets two profiles be measured consistently. It need not fall
exactly on their geometric brink.

A 120 m transect of the [2010 Salton Sea lidar](https://portal.opentopography.org/raster?opentopoID=OTSDEM.032012.26911.2)
measures 14 m by the same test. Its endpoints on tile `11SPS0670` are
(606580.5, 3671970.5) and (606676.5, 3671898.5), NAD83 / UTM 11N. It
provides one observed shape. The wind direction at the time of the survey is
unknown. [Pelletier, figures 6, 7 and 9](https://doi.org/10.1002/2013JF002867)
documents how the slip face varies within the field and across surveys.

## Real-world comparison

- [Lone barchan, west of the Salton Sea, J. Shelton](https://earthweb.ess.washington.edu/epic/Geologic/Eolian1/pages/10.EP_0084_JS_EO_10.htm).
  Compare the two narrow tips, their unequal reach and the enclosed lee slope.
- [Coalescing barchans, Moses Lake, D. A. Rahm](https://earthweb.ess.washington.edu/epic/Geologic/Eolian1/pages/25.EP_0128_DR_EO_25.htm).
  Follow the scalloped ridge across the low joins between neighbouring dunes.
  The model reproduces those joins. Its spacing and crest curvature are more
  regular than in the photograph.
- [Thin sand patches on Namib gravel, Delorme et al., figure 1b/e/h](https://doi.org/10.1029/2022GL101553).
  Compare the patchy coverage of exposed gravel and the shallow relief of the deposits.
- [Mesquite Flat Sand Dunes, Death Valley, National Park Service](https://www.nps.gov/places/mesquite-flat-sand-dunes.htm).
  From the ground, compare the broad back of the nearest dune and the layering
  of more distant crests. The example isolates these forms on an open bed.

## Reproduce

From the checkout root, with NumPy available to Python 3.11+ and Blender 5.3
available for rendering:

```sh
cargo build -p via-cli
export VIA="$PWD/target/debug/via" VIA_LIB="$PWD/lib"
python3 examples/dunes/build.py runs/dunes
blender -b --factory-startup --python-exit-code 1 -P examples/dunes/render.py -- runs/dunes runs/dunes/review
```

`plain.toml` defines the common bed. The four recipes in `build.py` use
[DuneField](../../spec/dunes.md) with seed 23. Each build emits a native Via
world (`low/`, `high/`, `turned/`, `sharp/`) and its source in `source/`. The checker
compares the bed byte for byte, verifies height = bed + sand, and checks native
surface queries (261 posts and 256 midpoints per world) and all 16 chunks of
material weights. `measurements.json` records the numerical comparisons.

The render starts with the delivered 0.5 m terrain and material weights. Camera transforms, lighting, exposure and matte pigments are fixed across the
three cases.
Pebbles of several sizes sit on the common rock bed. Besides the compiled
terrain, the review includes individual stones and up to 5.4 mm of ripple relief
on shallow sand near the eye camera. Those details affect the image only.
The default review contains the plan, eye and shoulder views for the three wind
and supply cases, and the four-station walk for the sharp and broad controls.
Pass `--shoulder-only` or `--walk-only` after the output directory for just
those plates. For a synchronized 10-second walk at 24 fps, pass `--walk-movie`
and use a separate output directory for the frames and `walk.mp4`. This mode
requires FFmpeg on the path.

The former high-supply surface reached 54.1° on its post grid. The sampled
sand field now widens locally at steep joins. On the four finished surfaces
the greatest grade is below 33.39° across all rendered terrain triangles and
the four corners of every bilinear terrain cell. This bound was measured in
these worlds. The local adjustment adds sand and does not conserve mass.
Each wind variant describes a static landform under a sustained prevailing wind.

## Guided sand sea

Follow one high crest through alternating bends in a 2,304 m square world.
The foreground crest's path and heights are separately authored. Shorter
ridges and seeded crescents occupy the adjoining ground. A single matte sand
material exposes which detail comes from the walkable surface.

![Oblique view of the compiled sand sea with the two linked foreground bends](review/sand-sea.jpg)

From the checkout root, with NumPy available to Python:

```sh
export VIA="$PWD/target/debug/via" VIA_LIB="$PWD/lib"
python3 examples/dunes/sand_sea.py runs/sand-sea
blender -b --factory-startup --python-exit-code 1 -P examples/dunes/render_ridge.py -- runs/sand-sea/native/fields/height.npy runs/sand-sea/preview.png
```

The build checks the exported height raster against the input, probes the
native surface along the primary crest and 12 m down both flanks along the
local normal, and measures the steepest bilinear grade over the entire map.
`measurements.json` records the results including the two sides of each turn.
Across 765 stations, the smallest drop over 12 m was 1.77 m on the windward
side and 4.66 m on the lee. The maximum sampled crest height error was 0.27 m
when rounded up to the nearest centimetre. The maximum bilinear slope was
33.96°. The preview draws that native raster at 1.5 m spacing. For the short API
example and the coordinate convention see [Guided dune ridges](../../spec/dunes.md#guided-dune-ridges).

## Wind ripples

Cross the flank of the guided sand sea at walking speed. Smooth sand gives
way to small wind ripples as the camera turns back toward the dune crest.
In the plate, the left frame shows the native surface alone. The right
frame adds signed relief to the same surface under the same west sun.

![The same sand flank before and after applying ripple relief](review/wind-ripples.jpg)

[Watch the six-second eye-height crossing](review/ripple-walk.mp4).

Build the guided sand sea above, then run the following commands from the
checkout root. The CPU preview uses NumPy, Pillow and a C++17 compiler
(`CXX`, default `c++`); the walk also requires FFmpeg with libx264.
The preview compiles its small sampler in a temporary directory on POSIX.
The two commands read the native height raster and write to the specified
output locations.

```sh
python3 examples/dunes/render_ripples.py runs/sand-sea/native/fields/height.npy runs/sand-sea/ripples
python3 examples/dunes/ripple_walk.py runs/sand-sea/native/fields/height.npy runs/sand-sea/ripple-walk.mp4
```

* **Small bed.** `nominal` is an 8 m square flat patch with seed 23,
  0.255 m nominal crest spacing and 0.005 m amplitude. `patch` uses
  0.235 m and 0.0095 m to expose the shape in the same light. `fork`
  inspects an individual branch. Each plate includes its smooth control.
* **Dune.** `flank` shows the transition from bare to rippled sand,
  `close` shows its profile on a slope, `player` uses the fixed eye camera,
  and `high` retains the original oblique view. All use a 16-degree west
  sun. The high pair must match pixel for pixel. On the near slope, an
  active detail patch filled with zero must also match its disabled control. The eye and oblique
  frames are specific to the 2,304 m square native example.
* **Walk.** The 960 by 540 film runs for 144 frames at 24 fps. Over
  10.6 m the camera stays 1.68 m above the native bed. A sibling JSON
  file records each pose and the local ripple strength. The strength
  varies with the eastward wind exposure and a broad authored sand mask.
  It can reach zero on either side of the route.

The example samples one fixed world-coordinate patch for each view, and one
patch for the whole walk. Resolved foreground relief displaces the surface
and casts shadows. Intermediate distances use normals from the same field.
The preview tapers the height and normals as each ripple covers fewer
pixels. The underlying 1.5 m terrain and its collision heights are shared
by both versions. The API and physical reference are in
[Wind ripples](../../spec/dunes.md#wind-ripples).
