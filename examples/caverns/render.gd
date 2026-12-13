extends SceneTree
## Matte review of the ordinary Via loader's scene. Cameras stay in the world
## frame so a change to the recipe or anchor does not reframe the comparison.

const Loader := preload("res://addons/via_loader/loader.gd")
const Rig := preload("res://rig.gd")

var args := OS.get_cmdline_user_args()


func _initialize() -> void:
	_render.call_deferred()


func _render() -> void:
	if args.size() != 3 or args[2] not in ["chamber", "ledges"] or DisplayServer.get_name() == "headless":
		printerr("Expected BUILD OUTPUT chamber|ledges and a graphical Godot renderer")
		quit(2)
		return

	var scene := Loader.new().make(args[0], {})
	if scene == null or DirAccess.make_dir_recursive_absolute(args[1]) != OK:
		quit(1)
		return

	var viewport := SubViewport.new()
	viewport.size = Vector2i(1000, 600)
	viewport.msaa_3d = Viewport.MSAA_4X
	viewport.world_3d = World3D.new()
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	viewport.add_child(scene)
	Rig.rig(viewport)
	var world := viewport.get_child(1) as WorldEnvironment
	world.environment.ambient_light_energy = 0.34
	var sun := viewport.get_child(2) as DirectionalLight3D
	sun.light_energy = 0.33

	var camera := Camera3D.new()
	camera.near = 0.07
	camera.far = 140.0
	viewport.add_child(camera)
	camera.make_current()
	var views := {
		"entry": [Vector3(32, 12, 2.4), Vector3(32, 29, 2.0), 54.0],
		"site": [Vector3(46, 1, 11), Vector3(46, 30, 5), 72.0],
		"throat": [Vector3(32, 27, 1.65), Vector3(32, 46, 3.6), 73.0],
		"interior": [Vector3(32.4, 35, 1.65), Vector3(33.5, 57, 4.35), 73.0],
		"overhead": [Vector3(41, 34, 27), Vector3(30, 48, 14), 51.0],
	}
	if args[2] == "ledges":
		views.erase("site")
		views.erase("throat")
		views.interior = [Vector3(32, 27, 1.65), Vector3(31.5, 44, 4.5), 75.0]
		views.overhead = [Vector3(21.75, 39.5, 4.65), Vector3(36, 50, 2), 80.0]
	_fill(viewport, Vector3(34, 28, 1.5), 1.0, 18.0)
	_fill(viewport, Vector3(29, 43, 5.5), 1.65, 22.0)
	if args[2] == "chamber":
		_fill(viewport, Vector3(30, 48, 10.9), 2.0, 15.0)

	for label: String in views:
		var pose: Array = views[label]
		camera.fov = pose[2]
		camera.look_at_from_position(_godot(pose[0]), _godot(pose[1]))
		for frame in 6:
			await RenderingServer.frame_post_draw
		var image := viewport.get_texture().get_image()
		var file := args[1].path_join(label + ".png")
		if image.save_png(file) != OK:
			printerr("Cannot save ", file)
			quit(1)
			return
		print(file)
	quit()


func _godot(point: Vector3) -> Vector3:
	return Rig.g(point.x, point.y, point.z)


func _fill(viewport: SubViewport, point: Vector3, energy: float, distance: float) -> void:
	var light := OmniLight3D.new()
	light.light_energy = energy
	light.light_specular = 0.0
	light.omni_range = distance
	light.position = _godot(point)
	viewport.add_child(light)
