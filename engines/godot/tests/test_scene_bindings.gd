extends SceneTree
## Exercise the reader and a saved external PackedScene without opening the editor.

const Loader := preload("res://addons/via_loader/loader.gd")
const FIXTURE := "res://tests/fixture_build"
const SCENE := "res://tests/bound_lamp.tscn"
const IMPORT := "res://addons/via_loader/scene_import.gd"

var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, message: String) -> bool:
	if not ok:
		failures += 1
		printerr("FAIL: ", message)
	return ok


func _run() -> void:
	var reader = Loader.new()
	if not check(reader.has_method("load_placements"), "reader has the original-scene projection"):
		quit(1)
		return
	var build := ProjectSettings.globalize_path(FIXTURE)
	reader.scene_bindings = {"lamp_post": SCENE}
	var mixed: Node3D = reader.load_build(build)
	var lamp := find_bound(mixed, "lamp") as OmniLight3D
	if check(lamp != null, "a real light is present in a mixed build"):
		check(lamp.scene_file_path == SCENE, "bound source remains an external scene")
		check(lamp.get_meta("via_asset") == "lamp_post", "asset ID is preserved")
		check(lamp.has_meta("via_tint"), "tint reaches the game fixture")
		check(not mixed.find_children("*", "MultiMeshInstance3D", true, false).is_empty(), "unbound stock is batched")
	if mixed != null:
		mixed.free()

	var incomplete: Node3D = reader.load_placements(build)
	check(incomplete == null, "placement-only import rejects incomplete binding sets")
	if incomplete != null:
		incomplete.free()
	reader.scene_bindings = {"lamp_post": "res://tests/fixture_build/manifest.json"}
	var invalid: Node3D = reader.load_build(build)
	check(invalid == null and "lamp_post" in reader.option_error, "bad binding fails the import with its asset ID")
	if invalid != null:
		invalid.free()
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FIXTURE + "/manifest.json"))
	var bindings := {}
	for asset in manifest.assets:
		bindings[asset] = SCENE
	reader = Loader.new()
	reader.scene_bindings = bindings
	var original: Node3D = reader.load_placements(build)
	if not check(original != null, "complete binding set projects an assembly"):
		quit(1)
		return
	check(original.find_children("*", "OmniLight3D", true, false).size() == int(manifest.instances.count), "one original per placement")
	check(find_bound(original, "fence.p1") != null, "set item keeps its full ID")
	var base := OS.get_environment("GODOT_TESTS_OUT")
	var dir := ("user://" if base.is_empty() else base).path_join("via-import-%d" % OS.get_process_id())
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(dir))
	var path := dir + "/assembly.tscn"
	var importer = load(IMPORT)
	if check(importer != null, "the saved-scene importer is installed"):
		test_save(importer, original, path, bindings, build)
		test_foreign(importer, original, dir.path_join("authored.tscn"))
		test_legacy(importer, build, dir.path_join("legacy.tscn"))
	original.free()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	DirAccess.remove_absolute(ProjectSettings.globalize_path(dir))
	if failures == 0:
		print("PASS: native scene bindings and reimport")
	quit(1 if failures else 0)


func test_save(importer, original: Node3D, path: String, bindings: Dictionary, build: String) -> void:
	if not check(importer.save_scene(original, path) == OK, "first assembly is saved"):
		return
	var stored := read_scene(path)
	var original_lamp := find_bound(stored, "lamp") as OmniLight3D
	if not check(original_lamp != null, "saved scene retains editable placement"):
		stored.free()
		return
	var old_group := stored.get_node("fence") as Node3D
	old_group.visible = false
	original_lamp.light_energy = 7.5
	var packed := PackedScene.new()
	check(packed.pack(stored) == OK and ResourceSaver.save(packed, path) == OK, "author's light edit is serialized")
	stored.free()

	var next_reader := Loader.new()
	next_reader.scene_bindings = bindings
	var incoming: Node3D = next_reader.load_placements(build)
	var moving := find_bound(incoming, "lamp")
	var next_position := moving.position + Vector3(12, 0.5, -4)
	var section := Node3D.new()
	section.name = "OtherChunk"
	incoming.add_child(section)
	section.owner = incoming
	moving.reparent(section, false)
	moving.owner = incoming
	moving.position = next_position
	find_bound(incoming, "crate").free()
	var added := (load(SCENE) as PackedScene).instantiate() as Node3D
	added.name = "NewLamp"
	added.set_meta("via_instance", "new_lamp")
	added.set_meta("via_asset", "lamp_post")
	added.set_meta("via_tint", 1.0)
	incoming.add_child(added)
	added.owner = incoming
	if check(importer.save_scene(incoming, path) == OK, "existing assembly reimports"):
		var result := read_scene(path)
		var updated := find_bound(result, "lamp") as OmniLight3D
		if check(updated != null, "moved light survives"):
			check(updated.position.is_equal_approx(next_position), "incoming transform wins")
			check(updated.get_parent().name == section.name, "ID survives a parent change")
			check(updated.light_energy == 7.5, "serialized light energy survives")
			check(updated.scene_file_path == SCENE, "source reference survives reimport")
		check(not (result.get_node("fence") as Node3D).visible, "group property survives reimport")
		check(find_bound(result, "crate") == null, "removed placements disappear")
		var fresh := find_bound(result, "new_lamp") as OmniLight3D
		check(fresh != null and fresh.light_energy == 2.0, "new placement uses source defaults")
		result.free()
	incoming.free()


func test_foreign(importer, assembly: Node3D, path: String) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string('[gd_scene format=3]\n\n[node name="Original" type="Node3D"]\n')
	file.close()
	var before := FileAccess.get_sha256(path)
	check(importer.save_scene(assembly, path) != OK, "an unrelated authored scene is protected")
	check(FileAccess.get_sha256(path) == before, "a refused import leaves the file intact")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))


func legacy_fixture(build: String) -> Node3D:
	var tree := Loader.new().load_editor_build(build)
	# The dummy renderer cannot serialize GPU texture layers. These do not participate in
	# shape matching; keep the original editor hierarchy and its CPU-side properties.
	if DisplayServer.get_name() == "headless":
		for ground in tree.find_children("ground", "MeshInstance3D", true, false):
			(ground as MeshInstance3D).material_override = null
	return tree


func test_legacy(importer, build: String, path: String) -> void:
	# Start with actual pre-marker output. A current loader tree already carries placement IDs.
	var prior := read_scene("res://tests/previous_editor.tscn")
	var body := prior.get_node("c_0_0/bodies/cottage") as StaticBody3D
	check(not body.has_meta("via_instance"), "previous collision body has no placement ID")
	body.collision_layer = 8
	var arrival := Marker3D.new()
	arrival.name = "Door"
	body.add_child(arrival)
	arrival.owner = prior
	var anchor := prior.get_node("features") as Node3D
	anchor.visible = false
	anchor.set_meta("game_tag", "quest")
	var extra := Marker3D.new()
	extra.name = "Arrival"
	anchor.add_child(extra)
	extra.owner = prior
	var packed := PackedScene.new()
	check(packed.pack(prior) == OK and ResourceSaver.save(packed, path) == OK, "old editor scene exists")
	prior.free()
	var before := FileAccess.get_sha256(path)
	var wrong_options := Loader.new().load_build(build)
	check(importer.save_scene(wrong_options, path) != OK, "old scene refuses a different representation")
	wrong_options.free()
	var fresh := legacy_fixture(build)
	var id: String = fresh.get_meta("id")
	fresh.set_meta("id", "different")
	check(importer.save_scene(fresh, path) != OK, "old scene requires its original build")
	fresh.set_meta("id", id)
	var unexpected := Node3D.new()
	unexpected.name = "NewGenerated"
	fresh.add_child(unexpected)
	check(importer.save_scene(fresh, path) != OK, "old scene refuses an unmatched generated node")
	unexpected.free()
	check(FileAccess.get_sha256(path) == before, "failed adoptions leave old scene untouched")
	var conflict := read_scene(path)
	var conflicting_body := conflict.get_node("c_0_0/bodies/cottage")
	conflicting_body.set_meta("via_instance", "some_other_placement")
	var conflict_path := path.get_base_dir().path_join("conflict.tscn")
	var conflict_scene := PackedScene.new()
	check(conflict_scene.pack(conflict) == OK and ResourceSaver.save(conflict_scene, conflict_path) == OK, "conflicting ID is serialized")
	conflict.free()
	var conflict_digest := FileAccess.get_sha256(conflict_path)
	check(importer.save_scene(fresh, conflict_path) != OK, "a conflicting placement ID excludes adoption")
	check(FileAccess.get_sha256(conflict_path) == conflict_digest, "a conflict leaves the destination unchanged")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(conflict_path))
	if check(importer.save_scene(fresh, path) == OK, "matching previous editor output is upgraded"):
		var adopted := read_scene(path)
		var saved := adopted.get_node("features") as Node3D
		check(not saved.visible and saved.get_meta("game_tag", "") == "quest", "legacy game properties survive")
		check(saved.has_node("Arrival"), "legacy authored child survives")
		var adopted_body := find_bound(adopted, "cottage") as StaticBody3D
		if check(adopted_body != null, "collision body gains its stable ID"):
			check(adopted_body.has_node("Door") and adopted_body.collision_layer == 8, "authored child and collision layer survive adoption")
			check((adopted_body.get_node("shape") as CollisionShape3D).shape != null, "generated collision is rebuilt")
			adopted_body.collision_mask = 16
			packed = PackedScene.new()
			check(packed.pack(adopted) == OK and ResourceSaver.save(packed, path) == OK, "serialize another edit after adoption")
		adopted.free()
		# Now the reader can remove an old generated branch on a later build.
		fresh.get_node("bookmarks").free()
		fresh.set_meta("id", "later")
		var next_body := find_bound(fresh, "cottage") as StaticBody3D
		next_body.position += Vector3(5, 0, 0)
		check(importer.save_scene(fresh, path) == OK, "adopted scene accepts a changed build")
		adopted = read_scene(path)
		check(not adopted.has_node("bookmarks") and adopted.has_node("features/Arrival"), "only generated branch is retired")
		var later := find_bound(adopted, "cottage") as StaticBody3D
		if check(later != null, "adopted collision body is still present"):
			check(later.position.is_equal_approx(next_body.position), "updated placement drives collision transform")
			check(later.has_node("Door") and later.collision_layer == 8 and later.collision_mask == 16, "edits before and after adoption survive")
		adopted.set_meta("_via_import_version", 99)
		packed = PackedScene.new()
		check(packed.pack(adopted) == OK and ResourceSaver.save(packed, path) == OK, "create a future-version scene")
		adopted.free()
		before = FileAccess.get_sha256(path)
		check(importer.save_scene(fresh, path) != OK and before == FileAccess.get_sha256(path), "unknown import versions are protected")
	fresh.free()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))


func read_scene(path: String) -> Node3D:
	var saved := ResourceLoader.load(path, "PackedScene", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
	return saved.instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE) as Node3D


func find_bound(node: Node, id: String) -> Node3D:
	if node == null:
		return null
	if node.has_meta("via_instance") and node.get_meta("via_instance") == id:
		return node as Node3D
	for child in node.get_children():
		var found := find_bound(child, id)
		if found != null:
			return found
	return null
