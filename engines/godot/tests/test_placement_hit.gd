extends SceneTree
## Exercise native placements, bound scenes and one body built from several placements.

const Loader := preload("res://addons/via_loader/loader.gd")
const Placement := preload("res://addons/via_loader/placement.gd")
const MASK := 1 << 9

var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		printerr("FAIL ", message)


func _box(body: CollisionObject3D, x: float, id: String = "") -> CollisionShape3D:
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.position.x = x
	if not id.is_empty():
		shape.set_meta(&"via_instance", id)
	body.add_child(shape)
	return shape


func _hit(body: CollisionObject3D, at: Vector3, expected: String) -> void:
	var ray := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 12, at + Vector3.DOWN * 12, MASK)
	ray.collide_with_areas = true
	var hit := body.get_world_3d().direct_space_state.intersect_ray(ray)
	_check(hit.get("collider") == body and Placement.id_from_hit(hit.collider, hit.shape) == expected,
		"hit at %s resolves to '%s'" % [at, expected])


func _run() -> void:
	var loader := Loader.new()
	loader.scene_bindings = {"fence_post": "res://tests/bound_lamp.tscn"}
	var scene: Node3D = loader.load_build(ProjectSettings.globalize_path("res://tests/fixture_build"))
	if scene == null:
		quit(1)
		return
	root.add_child(scene)
	var tree := scene.get_node("c_1_0/bodies/trees#t4") as StaticBody3D
	var batch := scene.get_node("c_1_0/tree_oak") as MultiMeshInstance3D
	tree.collision_layer = MASK
	_check("trees#t4" in batch.get_meta(&"names"), "matching native render slot")
	var bound := scene.get_node("c_0_0/BoundScenes/fence/p2") as Node3D
	var sensor := Area3D.new()
	sensor.collision_layer = MASK
	sensor.position.y = 30
	bound.add_child(sensor)
	_box(sensor, 0.0)

	var common := StaticBody3D.new()
	common.collision_layer = MASK
	common.position = Vector3(-100, 0, -100)
	scene.add_child(common)
	_box(common, -2.0, "arch.left")
	_box(common, 0.0, "arch.left")
	_box(common, 2.0, "arch.right")
	_box(common, 4.0)
	var replacement := StaticBody3D.new()
	replacement.collision_layer = MASK
	replacement.set_meta(&"via_instance", "from_body")
	common.add_child(replacement)
	var override_shape := _box(replacement, 8.0, "from_shape")

	await physics_frame
	await physics_frame
	_hit(tree, tree.global_position, "trees#t4")
	_hit(sensor, sensor.global_position, "fence.p2")
	_hit(common, common.to_global(Vector3(-2,0,0)), "arch.left")
	_hit(common, common.global_position, "arch.left")
	_hit(common, common.to_global(Vector3(2,0,0)), "arch.right")
	_hit(common, common.to_global(Vector3(4,0,0)), "")
	_hit(replacement, override_shape.global_position, "from_shape")
	_check(Placement.id_from_hit(tree, -1).is_empty(), "negative shape")
	_check(Placement.id_from_hit(tree, 1).is_empty(), "missing shape of annotated body")
	_check(Placement.id_from_hit(sensor, 1).is_empty(), "missing shape of bound area")
	_check(Placement.id_from_hit(null, 0).is_empty(), "no collider")
	var retired := StaticBody3D.new()
	retired.free()
	_check(Placement.id_from_hit(retired, 0).is_empty(), "collider freed with its chunk")
	_check(Placement.id_from_hit(42, 0).is_empty(), "value is not a collider")
	scene.free()
	if failures == 0:
		print("PASS: placement identity from physics hits")
	quit(1 if failures else 0)
