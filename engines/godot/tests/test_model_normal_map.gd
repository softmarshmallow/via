extends SceneTree
## Runtime contract for the model loader, using the exported bark cylinder.
## Pass swatches/material_swatches.glb from a --source-only material study.

const Loader := preload("res://addons/via_loader/loader.gd")

var _failed := false


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if args.size() != 1 or doc.append_from_file(args[0], state) != OK:
		printerr("Pass the material study's swatch GLB after --.")
		quit(1)
		return
	var scene := doc.generate_scene(state)
	if scene == null:
		quit(1)
		return
	var loader := Loader.new()
	var ordinary := _bark_surface(loader, scene, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0])
	var mirrored := _bark_surface(loader, scene, [-2, 0, 0, 0, 0, 3, 0, 0, 0, 0, 0.5, 0])
	var singular := _bark_surface(loader, scene, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0])
	scene.free()
	if ordinary.is_empty() or mirrored.is_empty() or singular.is_empty():
		quit(1)
		return

	var plain_t: PackedFloat32Array = ordinary[Mesh.ARRAY_TANGENT]
	var mirror_t: PackedFloat32Array = mirrored[Mesh.ARRAY_TANGENT]
	var plain_n: PackedVector3Array = ordinary[Mesh.ARRAY_NORMAL]
	var mirror_n: PackedVector3Array = mirrored[Mesh.ARRAY_NORMAL]
	var plain_idx: PackedInt32Array = ordinary[Mesh.ARRAY_INDEX]
	var mirror_idx: PackedInt32Array = mirrored[Mesh.ARRAY_INDEX]
	var transform := Basis.from_scale(Vector3(-2, 0.5, 3))
	var normals_transform := transform.inverse().transposed()
	_check("bark surface keeps tangent frames", plain_t.size() == plain_n.size() * 4 and mirror_t.size() == plain_t.size())
	var singular_t = singular[Mesh.ARRAY_TANGENT]
	var singular_finite := true
	if singular_t is PackedFloat32Array:
		for value in singular_t:
			singular_finite = singular_finite and is_finite(value)
	_check("a singular model transform keeps finite draw data", singular_finite)
	if plain_idx.is_empty():
		plain_idx = PackedInt32Array([0, 1, 2])
	_check("mirrored geometry reverses triangle winding",
		mirror_idx.size() >= 3 and mirror_idx[0] == plain_idx[0]
		and mirror_idx[1] == plain_idx[2] and mirror_idx[2] == plain_idx[1])
	var basis_matches := not plain_t.is_empty() and mirror_t.size() == plain_t.size()
	if basis_matches:
		for k in plain_n.size():
			var offset := k * 4
			var plain_direction := Vector3(plain_t[offset], plain_t[offset + 1], plain_t[offset + 2])
			var mirrored_direction := Vector3(mirror_t[offset], mirror_t[offset + 1], mirror_t[offset + 2])
			basis_matches = basis_matches \
				and mirrored_direction.dot((transform * plain_direction).normalized()) > 0.999 \
				and mirror_n[k].dot((normals_transform * plain_n[k]).normalized()) > 0.999 \
				and absf(mirrored_direction.dot(mirror_n[k])) < 0.001 \
				and mirror_t[offset + 3] == -plain_t[offset + 3]
	_check("mirrored, nonuniform transforms update directions, normals and handedness", basis_matches)
	if not _failed:
		print("PASS: model normal maps")
	quit(1 if _failed else 0)


func _bark_surface(loader: Loader, scene: Node, matrix: Array) -> Array:
	var out := ArrayMesh.new()
	loader._add_model_surfaces(scene, Transform3D.IDENTITY, matrix, out, false, PackedVector3Array())
	for index in out.get_surface_count():
		var material := out.surface_get_material(index) as StandardMaterial3D
		if material != null and material.resource_name == "ridged-bark":
			var normal := material.normal_texture
			_check("bark imports with a 512px normal texture and mild relief",
				material.normal_enabled and normal != null and normal.get_width() == 512
				and normal.get_height() == 512 and is_equal_approx(material.normal_scale, 0.55))
			return out.surface_get_arrays(index)
	printerr("No bark surface reached the Via draw mesh.")
	return []


func _check(label: String, result: bool) -> void:
	print("%s %s" % ["ok" if result else "FAIL", label])
	_failed = _failed or not result
