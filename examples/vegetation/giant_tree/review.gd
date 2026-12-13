extends Node3D

const MODEL := "res://generated/ancient.glb"
const VIEWS := [
	["whole", Vector3(78, 3.2, 21), Vector3(1, 26, -3.5), 45.0],
	["roots", Vector3(9.5, 1.6, 9.5), Vector3(-4, 8.2, 4.0), 72.0],
	["canopy", Vector3(31, 33, 7), Vector3(29, 33.7, 9), 25.0],
]

var camera := Camera3D.new()
var pivot: Vector3
var capturing := false
var grain := NoiseTexture2D.new()


func _ready() -> void:
	if not ResourceLoader.exists(MODEL):
		push_error("Prepare and import %s before opening the review." % MODEL)
		get_tree().quit(1)
		return
	var scene := load(MODEL) as PackedScene
	if scene == null:
		push_error("Could not load %s." % MODEL)
		get_tree().quit(1)
		return
	var tree := scene.instantiate()
	add_child(tree)
	# Imported materials are shared by all instances of each branch mesh.
	for node in find_children("*", "MeshInstance3D", true, false):
		var mesh := (node as MeshInstance3D).mesh
		for index in mesh.get_surface_count():
			var material := mesh.surface_get_material(index) as StandardMaterial3D
			if material:
				material.vertex_color_use_as_albedo = true
	_stage()
	add_child(camera)
	_view(0)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture="):
			capturing = true
			get_tree().quit(await _capture(arg.trim_prefix("--capture=")))
			return


func _stage() -> void:
	var sky := ProceduralSkyMaterial.new()
	sky.sky_top_color = Color("2c608b")
	sky.sky_horizon_color = Color("ffeccc")
	sky.sky_curve = 0.155
	sky.ground_horizon_color = sky.sky_horizon_color
	sky.ground_bottom_color = Color("564938")
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("c2d6ee")
	env.ambient_light_energy = 0.64
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_white = 2.6
	env.ssao_enabled = true
	env.ssao_radius = 1.8
	env.ssao_intensity = 2.7
	env.fog_enabled = true
	env.fog_light_color = Color("ffecd4")
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_depth_begin = 20.0
	env.fog_depth_end = 375.0
	env.fog_depth_curve = 1.85
	env.fog_density = 0.84
	env.fog_sky_affect = 0.0
	get_viewport().world_3d.environment = env

	var sun := DirectionalLight3D.new()
	add_child(sun)
	sun.look_at(Vector3(-0.82, -0.43, 0.58))
	sun.light_color = Color("ffe2b1")
	sun.light_energy = 3.1
	sun.light_angular_distance = 1.2
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 160.0
	sun.directional_shadow_blend_splits = true

	var noise := FastNoiseLite.new()
	noise.frequency = 0.024
	grain.noise = noise
	grain.seamless = true
	var material := ShaderMaterial.new()
	material.shader = preload("res://ground.gdshader")
	material.set_shader_parameter("grain", grain)
	var floor_mesh := PlaneMesh.new()
	floor_mesh.size = Vector2(900, 900)
	floor_mesh.subdivide_width = 140
	floor_mesh.subdivide_depth = 140
	var ground := MeshInstance3D.new()
	ground.mesh = floor_mesh
	ground.material_override = material
	ground.position.y = -0.025
	add_child(ground)


func _view(index: int) -> void:
	var view: Array = VIEWS[index]
	pivot = view[2]
	camera.position = view[1]
	camera.fov = view[3]
	camera.look_at(pivot)


func _unhandled_input(event: InputEvent) -> void:
	if capturing:
		return
	if event is InputEventKey and event.pressed:
		if event.keycode >= KEY_1 and event.keycode < KEY_1 + VIEWS.size():
			_view(event.keycode - KEY_1)
		return
	var offset := camera.position - pivot
	if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
		offset = offset.rotated(Vector3.UP, -event.relative.x * 0.005)
		var tilt := offset.rotated(camera.basis.x, -event.relative.y * 0.005)
		if absf(tilt.normalized().y) < 0.99:
			offset = tilt
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			offset *= 0.9
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			offset /= 0.9
	else:
		return
	camera.position = pivot + offset.normalized() * clampf(offset.length(), 0.3, 145.0)
	camera.position.y = maxf(camera.position.y, 0.2)
	camera.look_at(pivot)


func _capture(directory: String) -> int:
	if DisplayServer.get_name() == "headless" or not directory.is_absolute_path():
		push_error("Capture requires a native rendering window and an absolute directory.")
		return 1
	if DirAccess.make_dir_recursive_absolute(directory) != OK:
		push_error("Cannot create %s." % directory)
		return 1
	if grain.get_image() == null:
		await grain.changed
	for index in VIEWS.size():
		_view(index)
		for frame in 12:
			await RenderingServer.frame_post_draw
		var path := directory.path_join("%s.png" % VIEWS[index][0])
		if get_viewport().get_texture().get_image().save_png(path) != OK:
			push_error("Cannot save %s." % path)
			return 1
	return 0
