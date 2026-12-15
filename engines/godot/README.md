# engines/godot

The Godot loader and the sheet tool of `spec/build.md` 15.1. Godot release pinned in
`GODOT_VERSION` (4.7.2); the Compatibility renderer.

For a separate game binding see [the hillside exchange](../../examples/exchange/README.md).
It reads back the mesh and collision sizes and exercises a capsule in
both directions. Its local exporter and tests add no loader requirements.

| Path | What |
|---|---|
| `addons/via_loader/` | The loader: `loader.gd` turns a build directory into one node tree; `plugin.gd` (Project > Tools > "Load via build...") saves it as a scene. `linear.gdshaderinc` hands a declared linear colour to ALBEDO on every renderer. |
| `addons/via_loader/stream.gd` | Streaming (build.md 15.1, M6): `loader.prepare` makes the root without chunks; the streamer makes each chunk (on a worker thread) and each generated mesh as a walker nears it and frees it past the unload radius, a guard making the chunk under the walker at once; past the load radius a coarse far ground (posts 8 m apart, one mesh, coloured by the weights, with skirts under its edges and the far water), far instances (each asset's outline in three height bands, each a frustum between octagonal rings, one mesh) and a bodiless copy of each generated mesh stand in for what is not loaded. `reload` takes a rebuild, keeping the loaded chunks whose `digest` is unchanged. A walk streams in lockstep, so it is the same on every run. |
| `sheet.tscn`, `sheet.gd`, `compose.gd` | The sheet tool: every bookmark at eye height, before and after, on one sheet. |
| `walk.gd`, `marks.gd` | The sheet tool's walker (a capsule walked from each bookmark toward its target: arrived, blocked, fell; `blocked` always names what stopped it, `ground` with its slope when it pressed against nothing steeper than it walks) and its marks for the hand edits of the after build's change report (pins magenta, clears cyan). They write `walks.png` and `<side>/walk/`. |
| `rig.gd` | The sheet's light and environment; exposure lives here, checked by `tests/test_exposure.gd`. |
| `sheet.sh` | Runs the sheet tool with a watchdog. `--stream RADIUS` streams each build; `--frames SECONDS` adds the frame tour (frame times in `sheet.json` `frames`); `--page N` lays the sheet and walks out in pages of N bookmarks (20 by default: `sheet.png`, `sheet_2.png`, ...). `--pack DIR` names the pack's root for a build whose `locations.pack_root` is null (`build.pack_root_far`, a pack on another drive); a written `pack_root` wins. What lands in `--out`: `before/<bookmark>.png` and `after/<bookmark>.png` (each view at eye height), `before/walk/` and `after/walk/` (each walk's plan), `<side>/map.png` (the player map, when the build exports one), `sheet.png` (and `sheet_2.png`, ...), `walks.png`, and `sheet.json` (per view: the walk's outcome, `on.stop`, what blocked it). An import's own bookmarks are on the sheet too, under their scoped names. |
| `addons/via_loader/placement.gd` | Pass the `collider` and `shape` of a physics hit to `id_from_hit` to obtain its original Via placement name. A host combining placements into one body writes `via_instance` on the corresponding Godot shape owner. |
| `addons/via_loader/minimap.gd` | The player map (build.md 9.4, 15.1) as a corner map turning with the walker and a whole map at a toggle (M), per floor, read from the build's `player_map` export. |
| `tests/` | The loader suite and its hand-made fixture builds. `make_floor_fixture.py DIR` writes a synthetic build with a cut terrain and four kind surface meshes (a floor at 3 m, a tread, a 0.25 m step, a 0.6 m plinth); `test_floor.gd` (headless) loads it and walks on them. `test_stream.gd` (headless) streams a build: content once, a long walk round the extent loading and unloading chunks, then load, unload, load. `test_stream_walks.gd` (headless) walks every bookmark whole and streamed: reproducible, same outcome and blocker, stop within two frames' pace (`--water` to wade); an import's bookmarks are walked too, under their scoped names. Run on a build: `godot --headless --path engines/godot --script res://tests/test_stream_walks.gd -- --build DIR [--radius 96] [--water tag:water_level] [--log FILE]`. `test_far.gd` (headless) checks the far layer; `test_minimap.gd` (headless) the minimap on `fixture_map` (station's export) or any build with a player map (`--build`). The sheet draws the player map to `<side>/map.png` and the corner map on each walk's eye view. `test_reload.gd` (headless) reloads a rebuild by chunk digest. `compare_views.py WHOLE STREAMED [--jobs N]` compares two sheets of one build (at most 1% of pixels differ) and, when STREAMED was drawn with `sheet.sh --stream R --far-mask`, says per view what the differing pixels are on: far instances, the far ground, or loaded content. |

```
engines/godot/sheet.sh --before build/ford --after build/ford+downstream --out review/ford \
    --option water=tag:water_level --option paths=kind:lane
engines/godot/tests/run.sh
engines/godot/sheet.sh --before build/city --out review/city_frames --option water=tag:water_level --stream 96 --frames 30
godot --headless --fixed-fps 60 --path engines/godot --script res://tests/test_stream.gd -- --build build/vale --log stream.json
```

### Test the reader

Use Godot 4.7.2, a built Via CLI, and Python 3.11+ with NumPy. Run from the checkout root.
The headless suite builds the linear spans fixture in an isolated trust profile and checks
physics, streaming, saved scenes, model normals and placement IDs.
The four-chunk fixture in `test_far.gd` checks that a streamed reload reuses the shader
programs for distant ground, instances and water. Each replacement gets its own materials
and loaded-chunk mask. Copy the entire add-on when upgrading an existing project,
including `far.gdshader` and `far_water.gdshader`. For displayed frame and reload
measurements use [Alder Crossing](../../examples/engines/godot/README.md#measure-displayed-traversal).

```sh
GODOT="$(command -v godot)" VIA="$PWD/target/debug/via" \
  PYTHON="$PWD/sdk/python/.venv/bin/python" engines/godot/tests/run.sh --headless
```

Omit `--headless` with a display available to include rendered sheets, exposure, water
coverage and an image edit followed by a warm material reload. Each invocation creates
a new folder under `GODOT_TESTS_OUT` (default `engines/godot/tests/out`). The suite checks
the pinned version, exit status, expected result and engine diagnostics. Deliberate rejected
writes in the saved-scene test are expected.

### Upgrade a saved scene

For a scene saved by the earlier editor plugin, first load its original compiled build with
the original options and no scene bindings. This establishes placement IDs on the generated
collision bodies. Save game edits before importing. If the build ID, frame, world or expected
nodes disagree, the loader refuses to replace the saved file. Recover the original build or
choose a new destination. Subsequent imports can use a changed build and scene bindings.

The [previous editor fixture](tests/previous_editor.tscn) records the public `ddd18cf`
loader's projection of `tests/fixture_build`. Its hierarchy, transforms and metadata were
saved by Godot 4.7.2 with features and `water=tag:water_level`. Generated resources,
their references and random node IDs were removed. The test edits this independent baseline,
checks read-only rejection paths, adopts it, edits it again and reloads a moved placement.

### Bind game scenes

The editor and headless authoring tools can use the same game-owned scene bindings.
Set `via_loader/scene_bindings` in Project Settings for the editor, or set the dictionary
on a loader in code. With a complete mapping, this produces a saved assembly whose parts
retain their scripts, materials, and stored Godot property overrides:

```gdscript
var reader := preload("res://addons/via_loader/loader.gd").new()
reader.scene_bindings = {"lamp_post": "res://fixtures/lamp.tscn"}
var assembly := reader.load_placements(build_directory)
if assembly != null:
	var result := preload("res://addons/via_loader/scene_import.gd").save_scene(assembly, destination)
	assembly.free()
	if result != OK:
		push_error(error_string(result))
else:
	push_error(reader.option_error)
```

The bound scene is authored in the asset pivot frame in Godot axes. The game owns its
materials and collision. A full world load accepts partial bindings and batches the
remaining assets. See [the reader contract](../../spec/build.md#151-godot-4-the-loader-enginesgodot).

A world with water passes `--option water=<the field>` (lib/water's worlds: `--option
water=tag:water_level`, build.md 15.1); without it no water is drawn, and the loader says
`load.fields_not_drawn` (info) naming the field. `--option paths=kind:<k>` draws that kind's paths
as strips (a lane's bed shows without it too). Both need a display: Godot's `--headless` draws
nothing and keeps no `MultiMesh` data. The fixture builds are written by `tests/make_fixture.py`
(Python's standard library only); `--check` says whether the files on disk still match it. Headless
tests inspect serialized data and physics. Pixel comparisons require the display suite.
