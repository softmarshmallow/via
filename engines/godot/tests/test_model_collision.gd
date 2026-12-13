extends SceneTree
## Headless regression for model-backed instance collision and vertex colours.
##   godot --headless --path engines/godot --script res://tests/test_model_collision.gd

const Loader := preload("res://addons/via_loader/loader.gd")

var _failed := 0
var _ran := 0
var _dir := ""


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	_dir = OS.get_temp_dir().path_join("via-model-collision-%d" % OS.get_process_id())
	if DirAccess.make_dir_recursive_absolute(_dir) != OK:
		printerr("Cannot create model collision fixture at ", _dir)
		quit(1)
		return
	_write_model()
	_write_columns()
	_write_manifest(2.0)

	var loader := Loader.new()
	var whole := loader.make(_dir)
	_check("whole build loads", whole != null)
	if whole != null:
		await _check_scene("whole", whole, -20.0)
		whole.free()

	# Rebuild at the same path and keep the asset id. Both the render mesh and the cached
	# collision faces have to come from the new manifest.
	_write_manifest(3.0)
	var streamed := loader.prepare(_dir)
	_check("rebuilt build prepares for streaming", streamed != null)
	if streamed != null:
		var worker := Thread.new()
		if worker.start(loader.make_chunk.bind(0)) == OK:
			var chunk := worker.wait_to_finish() as Node3D
			_check("worker makes a chunk", chunk != null)
			if chunk != null:
				streamed.add_child(chunk)
				await _check_scene("streamed after rebuild", streamed, -18.0)
		else:
			_check("start chunk worker", false)
		streamed.free()

	for name in DirAccess.get_files_at(_dir):
		DirAccess.remove_absolute(_dir.path_join(name))
	DirAccess.remove_absolute(_dir)
	_check("every check ran", _ran == 25)
	print("%s: %d check(s) failed" % ["FAIL" if _failed else "PASS", _failed])
	quit(1 if _failed else 0)


func _check_scene(mode: String, scene: Node3D, left_z: float) -> void:
	var first_faces := _faces(scene, "c_0_0/bodies/gate/shape")
	var second_faces := _faces(scene, "c_0_0/bodies/spare/shape")
	var render := scene.get_node_or_null("c_0_0/gate_model") as MultiMeshInstance3D
	var model: Mesh = render.multimesh.mesh if render != null else null
	var has_panels := model != null and model.get_surface_count() == 2
	_check(mode + " draws both model surfaces", has_panels)
	var painted := model.surface_get_material(0) as BaseMaterial3D if has_panels else null
	var plain := model.surface_get_material(1) as BaseMaterial3D if has_panels else null
	var colours = model.surface_get_arrays(0)[Mesh.ARRAY_COLOR] if has_panels else null
	_check(mode + " draws linear glTF vertex colours on the first surface",
		colours is PackedColorArray and not colours.is_empty() and colours[0].is_equal_approx(Color8(64, 128, 192))
		and painted != null and painted.vertex_color_use_as_albedo and not painted.vertex_color_is_srgb)
	_check(mode + " keeps the second surface's original colour handling",
		plain != null and not plain.vertex_color_use_as_albedo)
	var neutral := render != null and render.multimesh.use_colors
	if neutral and DisplayServer.get_name() != "headless":
		neutral = render.multimesh.get_instance_color(0).is_equal_approx(Color.WHITE) \
			and render.multimesh.get_instance_color(1).is_equal_approx(Color.WHITE)
	_check(mode + " keeps the instance colour multiplier neutral", neutral)
	var unpainted := scene.get_node_or_null("c_0_0/decor_model") as MultiMeshInstance3D
	_check(mode + " uses the original instance layout for unpainted models",
		unpainted != null and not unpainted.multimesh.use_colors)
	_check(mode + " makes a concave body from both model surfaces", first_faces.size() == 12)
	_check(mode + " scales two instances independently", first_faces.size() == 12 and second_faces.size() == 12
		and first_faces[0].is_equal_approx(second_faces[0] * 2.0))
	_check(mode + " makes no body for a model with collision none",
		scene.get_node_or_null("c_0_0/bodies/decor") == null)

	root.add_child(scene)
	var walker := CharacterBody3D.new()
	walker.collision_layer = 0
	var shape := CollisionShape3D.new()
	shape.shape = CapsuleShape3D.new()
	walker.add_child(shape)
	scene.add_child(walker)
	await physics_frame
	await physics_frame

	for offset in [0.0, 8.0]:
		var start := Vector3(8, 3, left_z + offset)
		var step := Vector3(6, 0, 0)
		_check("%s blocks the walker from both sides of panel %d" % [mode, int(offset / 8.0) + 1],
			walker.test_move(Transform3D(Basis.IDENTITY, start), step)
			and walker.test_move(Transform3D(Basis.IDENTITY, start + step), -step))
	_check(mode + " keeps the opening walkable",
		not walker.test_move(Transform3D(Basis.IDENTITY, Vector3(8, 3, left_z + 4.0)), Vector3(6, 0, 0)))


func _faces(scene: Node3D, path: NodePath) -> PackedVector3Array:
	var collision := scene.get_node_or_null(path) as CollisionShape3D
	if collision != null and collision.shape is ConcavePolygonShape3D:
		return (collision.shape as ConcavePolygonShape3D).get_faces()
	return PackedVector3Array()


func _check(what: String, passed: bool) -> void:
	_ran += 1
	print("%s %s" % ["ok" if passed else "FAIL", what])
	if not passed:
		_failed += 1


func _write_model() -> void:
	# Two panels under one translated parent. The indexed left panel carries vertex colours.
	var data := PackedFloat32Array([
		0, 0, 0, 2, 0, 0, 2, 2, 0, 0, 2, 0,
		0, 0, 0, 2, 0, 0, 2, 2, 0, 0, 0, 0, 2, 2, 0, 0, 2, 0,
	]).to_byte_array()
	data.append_array(PackedByteArray([0, 0, 1, 0, 2, 0, 0, 0, 2, 0, 3, 0]))
	for _i in 4:
		data.append_array(PackedByteArray([64, 128, 192, 255]))
	var doc := {
		"asset": {"version": "2.0"},
		"scene": 0,
		"scenes": [{"nodes": [0]}],
		"nodes": [
			{"translation": [1, 0, 0.5], "children": [1, 2]},
			{"mesh": 0, "translation": [-4, 0, 0]}, {"mesh": 1},
		],
		"meshes": [
			{"primitives": [{"attributes": {"POSITION": 0, "COLOR_0": 3}, "indices": 2, "material": 0}]},
			{"primitives": [{"attributes": {"POSITION": 1}, "material": 0}]},
		],
		"materials": [{"name": "shared"}],
		"accessors": [
			{"bufferView": 0, "componentType": 5126, "count": 4, "type": "VEC3", "min": [0, 0, 0], "max": [2, 2, 0]},
			{"bufferView": 1, "componentType": 5126, "count": 6, "type": "VEC3", "min": [0, 0, 0], "max": [2, 2, 0]},
			{"bufferView": 2, "componentType": 5123, "count": 6, "type": "SCALAR"},
			{"bufferView": 3, "componentType": 5121, "normalized": true, "count": 4, "type": "VEC4"},
		],
		"bufferViews": [
			{"buffer": 0, "byteOffset": 0, "byteLength": 48, "target": 34962},
			{"buffer": 0, "byteOffset": 48, "byteLength": 72, "target": 34962},
			{"buffer": 0, "byteOffset": 120, "byteLength": 12, "target": 34963},
			{"buffer": 0, "byteOffset": 132, "byteLength": 16, "target": 34962},
		],
		"buffers": [{"byteLength": data.size(), "uri": "data:application/octet-stream;base64," + Marshalls.raw_to_base64(data)}],
	}
	_write("gate.gltf", JSON.stringify(doc).to_utf8_buffer())
	doc.meshes[0].primitives[0].attributes.erase("COLOR_0")
	_write("plain.gltf", JSON.stringify(doc).to_utf8_buffer())


func _write_manifest(shift: float) -> void:
	var asset := {
		"source": "model", "files": [{"path": "gate.gltf"}], "collision": "mesh",
		"to_asset": [1, 0, 0, shift, 0, 0, -1, 1, 0, 1, 0, 0.5],
		"bounds": [shift - 3, 0.5, 0.5, shift + 3, 0.5, 2.5],
	}
	var decor := asset.duplicate()
	decor.files = [{"path": "plain.gltf"}]
	decor.collision = "none"
	var manifest := {
		"format": "via-build-1", "world": "model_collision", "locations": {"pack_root": "."},
		"frame": {"posts": [2, 2], "extent": [0, 0, 64, 64], "resolution": 64},
		"assets": {"gate_model": asset, "decor_model": decor},
		"chunks": [{"at": [0, 0], "instances": {"gate_model": [0, 2], "decor_model": [2, 1]}}],
		"instances": {
			"count": 3, "names": "names.txt", "x": "x.npy", "y": "y.npy", "z": "z.npy",
			"face": "face.npy", "scale": "scale.npy", "tint": "tint.npy",
		},
	}
	_write("manifest.json", JSON.stringify(manifest).to_utf8_buffer())


func _write_columns() -> void:
	_write_column("x", "<i4", PackedInt32Array([10000, 30000, 40000]).to_byte_array())
	_write_column("y", "<i4", PackedInt32Array([20000, 20000, 20000]).to_byte_array())
	_write_column("face", "<i4", PackedInt32Array([90000, 0, 0]).to_byte_array())
	_write_column("z", "<f4", PackedFloat32Array([1, 0, 0]).to_byte_array())
	_write_column("scale", "<f4", PackedFloat32Array([2, 1, 1]).to_byte_array())
	_write_column("tint", "<f4", PackedFloat32Array([1, 1, 1]).to_byte_array())
	_write("names.txt", "gate\nspare\ndecor\n".to_utf8_buffer())


func _write_column(name: String, dtype: String, data: PackedByteArray) -> void:
	var header := "{'descr': '%s', 'fortran_order': False, 'shape': (3,), }" % dtype
	var header_size := 118
	var npy := PackedByteArray([0x93, 0x4e, 0x55, 0x4d, 0x50, 0x59, 1, 0, header_size, 0])
	npy.append_array((header.rpad(header_size - 1) + "\n").to_ascii_buffer())
	npy.append_array(data)
	_write(name + ".npy", npy)


func _write(name: String, bytes: PackedByteArray) -> void:
	var file := FileAccess.open(_dir.path_join(name), FileAccess.WRITE)
	if file == null:
		_check("write " + name, false)
		return
	file.store_buffer(bytes)
