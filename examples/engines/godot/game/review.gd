extends SceneTree
## Collect just the bound bracket and the final deck, after the scene has entered the tree.

const Game := preload("res://main.gd")


func _initialize() -> void:
	collect.call_deferred()


func mm(p: Vector3) -> Array:
	return [roundi(p.x * 1000), roundi(-p.z * 1000), roundi(p.y * 1000)]


func triangles(mesh: Mesh, frame: Transform3D) -> Array:
	var result := []
	var points := mesh.get_faces()
	for i in range(0, points.size(), 3):
		result.append([mm(frame * points[i]), mm(frame * points[i + 1]), mm(frame * points[i + 2])])
	return result


func collect() -> void:
	var loader := Game.Loader.new()
	loader.scene_bindings = {"bracket": Game.BINDINGS.bracket}
	var folder := "res://worlds/"
	var build := folder + FileAccess.get_file_as_string(folder + "current.txt").strip_edges()
	var world := loader.make(build, Game.OPTIONS)
	if world == null or loader.diags.errors() > 0:
		quit(1)
		return
	root.add_child(world)
	var bracket := world.find_child("bracket", true, false)
	var arm: MeshInstance3D = bracket.get_node("Arm")
	var post: MeshInstance3D = bracket.get_node("Post")
	var body: CollisionShape3D = bracket.get_node("Collision")
	var box := BoxMesh.new()
	box.size = body.shape.size
	var bridge: Path3D = world.get_node("features/bridge")
	var deck: MeshInstance3D = world.get_node("meshes/bridge-deck")
	var route := []
	for i in bridge.curve.point_count:
		route.append(mm(bridge.to_global(bridge.curve.get_point_position(i))))
	var middle: Vector3 = bracket.global_position
	middle.z = float(-route[0][1]) / 1000
	var report := {
		"id": bracket.get_meta("via_instance"),
		"eye": mm(world.get_node("bookmarks/on_bridge").global_position),
		"middle": mm(middle),
		"ground": roundi(1000 * loader.ground_at(middle.x, -middle.z)),
		"route": route,
		"deck": triangles(deck.mesh, deck.global_transform),
		"visual": triangles(arm.mesh, arm.global_transform) + triangles(post.mesh, post.global_transform),
		"collider": [] if body.disabled else triangles(box, body.global_transform),
	}
	var file := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	file.store_string(JSON.stringify(report))
	file.close()
	world.free()
	quit()
