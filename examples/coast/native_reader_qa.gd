extends SceneTree

## Verify the coast example through Via's normal Godot reader and physics world.
## godot --headless --path engines/godot --script "$PWD/examples/coast/native_reader_qa.gd" \
##   -- "$PWD/build/coast" default

const Loader := preload("res://addons/via_loader/loader.gd")
var world: Node3D
var mouth := Vector3(100, 1.5, -70)
var failures := 0

func _initialize() -> void:
	_run.call_deferred()

func check(label: String, passed: bool) -> void:
	print(label, ": ", "pass" if passed else "FAIL")
	if not passed:
		failures += 1

func ray(x: float, forward: float, begin: float, end: float) -> Dictionary:
	var from := Vector3(mouth.x + x, begin, mouth.z - forward)
	var to := Vector3(mouth.x + x, end, mouth.z - forward)
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.hit_back_faces = true
	return world.get_world_3d().direct_space_state.intersect_ray(query)

func height(hit: Dictionary) -> float:
	return hit.position.y if not hit.is_empty() else INF

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2 or not args[1] in ["default", "moved", "no-ramp"]:
		printerr("Expected a Via build directory and default, moved, or no-ramp.")
		quit(2)
		return
	var variant := args[1]
	if variant == "moved":
		mouth = Vector3(84, 1.5, -68)
	var loader := Loader.new()
	world = loader.make(args[0], {"water": "tag:water_level"})
	check("normal loader makes scene", world != null)
	if world == null:
		quit(1)
		return
	root.add_child(world)
	await physics_frame
	await physics_frame

	var shell_bodies := world.find_children("cavern_shell", "StaticBody3D", true, false)
	var shell_models := world.find_children("cavern_shell", "MultiMeshInstance3D", true, false)
	var ramp_bodies := world.find_children("cavern_ramp_stone", "StaticBody3D", true, false)
	check("one shell body and render instance", shell_bodies.size() == 1 and shell_models.size() == 1)
	if failures > 0:
		quit(1)
		return
	var shell := shell_bodies.front() as StaticBody3D
	var shell_model := shell_models.front() as MultiMeshInstance3D
	check("shell aligns with the mouth in Godot", shell.global_position.is_equal_approx(mouth))
	check("normal GLB reader draws all 23 shell meshes", shell_model.multimesh.mesh.get_surface_count() == 23)
	check("ramp stone presence matches variant", (not ramp_bodies.is_empty()) == (variant != "no-ramp"))
	var throat := ray(0, 4, 2.0, 8.0)
	check("shell collision covers the throat", throat.get("collider") == shell and height(throat) >= 4.05 and height(throat) <= 5.3)
	var skylight := ray(-3.05, 26.25, 7.5, 30.0)
	check("skylight clears both shell and headland", skylight.is_empty())
	var upper := ray(0, 22, 8.0, 5.0)
	check("native upper top is 6.5 m", absf(height(upper) - 6.5) < 0.03)
	var underside := ray(0, 22, 2.0, 6.2)
	check("model gives bridge an underside",
		underside.get("collider") == shell and height(underside) > 5.0 and height(underside) < 6.1)
	var lower := ray(0, 22, 5.0, 0.0)
	check("native lower floor remains at sill height", absf(height(lower) - 1.5) < 0.03)
	var shoulder := ray(2.24, 5.5, 2.0, 1.0)
	check("entrance shoulder closes west and east floor seams", absf(height(shoulder) - 1.5) < 0.04
		and absf(height(ray(-2.24, 5.5, 2.0, 1.0)) - 1.5) < 0.04)
	var ramp_sample := ray(9.5, 27.5, 6.4, 0.0)
	var expected_ramp := 1.5 if variant == "no-ramp" else 5.0
	check("native ramp top presence matches variant", absf(height(ramp_sample) - expected_ramp) < 0.08)
	print("reader checks: ", failures, " failures (", variant, ")")
	quit(0 if failures == 0 else 1)
