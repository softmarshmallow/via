extends SceneTree
## Probe the collision and terrain actually read from a completed Via build.

const Loader := preload("res://addons/via_loader/loader.gd")
const Walk := preload("res://walk.gd")
const Rig := preload("res://rig.gd")

var failed := 0
var scene: Node3D
var walker := CharacterBody3D.new()
var capsule := CapsuleShape3D.new()
var anchor_x := 32.0


func _initialize() -> void:
	_verify.call_deferred()


func _verify() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		printerr("Expected BUILD chamber|moved|wide|skylight|ledges|no-ramp")
		quit(2)
		return
	var variant := args[1]
	if variant == "moved":
		anchor_x = 60.0
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(args[0] + ".caverns.json"))
	check("cavern receipt identifies the delivered cave", data is Dictionary and data.get("features", {}).has("grotto"))
	if data is Dictionary and data.get("features", {}).has("grotto"):
		_check_receipt(data.features.grotto, args[0], variant)
	var loader := Loader.new()
	scene = loader.make(args[0], {})
	check("Via loader reads the completed build", scene != null)
	if scene == null:
		quit(1)
		return
	root.add_child(scene)
	walker.collision_layer = 0
	capsule.radius = 0.26
	var shape := CollisionShape3D.new()
	shape.shape = capsule
	walker.add_child(shape)
	scene.add_child(walker)
	await physics_frame
	await physics_frame
	check("approach terrain remains at the sill height", level(0, -2, 1, 0))
	check("cavern floor collides below the interior", level(0, 9, 1, 0))
	if variant in ["ledges", "no-ramp"]:
		await _ledges(loader, variant == "no-ramp")
	else:
		_chamber(loader, variant)
		if variant == "moved":
			check("original approach has no remaining cavern floor",
				Walk.under(scene, Rig.g(32, 33, 1), 2).is_empty())
			check("original skylight location has ordinary ground", not loader.cut_at(30, 48))
	print("%s: %d failed collision checks" % [variant, failed])
	quit(0 if failed == 0 else 1)


func _check_receipt(cave: Dictionary, build: String, variant: String) -> void:
	var width := 8.0 if variant == "wide" else 4.0
	check("placement and mouth travel with the named point",
		_near(cave.anchor, Vector3(anchor_x, 24, 0))
		and _near(cave.mounts.mouth, Vector3(anchor_x, 24, 0)))
	check("both jambs sit at half the authored width",
		_near(cave.mounts.left_jamb, Vector3(anchor_x - width / 2, 24, 0))
		and _near(cave.mounts.right_jamb, Vector3(anchor_x + width / 2, 24, 0)))
	if variant in ["ledges", "no-ramp"]:
		check("the receipt only links the floor to the shelf with a ramp",
			cave.links == ([] if variant == "no-ramp" else [["floor", "ramp"], ["ramp", "shelf"]]))
	else:
		check("shelf mount and review eye travel in the same frame",
			_near(cave.mounts.shelf, Vector3(anchor_x, 54, 3))
			and _near(cave.views.entry.eye, Vector3(anchor_x, 17, 1.65)))

	var resolved: Variant = JSON.parse_string(FileAccess.get_file_as_string(build.path_join("features.json")))
	var expected: int = cave.views.size()
	var matched := 0
	if resolved is Dictionary:
		for row: Dictionary in resolved.features:
			if row.get("kind") != "cavern_recipe_view":
				continue
			var name := String(row.name).trim_prefix("grotto_").trim_suffix("_view")
			if cave.views.has(name) and JSON.parse_string(row.attrs.eye) == cave.views[name].eye \
					and JSON.parse_string(row.attrs.target) == cave.views[name].target:
				matched += 1
	check("native view descriptors agree with all exact receipt poses", matched == expected)


func _near(values: Array, expected: Vector3) -> bool:
	return Vector3(values[0], values[1], values[2]).distance_to(expected) < 0.001


func _chamber(loader, variant: String) -> void:
	var wide := variant == "wide"
	check("walking capsule clears the centre of the throat",
		not blocked(Vector3(0, -2, 0.08), Vector3(0, 8, 0), 1.75))
	check("overheight capsule strikes the low crown",
		blocked(Vector3(0, -2, 0.08), Vector3(0, 8, 0), 3.8))
	check("right jamb opening agrees with rendered width",
		blocked(Vector3(2.65, -2, 0.08), Vector3(0, 3.5, 0), 1.75) != wide)
	check("farther outside the portal the shell still blocks the approach",
		blocked(Vector3(4.6 if wide else 2.9, -2, 0.08), Vector3(0, 3.5, 0), 1.75))
	check("shelf floor is above the entry floor", level(0, 31, 4, 3))

	var offset := variant == "skylight"
	var open_side := 0.75 if offset else -3.25
	var closed_side := -3.25 if offset else 0.75
	check("terrain cut registers the current skylight", loader.cut_at(anchor_x + open_side, 48))
	check("terrain remains beside the current skylight", not loader.cut_at(anchor_x + closed_side, 48))
	check("vertical ray clears the mesh aperture and exterior terrain",
		ray(Vector3(open_side, 24, 5), Vector3(open_side, 24, 20)).is_empty())
	check("adjacent vault still collides",
		not ray(Vector3(closed_side, 24, 5), Vector3(closed_side, 24, 20)).is_empty())


func _ledges(loader, no_ramp: bool) -> void:
	check("opposed ledges collide at their distinct heights",
		level(-10, 21, 5, 3) and level(9.5, 24, 5, 3.95))
	check("two real walking elevations share one east/north point",
		level(-8.8, 20, 1.5, 0) and level(-8.8, 20, 5, 3))
	check("walking capsule fits under the shelf overhang",
		not blocked(Vector3(-6.5, 20, 0.08), Vector3(-2.3, 0, 0), 1.75))
	check("overheight capsule strikes the shelf overhang",
		blocked(Vector3(-6.5, 20, 0.08), Vector3(-2.3, 0, 0), 3.15))
	check("cleft floor survives below the ramp footprint", level(-1.65, 17, 0.7, 0))
	check("upper ray sees the ramp only when authored",
		level(-1.65, 17, 2.5, 0 if no_ramp else 1.5))
	var walked := await Walk.walk(scene, loader,
		Vector3(anchor_x + 5.5, 41, 1.7), Vector3(anchor_x - 9.7, 41, 3), "left shelf", [])
	print("Ramp approach: ", Walk.summary(walked), " stop ", walked.stop)
	check("the real walker can reach the left shelf exactly when the ramp exists",
		(walked.outcome == "arrived" and absf(walked.stop[2] - 3.0) < 0.06) != no_ramp)


func point(local: Vector3) -> Vector3:
	return Rig.g(anchor_x + local.x, 24 + local.y, local.z)


func level(x: float, y: float, top: float, expected: float) -> bool:
	var hit := Walk.under(scene, point(Vector3(x, y, top)), 18.0)
	return not hit.is_empty() and absf(hit.y - expected) < 0.035


func ray(from: Vector3, to: Vector3) -> Dictionary:
	var query := PhysicsRayQueryParameters3D.create(point(from), point(to))
	return scene.get_world_3d().direct_space_state.intersect_ray(query)


func blocked(from: Vector3, motion: Vector3, height: float) -> bool:
	capsule.height = height
	var centre := point(from + Vector3(0, 0, height / 2.0))
	return walker.test_move(Transform3D(Basis.IDENTITY, centre), Rig.g(motion.x, motion.y, motion.z))


func check(message: String, passed: bool) -> void:
	print("%s %s" % ["ok" if passed else "FAIL", message])
	if not passed:
		failed += 1
