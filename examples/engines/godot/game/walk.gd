extends RefCounted
## A bounded traversal of the real scene. Use the same physics and capsule as manual play.

const Placement := preload("res://addons/via_loader/placement.gd")
var failed := false
var game
var tree: SceneTree
var args: PackedStringArray
var last_frame := 0
var slow_frames := 0
var max_frame := 0
var view_label: String
var trace: RefCounted


func frame_time() -> void:
	var now := Time.get_ticks_usec()
	if last_frame:
		slow_frames += int(now - last_frame > 33333)
		max_frame = maxi(max_frame, now - last_frame)
	last_frame = now


func check(ok: bool, what: String) -> void:
	if not ok:
		failed = true
		printerr("FAIL ", what)


func lantern():
	return game.world.find_child("lantern", true, false)


func lamp_position() -> Vector3:
	var lamp = lantern()
	check(lamp != null, "lantern missing at workshop")
	if lamp == null:
		return Vector3.INF
	check(lamp.get_meta("via_instance") == "lantern" and lamp.get_script() == preload("res://lamp.gd"),
		"bound lamp ID or script changed")
	check(lamp.brightness == 5.5 and lamp.get_node("Glow").light_energy == 5.5, "lost brightness override")
	return lamp.position


func at_overlook() -> void:
	var sign: Node3D = game.world.find_child("homeward", true, false)
	check(sign != null and sign.get_meta("via_instance") == "homeward", "return sign missing")
	if sign == null:
		return
	var label: Label3D = sign.get_node("Destination")
	var toward_eye: Vector3 = game.eye.global_position - label.global_position
	check(label.text == "RETURN PATH  >" and label.is_visible_in_tree()
		and game.eye.is_position_in_frustum(label.global_position)
		and label.global_basis.z.dot(toward_eye) > 0, "face the return sign toward the arriving player")
	check(game.map.labels.any(func(item): return item.key == "return_turn"), "missing map turn")
	if "--views" in args:
		# Compare captures at the authored stop, independent of sub-step arrival offsets.
		var stop: Vector3 = game.world.get_node("features/overlook").position
		var arrival: Vector3 = stop - game.world.get_node("features/bridge").curve.get_point_position(1)
		arrival.y = 0
		var cam := Camera3D.new()
		game.add_child(cam)
		cam.position = stop + game.eye.position
		cam.look_at(cam.position + arrival.normalized() + Vector3.DOWN * 0.08)
		cam.make_current()
		game.map.set_walker(Vector2(stop.x, -stop.z), Vector2(arrival.x, -arrival.z), stop.y)
		var folder := args[args.find("--views") + 1]
		for view in ["homeward", "map"]:
			game.map.set_full(view == "map")
			check(game.map.shown_labels().size() == (4 if game.map.full else 0), "map label visibility")
			await tree.process_frame
			RenderingServer.force_draw(false)
			var image: Image = game.get_viewport().get_texture().get_image()
			check(image.save_png(folder.path_join(view_label + "-" + view + ".png")) == OK, "write " + view)
		game.map.set_full(false)
		game.eye.make_current()
		cam.free()


func traverse() -> void:
	var sill: MeshInstance3D = game.world.find_child("Sill", true, false)
	check(sill != null and sill.mesh != null and sill.mesh.get_surface_count() == 4
		and sill.mesh.get_faces().size() == 6 * preload("res://finish.gd").PANELS.size() + 24
		and sill.get_parent().has_node("ShelfBody"),
		"workshop sill, inlays and support")
	var bridge: Curve3D = game.world.get_node("features/bridge").curve
	var a := bridge.get_point_position(0)
	var b := bridge.get_point_position(1)
	var finish: Vector3 = game.world.get_node("features/overlook").position
	var start: Vector3 = game.world.get_node("features/workshop").position
	var targets: Array[Vector3] = [a, b, finish]
	var legs := ["west_out", "deck_out", "east_out"]
	var direct := "--direct" in args
	if direct:
		targets.append(b)
		legs.append("east_back")
	else:
		var trail: Curve3D = game.world.get_node("features/return_lane").curve
		check(trail.point_count >= 4 and trail.get_point_position(0).is_equal_approx(finish)
			and trail.get_point_position(trail.point_count - 1).is_equal_approx(b), "return lane joins")
		for index in range(1, trail.point_count):
			targets.append(trail.get_point_position(index))
			legs.append("return_%d" % index)
	targets.append_array([a, start])
	legs.append_array(["deck_back", "west_back"])
	var before := lamp_position()
	var visited := 0
	var ticks := 0
	last_frame = 0
	slow_frames = 0
	max_frame = 0
	tree.process_frame.connect(frame_time)
	var hits := [0, 0]
	var snapshots := []
	var stops := []
	for target in targets:
		var leg: String = legs[visited]
		if trace:
			trace.leg = leg
		var reached := false
		for i in 1800:
			await tree.physics_frame
			var offset: Vector3 = target - game.player.position
			offset.y = 0
			if offset.length() < 0.14:
				visited += 1
				reached = true
				var pos: Vector3 = game.player.position
				stops.append([pos.x, pos.y, pos.z, ticks])
				snapshots.append([snappedf(game.player.position.x, 0.01), snappedf(game.player.position.y, 0.01),
					snappedf(game.player.position.z, 0.01)])
				break
			game.player.look_at(game.player.position + offset)
			var started := Time.get_ticks_usec() if trace else 0
			game.move(offset.normalized() * 8.0, game.get_physics_process_delta_time())
			if trace:
				trace.moved(Time.get_ticks_usec() - started)
			ticks += 1
			if ticks > 12 and not game.player.is_on_floor():
				check(false, "lost support at %s" % game.player.position)
				break
			for j in game.player.get_slide_collision_count():
				var contact: KinematicCollision3D = game.player.get_slide_collision(j)
				if contact.get_collider().get_meta("surface", "") == "bridge.deck":
					hits[int(visited >= 3)] += 1
				var id := Placement.id_from_hit(contact.get_collider(), contact.get_collider_shape_index())
				if not id.is_empty():
					check(false, "blocked by %s at %s" % [id, game.player.position])
					break
			if failed:
				break
		if not reached:
			break
		if visited == 3:
			if game.stream != null:
				check(lantern() == null and game.stream.unloads > 0, "lamp chunk did not unload")
			await at_overlook()
	tree.process_frame.disconnect(frame_time)
	check(visited == targets.size() and hits.min() > 0, "reached %d/%d, deck contacts %s, stopped at %s" % [
		visited, targets.size(), hits, game.player.position])
	if not failed:
		check(before.is_equal_approx(lamp_position()), "revisit lost the lamp transform")
		var stats := {"ticks": ticks, "deck_hits": hits[0] + hits[1], "deck_by_direction": hits,
			"return": "direct" if direct else "return_lane", "path": snapshots, "stops": stops,
			"max_frame_us": max_frame,
			"over_33_ms": slow_frames,
			"peak_static_bytes": OS.get_static_memory_peak_usage(), "id": game.world.get_meta("id")}
		if game.stream != null:
			stats.merge({"loads": game.stream.loads, "unloads": game.stream.unloads, "stalls": game.stream.stalls,
				"max_update_us": game.stream.work_max_usec})
		print("ROUTE ", JSON.stringify(stats))


func replay(folder: String) -> void:
	var before := lamp_position()
	var original: Node3D = game.world
	var bad := {"lamp": "res://main.gd"}
	var err: String = game.load_world(folder, bad)
	check(err.contains("lamp") and game.world == original and before.is_equal_approx(lamp_position()),
		"invalid binding must report lamp and keep the playable world")
	if failed:
		return
	print("Rejected ", err)
	await traverse()
	if failed:
		return
	check(game.load_world(folder) == "", "corrected reload")
	game.reset_player()
	var moved := lamp_position()
	await render_views("moved")
	check(not before.is_equal_approx(moved), "lamp did not move")
	print("Lamp ", before, " -> ", moved)
	await traverse()
	if failed:
		return
	check(game.load_world(game.selected()) == "", "restore")
	game.reset_player()
	check(before.is_equal_approx(lamp_position()), "lamp transform did not restore")
	await render_views("restored")


func run(scene, options: PackedStringArray) -> void:
	game = scene
	tree = game.get_tree()
	args = options
	if game.timed:
		trace = preload("res://frame_trace.gd").new()
		trace.begin(game)
		var until := Time.get_ticks_usec() + 2000000
		while Time.get_ticks_usec() < until or trace.samples.size() < 30:
			await tree.process_frame
		trace.phase = "traversal"
	await render_views("base")
	if "--replay" in args:
		await replay(args[args.find("--replay") + 1])
	if not failed:
		await traverse()
	if trace:
		await tree.process_frame
		if not failed and "--undo" in args:
			for phase in ["undo", "redo"]:
				trace.phase = phase
				trace.leg = "workshop"
				var path: String = args[args.find("--undo") + 1] if phase == "undo" else game.selected()
				var start := Time.get_ticks_usec()
				check(game.load_world(path) == "", phase)
				game.reset_player()
				trace.reloads.append({"phase": phase, "work_us": Time.get_ticks_usec() - start,
					"id": game.world.get_meta("id")})
				# Keep synchronous reload and its first draws outside traversal.
				for i in 45:
					await tree.process_frame
		trace.finish(args[args.find("--trace") + 1])
	if not failed and "--reload-bays" in args:
		# Measure the whole cache once, after the streaming walk and its timing are complete.
		game.stream.fill(game.plan(), INF)
		check(game.load_world(args[args.find("--reload-bays") + 1]) == "", "undo the extra bay")
		check(game.load_world(game.selected()) == "", "restore the extra bay")
	print("FAIL walk" if failed else "PASS walk", " ", game.world.get_meta("id"))
	tree.quit(1 if failed else 0)


func render_views(label: String) -> void:
	view_label = label
	if not "--views" in args:
		return
	var folder := args[args.find("--views") + 1]
	game.get_node("HUD").visible = false
	for view in ["approach", "on_bridge", "entrance", "look_back"]:
		var cam: Camera3D = game.world.get_node("bookmarks/" + view)
		if game.stream != null:
			game.stream.fill(Vector2(cam.position.x, -cam.position.z), game.RADIUS)
		cam.make_current()
		# A desktop can suppress automatic draws for a covered window. Capture explicitly.
		await tree.process_frame
		RenderingServer.force_draw(false)
		var image: Image = game.get_viewport().get_texture().get_image()
		check(image.save_png(folder.path_join(label + "-" + view + ".png")) == OK, "write " + view)
	game.eye.make_current()
	game.get_node("HUD").visible = true
