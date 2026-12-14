extends SceneTree
## Read the actual draw surfaces of every bound sill, including intra-surface pairs.

const Game := preload("res://main.gd")
var precise := true


func _initialize() -> void:
	collect.call_deferred()


func world_um(p: Vector3) -> Array:
	var result := []
	for coordinate in [p.x, -p.z, p.y]:
		var n := float(coordinate) * 1000000.0
		if n != round(n):
			if precise:
				printerr("Coordinate outside the fixture grid at ", p, " in micrometres ", n)
			precise = false
		result.append(roundi(n))
	return result


func faces(sill: MeshInstance3D) -> Array:
	var records := []
	for index in sill.mesh.get_surface_count():
		var finish: String = sill.mesh.surface_get_name(index)
		var mat: StandardMaterial3D = sill.get_active_material(index)
		var cull: String = ["back", "front", "none"][mat.cull_mode]
		var arrays := sill.mesh.surface_get_arrays(index)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		for i in range(0, vertices.size(), 3):
			var points := []
			for offset in [0, 2, 1]:
				points.append(world_um(sill.to_global(vertices[i + offset])))
			records.append([sill.owners[index][i / 3], finish, index, i / 3, points, cull])
	return records


func collect() -> void:
	var folder := OS.get_cmdline_user_args()[0]
	var request: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("request.json")))
	var loader := Game.Loader.new()
	loader.scene_bindings = {"bay": Game.BINDINGS.bay}
	var path := "res://worlds/"
	var world := loader.make(path + FileAccess.get_file_as_string(path + "current.txt").strip_edges(), Game.OPTIONS)
	if world == null or loader.diags.errors() > 0:
		quit(1)
		return
	var stage := preload("res://main.tscn").instantiate()
	stage.set_script(null)
	stage.get_node("HUD").hide()
	root.add_child(stage)
	stage.add_child(world)
	var eye: Camera3D = stage.get_node("Player/Eye")
	var sills := world.find_children("Sill", "MeshInstance3D", true, false)
	# A temporary opaque board tests exposure from two eyes independently of the sills.
	var screen := MeshInstance3D.new()
	var board := BoxMesh.new()
	board.size = Vector3(0.375, 0.75, 0.0625)
	screen.mesh = board
	screen.position = Vector3(18.125, 4.125, -31.25)
	stage.add_child(screen)
	# get_faces() can quantize a mesh. Keep the actual vertex and index arrays.
	var arrays := board.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var result := {"eyes": {}, "board": []}
	for i in range(0, indices.size(), 3):
		var triangle := []
		for offset in [0, 2, 1]:
			triangle.append(world_um(screen.to_global(points[indices[i + offset]])))
		result.board.append(triangle)
	for variant in ["ready", "broken", "screened", "edited", "restored"]:
		screen.visible = variant == "screened"
		result[variant] = {}
		for sill in sills:
			# First capture exactly what the game loaded without any test replacement.
			if variant != "ready" and variant != "screened":
				sill.rebuild(request[variant])
			result[variant][sill.get_parent().get_meta("via_instance")] = faces(sill)
		for side in ["straight", "oblique"]:
			eye.global_position = Vector3(18.125 if side == "straight" else 19.0, 4.578125, -30.625)
			result.eyes[side] = world_um(eye.global_position)
			if DisplayServer.get_name() != "headless":
				eye.fov = 52.0
				eye.look_at(Vector3(18.125, 3.875, -31.75))
				eye.make_current()
				await process_frame
				RenderingServer.force_draw(false)
				var image := root.get_texture().get_image()
				if image.save_png(folder.path_join(variant + "-" + side + ".png")) != OK:
					quit(1)
					return
	if not precise or sills.is_empty():
		printerr("Expected mounted sills with exact micrometre coordinates")
		quit(1)
		return
	var output := FileAccess.open(folder.path_join("faces.json"), FileAccess.WRITE)
	output.store_string(JSON.stringify(result))
	output.close()
	print("PASS sills ", world.get_meta("id"))
	stage.free()
	quit()
