@tool
extends RefCounted
## Reconcile a fresh loader tree with the game-owned edits in a saved Godot scene (build.md 15.1).

const VERSION := &"_via_import_version"
const OWNED := &"_via_import_properties"
const NATIVE_PROPERTIES := ["transform", "metadata/via_instance", "metadata/via_asset", "metadata/via_tint"]

var _old := {}
var _used := {}
var _error := OK


static func save_scene(root: Node3D, path: String) -> Error:
	if root == null or path.get_extension().to_lower() != "tscn":
		return ERR_INVALID_PARAMETER
	path = ProjectSettings.localize_path(path)
	var lock_path := ProjectSettings.globalize_path(path) + ".via-import-lock"
	if DirAccess.make_dir_absolute(lock_path) != OK:
		push_error("via loader: cannot acquire %s for writing" % lock_path)
		return ERR_CANT_CREATE
	var importer = new()
	var error: Error = importer._save(root, path)
	DirAccess.remove_absolute(lock_path)
	return error


func _save(fresh: Node3D, path: String) -> Error:
	var exists := FileAccess.file_exists(path)
	var digest := FileAccess.get_sha256(path) if exists else ""
	var owned: Array[Node] = []
	_collect_fresh(fresh, fresh, owned)
	var snapshot := PackedScene.new()
	var error := snapshot.pack(fresh)
	if error != OK:
		return error
	var state := snapshot.get_state()
	var generated := {}
	var keys := {}
	for i in state.get_node_count():
		var properties := PackedStringArray()
		for j in state.get_node_property_count(i):
			var prop := String(state.get_node_property_name(i, j))
			if prop != "metadata/" + String(OWNED) and prop != "metadata/" + String(VERSION):
				properties.append(prop)
		generated[fresh.get_node(state.get_node_path(i))] = properties
	for node in owned:
		var key := _key(node, fresh)
		if keys.has(key):
			push_error("via loader: duplicate placement key %s in incoming scene" % key)
			return ERR_INVALID_DATA
		keys[key] = true
		if not _is_bound_scene(node):
			var properties: PackedStringArray = generated.get(node, PackedStringArray())
			# Godot omits an identity transform, but a placement always owns its pose.
			if node.has_meta("via_instance") and not properties.has("transform"):
				properties.append("transform")
			properties.sort()
			node.set_meta(OWNED, properties)
	fresh.set_meta(VERSION, 1)
	var merged: Node = fresh
	if exists:
		var prior := ResourceLoader.load(path, "PackedScene", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
		if prior == null:
			return ERR_FILE_CORRUPT
		merged = prior.instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
		if merged == null:
			return ERR_FILE_CORRUPT
		_error = _recognize(merged, fresh, owned, path)
		if _error == OK:
			_collect_old(merged, merged)
		if _error == OK:
			_merge(fresh, fresh, merged, null)
		if _error == OK:
			for key in _old:
				if not _used.has(key) and is_instance_valid(_old[key]):
					_old[key].free()
		error = _error
	if error == OK:
		var packed := PackedScene.new()
		error = packed.pack(merged)
		if error == OK:
			error = _write(packed, path, exists, digest)
	if merged != fresh:
		merged.free()
	return error


static func _recognize(saved: Node, fresh: Node, generated: Array[Node], path: String) -> Error:
	if saved.name != fresh.name or saved.get_class() != fresh.get_class():
		push_error("via loader: %s is not an import of %s; choose a new destination" % [path, fresh.name])
		return ERR_ALREADY_EXISTS
	if saved.has_meta(VERSION):
		if saved.get_meta(VERSION) == 1:
			return OK
		push_error("via loader: unsupported scene import version at %s" % path)
		return ERR_UNAVAILABLE
	if saved.get_meta("format", "") != "via-build-1" or not saved.has_meta("frame") or not saved.has_meta("world") or not saved.has_meta("id"):
		push_error("via loader: %s is not a recognized Via export; choose a new destination" % path)
		return ERR_ALREADY_EXISTS
	# Previous releases did not label individual generated nodes. Recover their membership
	# from the same complete build. This leaves game additions outside the managed set.
	var retry := "re-import build %s with the original editor options and no scene bindings first" % saved.get_meta("id")
	if not fresh.is_in_group(&"_via_legacy_editor_projection"):
		push_error("via loader: legacy scene %s: %s" % [path, retry])
		return ERR_INVALID_DATA
	for key in ["format", "id", "frame", "world"]:
		if saved.get_meta(key) != fresh.get_meta(key, null):
			push_error("via loader: legacy scene %s differs in %s; %s" % [path, key, retry])
			return ERR_INVALID_DATA
	for node in generated:
		var relative := fresh.get_path_to(node)
		var prior := saved.get_node_or_null(relative)
		if prior == null or prior.get_class() != node.get_class() or (prior != saved and (prior.owner != saved or not prior.scene_file_path.is_empty())):
			push_error("via loader: legacy node %s at %s cannot be identified; %s" % [relative, path, retry])
			return ERR_INVALID_DATA
		for child in prior.get_children():
			if not node.has_node(NodePath(child.name)) and (child.has_meta(OWNED) or child.has_meta("via_instance")):
				push_error("via loader: unrecognized import marker on %s in legacy scene %s" % [child.name, path])
				return ERR_INVALID_DATA
		# The old editor kept collision bodies under their original path without an ID.
		# Recover that ID only after confirming this exact build and projection.
		if not node.has_meta(OWNED) or prior.has_meta(OWNED) or prior.has_meta("via_instance"):
			push_error("via loader: ambiguous import markers at %s in legacy scene %s" % [relative, path])
			return ERR_INVALID_DATA
		if node.has_meta("via_instance"):
			prior.set_meta("via_instance", node.get_meta("via_instance"))
		prior.set_meta(OWNED, node.get_meta(OWNED))
	saved.set_meta(VERSION, 1)
	return OK


static func _collect_fresh(node: Node, root: Node, nodes: Array[Node]) -> void:
	nodes.append(node)
	if node != root:
		node.owner = root
		if not node.scene_file_path.is_empty():
			return # The game's PackedScene owns its own descendants.
	for child in node.get_children():
		_collect_fresh(child, root, nodes)


static func _is_bound_scene(node: Node) -> bool:
	# Generated physics bodies have stable placement IDs too. Only external scenes
	# keep their own source defaults and use the restricted native property list.
	return node.has_meta("via_instance") and not node.scene_file_path.is_empty()


static func _key(node: Node, root: Node) -> String:
	if node.has_meta("via_instance"):
		return "instance:" + str(node.get_meta("via_instance"))
	return "node:" + str(root.get_path_to(node))


func _collect_old(node: Node, root: Node) -> void:
	if not node.has_meta(OWNED) and not node.has_meta("via_instance"):
		return # A node the game added belongs to its original parent.
	var key := _key(node, root)
	if _old.has(key):
		push_error("via loader: duplicate placement key %s in saved scene" % key)
		_error = ERR_INVALID_DATA
		return
	_old[key] = node
	if node != root and not node.scene_file_path.is_empty():
		return
	for child in node.get_children():
		_collect_old(child, root)


func _merge(src: Node, fresh: Node, root: Node, parent: Node) -> void:
	if _error != OK:
		return
	var key := _key(src, fresh)
	if _used.has(key):
		_error = ERR_INVALID_DATA
		return
	var dst: Node = _old.get(key)
	if dst != null and dst.get_class() == src.get_class() and dst.scene_file_path == src.scene_file_path:
		_used[key] = true
	elif parent == null:
		# A saved scene root has the destination file path; the incoming root has none.
		dst = root
		_used[key] = true
	else:
		if src.scene_file_path.is_empty():
			dst = ClassDB.instantiate(src.get_class()) as Node
		else:
			var source := ResourceLoader.load(src.scene_file_path, "PackedScene") as PackedScene
			dst = source.instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE) if source != null else null
		if dst == null:
			_error = ERR_CANT_CREATE
			return
	if parent != null:
		var occupant := parent.get_node_or_null(NodePath(src.name))
		if occupant != null and occupant != dst:
			if not occupant.has_meta(OWNED) and not occupant.has_meta("via_instance"):
				push_error("via loader: game node at %s conflicts with incoming %s" % [src.name, key])
				if dst.get_parent() == null:
					dst.free()
				_error = ERR_ALREADY_EXISTS
				return
			occupant.name = "_via_retiring_%s" % occupant.get_instance_id()
		if dst.get_parent() == null:
			parent.add_child(dst)
			dst.owner = root
		elif dst.get_parent() != parent:
			dst.owner = null
			dst.reparent(parent, false)
			dst.owner = root
		dst.name = src.name
	_copy_owned(src, dst)
	if src != fresh and not src.scene_file_path.is_empty():
		return
	for child in src.get_children():
		_merge(child, fresh, root, dst)


static func _copy_owned(src: Node, dst: Node) -> void:
	if _is_bound_scene(src):
		for prop in NATIVE_PROPERTIES:
			dst.set(prop, src.get(prop))
		return
	var before: PackedStringArray = dst.get_meta(OWNED, PackedStringArray())
	var after: PackedStringArray = src.get_meta(OWNED)
	for prop in before:
		if not after.has(prop):
			if prop.begins_with("metadata/"):
				var key := prop.trim_prefix("metadata/")
				if dst.has_meta(key):
					dst.remove_meta(key)
			else:
				dst.set(prop, src.get(prop))
	for prop in after:
		dst.set(prop, src.get(prop))
	dst.set_meta(OWNED, after)


static func _resource_ids(value: Variant, key: String, seen: Dictionary, path: String, tmp: String) -> void:
	# ResourceSaver caches external IDs by the *save path*. An atomic temporary file must use
	# the destination's IDs, otherwise every import churns all the ExtResource references.
	if value is Resource:
		var ref := value as Resource
		if seen.has(ref):
			return
		seen[ref] = true
		if not ref.resource_path.is_empty() and not ref.resource_path.contains("::"):
			var id := ref.get_id_for_path(path)
			if id.is_empty():
				id = "r_" + ref.resource_path.sha256_text().left(16)
			ref.set_id_for_path(tmp, id)
			return
		if ref.resource_scene_unique_id.is_empty():
			ref.resource_scene_unique_id = ref.get_class() + "_" + key.sha256_text().left(16)
		for prop in ref.get_property_list():
			if prop.usage & PROPERTY_USAGE_STORAGE:
				_resource_ids(ref.get(prop.name), key + "/" + String(prop.name), seen, path, tmp)
	elif value is Array:
		for i in value.size():
			_resource_ids(value[i], key + "/" + str(i), seen, path, tmp)
	elif value is Dictionary:
		for item in value:
			_resource_ids(value[item], key + "/" + str(item), seen, path, tmp)


static func _saved_uid(path: String) -> int:
	# A headless agent can read a scene whose UID the editor has never indexed.
	var file := FileAccess.open(path, FileAccess.READ)
	if file != null:
		while not file.eof_reached():
			var line := file.get_line().strip_edges()
			if line.is_empty() or line.begins_with(";") or line.begins_with("#"):
				continue
			var found := RegEx.create_from_string('\\buid\\s*=\\s*"(uid://[a-z0-9]+)"').search(line)
			if found != null:
				return ResourceUID.text_to_id(found.get_string(1))
			break
	return ResourceLoader.get_resource_uid(path)


static func _write(scene: PackedScene, path: String, exists: bool, digest: String) -> Error:
	# The temporary file shares the destination's directory so references and atomic rename work.
	var tmp := path.get_base_dir().path_join(".via-import-%d-%d.tscn" % [OS.get_process_id(), Time.get_ticks_usec()])
	var seen := {}
	var state := scene.get_state()
	for i in state.get_node_count():
		var key := str(state.get_node_path(i))
		_resource_ids(state.get_node_instance(i), key, seen, path, tmp)
		for j in state.get_node_property_count(i):
			_resource_ids(state.get_node_property_value(i, j), key + "/" + String(state.get_node_property_name(i, j)), seen, path, tmp)
	var error := ResourceSaver.save(scene, tmp)
	if error == OK and exists:
		var uid := _saved_uid(path)
		if uid != ResourceUID.INVALID_ID:
			error = ResourceSaver.set_uid(tmp, uid)
	if error == OK:
		if exists != FileAccess.file_exists(path) or (exists and FileAccess.get_sha256(path) != digest):
			error = ERR_BUSY
		else:
			error = DirAccess.rename_absolute(ProjectSettings.globalize_path(tmp), ProjectSettings.globalize_path(path))
	if error != OK and FileAccess.file_exists(tmp):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(tmp))
	return error
