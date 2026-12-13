extends Node3D

const RECEIVER := preload("res://rock/receiver.glb")
const NATURAL := preload("res://generated/moss001-mat-color.png")
const NEUTRAL := preload("res://generated/moss001-mat-neutral.png")
const NORMAL_GL := preload("res://generated/moss001-mat-normal-gl.png")
const TINTS := ["", "#D5B376", "#77BDB2"]

var camera := Camera3D.new()
var material := ShaderMaterial.new()
var tint := 0
var moss := true
var capture := ""


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if not arg.begins_with("--capture=") or not arg.trim_prefix("--capture=").is_absolute_path():
			push_error("Expected --capture=/absolute/path")
			get_tree().quit(1)
			return
		capture = arg.trim_prefix("--capture=")
	if not load_receiver():
		push_error("Missing or invalid rock/receiver.glb")
		get_tree().quit(1)
		return
	setup_stage()
	set_view(false)
	if capture.is_empty():
		return
	if DisplayServer.get_name() == "headless" or DirAccess.make_dir_recursive_absolute(capture) != OK:
		push_error("Capture requires a native window and writable directory.")
		get_tree().quit(1)
		return
	get_window().size = Vector2i(1440, 1080)
	for view in ["context", "detail"]:
		set_view(view == "detail")
		for variant in ["bare", "moss"]:
			set_moss(variant == "moss")
			for frame in 4:
				await RenderingServer.frame_post_draw
			var path := capture.path_join("%s-%s.png" % [view, variant])
			if get_viewport().get_texture().get_image().save_png(path) != OK:
				push_error("Failed to write " + path)
				get_tree().quit(1)
				return
	get_tree().quit()


func load_receiver() -> bool:
	var scene := RECEIVER.instantiate()
	add_child(scene)
	var meshes := scene.find_children("*", "MeshInstance3D", true, false)
	if meshes.size() != 1:
		return false
	var rock := meshes[0] as MeshInstance3D
	if rock == null or rock.mesh == null:
		return false
	material.shader = preload("res://rock/rock.gdshader")
	material.set_shader_parameter("moss_normal", NORMAL_GL)
	set_tint(0)
	rock.material_override = material
	return true


func setup_stage() -> void:
	var environment := Environment.new()
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.81, 0.88, 1.0)
	environment.ambient_light_energy = 0.36
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	environment.ssao_enabled = true
	environment.ssao_radius = 0.16
	environment.ssao_intensity = 2.8
	camera.environment = environment
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	camera.fov = 36.0
	camera.near = 0.015
	camera.far = 32.0
	add_child(camera)
	var sun := DirectionalLight3D.new()
	sun.position = Vector3(-3.9, 4.5, 2.3)
	sun.light_color = Color(1.0, 0.94, 0.82)
	sun.light_energy = 1.47
	sun.shadow_enabled = true
	sun.light_angular_distance = 5.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 5.0
	add_child(sun)
	sun.look_at(Vector3.ZERO)
	var floor_mesh := PlaneMesh.new()
	floor_mesh.size = Vector2(40.0, 40.0)
	var floor_material := StandardMaterial3D.new()
	floor_material.albedo_color = Color(0.167, 0.177, 0.185)
	floor_material.roughness = 1.0
	floor_mesh.material = floor_material
	var ground := MeshInstance3D.new()
	ground.mesh = floor_mesh
	add_child(ground)


func set_view(detail: bool) -> void:
	if detail:
		camera.position = Vector3(0.355, 0.625, 0.80)
		camera.look_at(Vector3(0.025, 0.365, 0.34))
	else:
		camera.position = Vector3(1.37, 1.74, 2.39)
		camera.look_at(Vector3(0.0, 0.27, 0.0))


func set_moss(enabled: bool) -> void:
	moss = enabled
	material.set_shader_parameter("show_moss", moss)


func set_tint(index: int) -> void:
	tint = index
	material.set_shader_parameter("moss_color", NATURAL if tint == 0 else NEUTRAL)
	material.set_shader_parameter("tinted", tint != 0)
	if tint != 0:
		var color := Color.html(TINTS[tint]).srgb_to_linear()
		material.set_shader_parameter("tint_linear", Vector3(color.r, color.g, color.b))


func _unhandled_key_input(event: InputEvent) -> void:
	if not capture.is_empty() or not event.is_pressed() or event.is_echo():
		return
	match event.physical_keycode:
		KEY_1: set_view(false)
		KEY_2: set_view(true)
		KEY_M: set_moss(not moss)
		KEY_C: set_tint((tint + 1) % TINTS.size())
		KEY_ESCAPE: get_tree().quit()
