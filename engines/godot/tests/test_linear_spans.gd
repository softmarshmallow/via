extends SceneTree
## Pass the public linear-spans example's baseline and raise_b builds.

const Loader := preload("res://addons/via_loader/loader.gd")
const Placement := preload("res://addons/via_loader/placement.gd")
const Importer := preload("res://addons/via_loader/scene_import.gd")
const RAIL := "res://tests/bound_span_rail.tscn"

var failed := 0


func check(ok: bool, message: String) -> bool:
	if not ok:
		failed += 1
		printerr("FAIL: ", message)
	return ok


func _initialize() -> void:
	test.call_deferred()


func test() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 3:
		printerr("expected BASE_BUILD RAISED_BUILD TEMP_SCENE.tscn")
		quit(2)
		return
	var reader := Loader.new()
	var raised := reader.make(args[1])
	if not check(raised != null, "load original pack stock: " + reader.option_error):
		quit(1)
		return
	root.add_child(raised)
	await physics_frame
	await physics_frame
	var a := Vector3(3, 11, -5)
	var b := Vector3(5.5, 11.4, -5)
	var c := Vector3(8, 11, -6)
	var ab := raised.get_node_or_null("LinearSpans/rail_ab") as StaticBody3D
	if check(ab != null, "stock-only pack asset made a body"):
		var display := ab.get_node("Mesh") as MeshInstance3D
		check(display.mesh.get_surface_count() > 0, "reads the original pack mesh")
		check(display.to_global(Vector3(0.25, 0.06, 0)).distance_to(a) < 0.001, "stock near bearing")
		check(display.to_global(Vector3(2.75, 0.06, 0)).distance_to(b) < 0.001, "stock far bearing")
		check(absf(display.global_basis.y.length() - 1.0) < 0.00001 and absf(display.global_basis.z.length() - 1.0) < 0.00001, "stock keeps both transverse axes")
		for t in [0.25, 0.75]:
			var p := a.lerp(b, t)
			for course in ["rail_ab", "upper_ab"]:
				var seat := p + Vector3.UP * (0.55 if course == "upper_ab" else 0.0)
				# Start between the courses when testing the lower rail.
				var ray := PhysicsRayQueryParameters3D.create(seat + Vector3.UP * 0.2, seat - Vector3.UP * 0.2)
				var hit := ab.get_world_3d().direct_space_state.intersect_ray(ray)
				check(not hit.is_empty() and Placement.id_from_hit(hit.get("collider"), hit.get("shape", -1)) == course, "collision follows %s across the chunk edge" % course)
	var cord := raised.get_node_or_null("LinearSpans/wire_bc") as MeshInstance3D
	if check(cord != null, "static wire is a line mesh"):
		var points: PackedVector3Array = cord.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var start := b + Vector3.UP * 0.9
		var end := c + Vector3.UP * 0.9
		check(cord.to_global(points[0]).distance_to(start) < 0.001 and cord.to_global(points[2]).distance_to(end) < 0.001, "both wire endpoints")
		check(cord.to_global(points[1]).distance_to(start.lerp(end, 0.5) - Vector3.UP * 0.25) < 0.001, "wire midpoint sag")
	check(not raised.has_node("LinearSpans/opening"), "opening has no geometry")
	raised.free()

	var streamed := reader.prepare(args[1])
	if check(streamed != null, "streamed build"):
		for n in reader.chunk_list().size():
			var chunk := reader.make_chunk(n)
			streamed.add_child(chunk)
		check(streamed.find_children("rail_ab", "StaticBody3D", true, false).size() == 1, "single crossing rail while both chunks loaded")
		streamed.free()
	reader.scene_bindings = {"rail": RAIL, "post": "res://tests/bound_lamp.tscn", "high_post": "res://tests/bound_lamp.tscn"}
	var scene := reader.load_placements(args[0])
	if check(scene != null and Importer.save_scene(scene, args[2]) == OK, "first bound assembly save"):
		var saved := read_scene(args[2])
		var edited := saved.get_node("LinearSpans/rail_ab") as Node3D
		edited.visible = false
		var authored := PackedScene.new()
		check(authored.pack(saved) == OK and ResourceSaver.save(authored, args[2]) == OK, "store game edit")
		saved.free()
		var moved := reader.load_placements(args[1])
		if check(moved != null and Importer.save_scene(moved, args[2]) == OK, "reimport moved support"):
			var merged := read_scene(args[2])
			root.add_child(merged)
			var stock := merged.get_node("LinearSpans/rail_ab") as Node3D
			check(stock.scene_file_path == RAIL and not stock.visible and stock.get_meta("via_asset") == "rail", "bound scene and authored value survive")
			var near_seat := stock.get_node("Near") as Node3D
			var far_seat := stock.get_node("Far") as Node3D
			check(near_seat.global_position.distance_to(a) < 0.001 and far_seat.global_position.distance_to(b) < 0.001, "saved TSCN puts both authored markers on their seats")
			merged.transform = Transform3D(Basis(Vector3.UP, 0.73), Vector3(-3, 2, 18))
			check(far_seat.global_position.distance_to(merged.transform * b) < 0.001, "placing the assembly applies its world frame once")
			merged.free()
		if moved != null:
			moved.free()
	if scene != null:
		scene.free()
	if failed == 0:
		print("PASS: linear span source, collision, streaming, wire and reimport")
	quit(1 if failed else 0)


func read_scene(path: String) -> Node3D:
	var scene := ResourceLoader.load(path, "PackedScene", ResourceLoader.CACHE_MODE_REPLACE) as PackedScene
	return scene.instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE) as Node3D
