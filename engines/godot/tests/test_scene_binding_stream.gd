extends SceneTree
## Exercise the editor defaults, native scenes on a worker-built chunk and a binding-only reload.

const Loader := preload("res://addons/via_loader/loader.gd")
const Stream := preload("res://addons/via_loader/stream.gd")
const BUILD := "res://tests/fixture_build"
const PROBE := "res://tests/bound_stream_lamp.tscn"
const LAMP := "res://tests/bound_lamp.tscn"

class WaterFixture extends Loader:
	var water_fields := 1

	func _read_manifest() -> bool:
		if not super():
			return false
		if water_fields == 0:
			_manifest.fields.erase("water")
		elif water_fields == 2:
			_manifest.fields.clearing.tags = ["water_level"]
		return true


var failed := 0


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	if not ok:
		failed += 1
		printerr("FAIL: ", what)


func test_editor_water() -> void:
	var reader := WaterFixture.new()
	var wet: Node3D = reader.load_editor_build(BUILD)
	check(wet != null and not wet.find_children("water", "MeshInstance3D", true, false).is_empty(),
		"editor renders the tagged water when it exists")
	if wet != null:
		check(wet.is_in_group(&"_via_legacy_editor_projection"), "wet default matches the historical editor import")
		wet.free()
	reader.water_fields = 0
	var dry: Node3D = reader.load_editor_build(BUILD)
	check(dry != null and dry.find_children("water", "MeshInstance3D", true, false).is_empty(),
		"editor accepts a world with no tagged water")
	if dry != null:
		check(not dry.is_in_group(&"_via_legacy_editor_projection"), "a dry import has no historical editor recipe")
		dry.free()
	var ordinary := reader.make(BUILD)
	check(ordinary != null, "editor defaults do not change a following ordinary load")
	if ordinary != null:
		ordinary.free()
	var strict := reader.make(BUILD, {"water": "tag:water_level"})
	check(strict == null and reader.option_error.contains("selects 0"), "explicit water selector is still required")
	if strict != null:
		strict.free()
	reader.water_fields = 2
	var ambiguous: Node3D = reader.load_editor_build(BUILD)
	check(ambiguous == null and reader.option_error.contains("selects 2"), "editor rejects ambiguous water")
	if ambiguous != null:
		ambiguous.free()


func _run() -> void:
	test_editor_water()
	var reader := Loader.new()
	reader.scene_bindings = {"lamp_post": PROBE}
	var world := reader.prepare(BUILD)
	if world == null:
		printerr(reader.option_error)
		quit(1)
		return
	var stream := Stream.new(reader, world, 16.0)
	stream.lockstep = true
	# Two metres outside the first chunk, within its load radius but outside the immediate guard.
	stream.guard = 0.0
	var outside := Vector2(-2.0, -2.0)
	stream.update(outside)
	check(stream.loaded.is_empty(), "first update enqueues the chunk on a worker")
	stream.update(outside)
	var lamp := world.get_node_or_null("c_0_0/BoundScenes/lamp") as OmniLight3D
	check(lamp != null and lamp.get_meta("constructed_on_main", false),
		"native scene constructor runs on the main thread before the completed chunk is attached")

	stream.fill(outside, INF)
	# A game may update a shared dictionary between builds. Compare the binding each reader
	# actually loaded; the unchanged build digest alone cannot identify the new representation.
	var next := Loader.new()
	reader.scene_bindings["lamp_post"] = LAMP
	next.scene_bindings = reader.scene_bindings
	var new_world := next.prepare(BUILD)
	var change := stream.reload(next, new_world)
	check(change.made == [[0, 0]] and change.kept.size() == 3, "only the bound asset's chunk is rebuilt")
	var new_lamp := new_world.get_node_or_null("c_0_0/BoundScenes/lamp")
	check(new_lamp != null and new_lamp.scene_file_path == LAMP, "new binding replaces the old scene")
	stream.end()
	world.free()
	new_world.free()
	print("bound scene streaming: %d failure(s)" % failed)
	quit(1 if failed else 0)
