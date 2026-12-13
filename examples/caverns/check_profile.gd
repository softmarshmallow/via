extends SceneTree
## Compare the same walk and camera in two native builds. No scene geometry is
## added here: the stone, cave, terrain and floor all come through the Via loader.

const Loader := preload("res://addons/via_loader/loader.gd")
const Rig := preload("res://rig.gd")
const Walk := preload("res://walk.gd")
const PANEL := Vector2i(1000, 600)
const WAY_X := 33.25
const EYES: Array[Vector3] = [
	Vector3(WAY_X, 26.0, Walk.EYE),
	Vector3(WAY_X, 31.2, Walk.EYE),
	Vector3(WAY_X, 42.0, Walk.EYE),
]
const POSES: Array[String] = ["early", "transition", "beyond"]
const FOCUS := Vector3(34.5, 57.0, 5.1)
const HEIGHTS: Array[float] = [1.3, 1.85, 2.4, 2.95, 3.5, 4.05, 4.4]
const OFFSETS: Array[float] = [-0.30, 0.0, 0.30]
const SAMPLES := 21

var failed := false
var rendering := DisplayServer.get_name() != "headless"
var sheet: Image


func _initialize() -> void:
	_compare.call_deferred()


func _compare() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		printerr("Expected an output directory containing baseline and edited builds.")
		quit(2)
		return
	if rendering:
		sheet = Image.create_empty(PANEL.x * 3, PANEL.y * 2, false, Image.FORMAT_RGB8)
	var baseline := await _sample(args[0], "baseline", 0)
	var edited := await _sample(args[0], "edited", 1)
	if baseline.is_empty() or edited.is_empty():
		quit(1)
		return
	_check(baseline.landmark_position == edited.landmark_position, "landmark placement is identical")
	for index in EYES.size():
		var before: int = baseline.poses[index].visible
		var after: int = edited.poses[index].visible
		print("%s %s: %d/%d → %d/%d landmark rays" % [POSES[index], EYES[index], before, SAMPLES, after, SAMPLES])
		_check(before == SAMPLES, POSES[index] + " is fully visible in the baseline")
	_check(edited.poses[0].visible == 0, "the edit hides the landmark at the early pose")
	_check(edited.poses[1].visible > 0 and edited.poses[1].visible < SAMPLES,
		"the edit partly reveals the landmark at the transition")
	_check(edited.poses[2].visible == SAMPLES, "the landmark is fully visible beyond the edit")
	var report := FileAccess.open(args[0].path_join("visibility.json"), FileAccess.WRITE)
	_check(report != null, "visibility report opens for writing")
	if report != null:
		report.store_string(JSON.stringify({"baseline": baseline, "edited": edited}, "  ") + "\n")
		report.close()
	if rendering:
		_check(sheet.save_png(args[0].path_join("profile-comparison.png")) == OK, "comparison sheet saves")
	quit(1 if failed else 0)


func _sample(output: String, variant: String, row: int) -> Dictionary:
	var loader := Loader.new()
	var scene := loader.load_build(output.path_join(variant), {})
	_check(scene != null, variant + " loads")
	if scene == null:
		return {}
	var viewport := SubViewport.new()
	viewport.size = PANEL
	viewport.msaa_3d = Viewport.MSAA_4X
	viewport.world_3d = World3D.new()
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS if rendering else SubViewport.UPDATE_DISABLED
	root.add_child(viewport)
	viewport.add_child(scene)
	var camera := _camera(viewport) if rendering else null
	await physics_frame
	await physics_frame
	var stone := scene.find_child("grotto_landmark_prop", true, false) as StaticBody3D
	_check(stone != null, variant + " has the placed stone's native collision body")
	if stone == null:
		viewport.queue_free()
		return {}
	var state := viewport.world_3d.direct_space_state
	var capsule := CapsuleShape3D.new()
	capsule.radius = Walk.RADIUS
	capsule.height = Walk.HEIGHT
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = capsule
	var poses: Array[Dictionary] = []
	for index in EYES.size():
		var eye := _godot(EYES[index])
		var ground := Walk.under(scene, eye, 2.0)
		_check(not ground.is_empty() and absf(ground.get("y", INF)) < 0.04,
			variant + " " + POSES[index] + " has the cavern floor at the camera")
		query.transform.origin = eye + Vector3.UP * (Walk.HEIGHT / 2.0 + Walk.LIFT - Walk.EYE)
		_check(state.intersect_shape(query, 1).is_empty(),
			variant + " " + POSES[index] + " admits the walking capsule")
		var hits := _sightlines(state, eye, stone)
		var visible := int(hits.get(String(stone.name), 0))
		_check(visible + int(hits.get("grotto_shell", 0)) == SAMPLES,
			variant + " " + POSES[index] + " rays hit the stone or the chamber shell")
		poses.append({"pose": POSES[index], "eye": _xyz(EYES[index]), "visible": visible, "first_hits": hits})
		if rendering:
			camera.look_at_from_position(eye, _godot(FOCUS))
			for frame in 6:
				await RenderingServer.frame_post_draw
			var image := viewport.get_texture().get_image()
			image.convert(Image.FORMAT_RGB8)
			sheet.blit_rect(image, Rect2i(Vector2i.ZERO, PANEL), Vector2i(index * PANEL.x, row * PANEL.y))

	var walked := await Walk.walk(scene, loader, Vector3(WAY_X, 22, Walk.EYE),
		Vector3(WAY_X, 44, Walk.EYE), "", [], [])
	_check(walked.outcome == "arrived", variant + " stock walker crosses the edited span")
	for index in EYES.size():
		var nearest := INF
		for step: Vector3 in walked.trail:
			nearest = minf(nearest, Walk.plan(step).distance_to(Vector2(EYES[index].x, EYES[index].y)))
		_check(nearest < 0.52, variant + " walk passes the " + POSES[index] + " pose")
		poses[index].walk_distance = snappedf(nearest, 0.001)
	var position := stone.global_position
	viewport.queue_free()
	return {
		"landmark_position": [position.x, -position.z, position.y],
		"poses": poses,
		"walk": {"outcome": walked.outcome, "stop": walked.stop},
	}


func _sightlines(state: PhysicsDirectSpaceState3D, eye: Vector3, stone: StaticBody3D) -> Dictionary:
	var first_hits := {}
	for height in HEIGHTS:
		for offset in OFFSETS:
			# These targets are inside the standing stone. Count only a first hit
			# on its imported triangle mesh, never an empty line to its location.
			var to := stone.global_position + Vector3(offset, height, 0)
			var ray := PhysicsRayQueryParameters3D.create(eye, to)
			var hit := state.intersect_ray(ray)
			var name := String(hit.collider.name) if not hit.is_empty() else "miss"
			first_hits[name] = int(first_hits.get(name, 0)) + 1
	return first_hits


func _camera(viewport: SubViewport) -> Camera3D:
	Rig.rig(viewport)
	var world := viewport.get_child(1) as WorldEnvironment
	world.environment.ambient_light_energy = 0.34
	var sun := viewport.get_child(2) as DirectionalLight3D
	sun.light_energy = 0.33
	_fill(viewport, Vector3(34, 28, 1.5), 1.0, 18.0)
	_fill(viewport, Vector3(29, 43, 5.5), 1.65, 22.0)
	_fill(viewport, Vector3(30, 48, 10.9), 2.0, 15.0)
	_fill(viewport, Vector3(33, 52, 7.5), 1.5, 10.0)
	var camera := Camera3D.new()
	camera.fov = 47.0
	camera.near = 0.07
	camera.far = 140.0
	viewport.add_child(camera)
	camera.make_current()
	return camera


func _fill(viewport: SubViewport, point: Vector3, energy: float, distance: float) -> void:
	var light := OmniLight3D.new()
	light.light_energy = energy
	light.light_specular = 0.0
	light.omni_range = distance
	light.position = _godot(point)
	viewport.add_child(light)


func _check(condition: bool, message: String) -> void:
	if not condition:
		failed = true
		printerr("FAIL ", message)


func _xyz(point: Vector3) -> Array[float]:
	return [point.x, point.y, point.z]


func _godot(point: Vector3) -> Vector3:
	return Rig.g(point.x, point.y, point.z)
