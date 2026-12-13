# Via on film

[Watch the 26-second film](short/README.md) · [Render the six worlds](short/README.md#render-the-film)

## Film eleven example worlds

[Watch the archived reel](../../docs/reports/showreel.mp4) for an earlier
cut. The current script captions the recipes below. In particular, Vale
uses height formulas and Glade uses its base tree cover.

| Shot | Source | Look for |
|---|---|---|
| Terrain | [Vale](../vale/world.toml) | A valley and a lake in a hollow |
| Water | [Strait](../strait/world.toml) | Two islands and their ferry crossing |
| Roads | [City](../city/world.toml) | Freeways, viaducts and interchanges |
| A county | [County](../county/world.toml) | A settlement on rolling ground |
| Houses from a kit | [Village](../village/world.toml) | Timber houses along an uphill street |
| Building on a slope | [Monastery](../monastery/world.toml) | A level courtyard on a hill |
| Kit buildings | [Temple](../temple/world.toml), [Court](../court/world.toml), [Block](../block/world.toml) | A colonnade, hipped roofs and a modular city block |
| Tree cover | [Glade](../glade/world.toml) | A clearing shaped by distance and slope |
| Third-party kit | [High Street](../high_street/world.toml) | Kenney's Modular Buildings |
| Optional final shot | [Demo](../demo/README.md) | The market town changing during a camera orbit |

## Build and render

[Install Via](../../docs/install.md). Run from the checkout root with
Python 3.11+, Godot 4.7.2 on a display supporting Forward+, and FFmpeg with
libx264. Set `VIA` and `GODOT` to absolute executable paths if the capture
script should use different binaries from `via` and `godot` on PATH.

High Street needs the optional [Kenney kit](../borrowed/README.md#fetching-the-kit)
(CC0). The fetch script checks the pinned archive digest. Review the executable
steps that each world lists before granting trust.

```sh
export VIA_LIB="$PWD/lib"
python3 -m pip install 'Pillow>=10.1'
python3 examples/borrowed/fetch.py
for world in vale strait city county village monastery temple court block glade high_street
do
    via trust "examples/$world/world.toml" || break
done
```

Start with one Godot process to limit peak graphics memory. The default is
three. This is a long offline capture with eleven builds and hundreds of
frames. To reuse existing base builds, pass `--builds DIR`. The script runs
`via check` on each supplied `DIR/<world>/manifest.json` build and compiles
missing worlds. Supply builds for the same base recipes shown above.

```sh
python3 examples/showreel/showreel.py build/reel --jobs 1
```

Open `build/reel/showreel.mp4`. The silent film runs at 24 fps and 1280 × 720
with a five-frame crossfade between shots. [The script](showreel.py)
sets each orbit from the build extent and surface range. The
[Godot showcase scene](../../engines/godot/showcase.gd) loads each build.

## Include the changing town

After the [demo setup and timelapse](../demo/README.md#capture-your-own-comparison),
pass its composed folder to a new take.

```sh
python3 examples/showreel/showreel.py build/reel-town --jobs 1 --timelapse build/tl
```

The optional shot uses frames 20 through 99. The script checks the full
sequence against `lettered.sha256` before starting. Use a fresh output folder
for every take. A failed build, a Godot script error or a missing frame stops
the export. See the logs under `builds/` and `frames/` inside that take.
