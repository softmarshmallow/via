extends Node3D

const WALL_PATH := "res://generated/wall.glb"
const TUFT_PATH := "res://generated/tufts.json"
const COVERAGE_PATH := "res://generated/coverage.png"
const MOSS_COLOR_PATH := "res://generated/moss001-mat-color.png"
const MOSS_NEUTRAL_PATH := "res://generated/moss001-mat-neutral.png"
const MOSS_NORMAL_PATH := "res://generated/moss001-mat-normal-gl.png"
const WALL_SHADER := preload("res://wall_material.gdshader")

# Blender (X, Y, Z) becomes Godot (X, Z, -Y).
const PLAY_POSITION := Vector3(1.89, 1.60, 3.24)
const PLAY_TARGET := Vector3(-0.23, 1.03, 0.0)
const NEAR_POSITION := Vector3(-0.938, 0.975, 0.307)
const NEAR_TARGET := Vector3(-0.857, 0.865, 0.018)
const SUN_POSITION := Vector3(-4.9, 6.8, 4.2)
const HORIZONTAL_FOV := rad_to_deg(2.0 * atan(36.0 / 98.0))
const VARIANTS := ["surface", "tufts"]
const VIEWS := ["play", "near"]
const MOSS_TINTS := ["", "#D5B376", "#77BDB2"]
const MOSS_TINT_NAMES := ["Natural", "Dry straw", "Teal"]
const LINEAR_LUMA := Vector3(0.2126, 0.7152, 0.0722)

var camera: Camera3D
var wall_material: ShaderMaterial
var moss_color: Texture2D
var moss_neutral: Texture2D
var moss_tint := ""
var tufts: MultiMeshInstance3D
var hud: Label
var automation := false
var show_patina := false
var show_moss := true
var show_tufts := false
var camera_target: Vector3
var position_on_path := -1.0
var tuft_triangle_count := 0
var stone_surface_count := 0


func _ready() -> void:
	var options := parse_options()
	if options.is_empty():
		get_tree().quit(1)
		return

	var capture_dir: String = options.capture
	var benchmark_dir: String = options.benchmark
	automation = not capture_dir.is_empty() or not benchmark_dir.is_empty()
	if automation and DisplayServer.get_name() == "headless":
		push_error("Capture and benchmark require a native rendering window.")
		get_tree().quit(1)
		return
	if automation:
		get_window().size = Vector2i(options.width, options.height)

	if not load_wall():
		get_tree().quit(1)
		return
	set_moss_tint(options.moss_tint)
	if automation and not load_tufts():
		get_tree().quit(1)
		return
	setup_stage()
	set_view("play")
	set_variant("surface")
	if not automation:
		setup_hud()
		return

	if not benchmark_dir.is_empty() and not await run_benchmark(benchmark_dir, options):
		get_tree().quit(1)
		return
	if not capture_dir.is_empty() and not await run_capture(capture_dir, options.path_frames, options.verify_patina != 0):
		get_tree().quit(1)
		return
	get_tree().quit()


func parse_options() -> Dictionary:
	var options := {
		"capture": "", "benchmark": "", "width": 960, "height": 700,
		"path_frames": 48, "warmup": 60, "samples": 120, "cycles": 2, "verify_patina": 0,
		"moss_tint": "",
	}
	for arg in OS.get_cmdline_user_args():
		var parts := arg.trim_prefix("--").split("=", false, 1)
		var key := parts[0].replace("-", "_") if not parts.is_empty() else ""
		if not arg.begins_with("--") or parts.size() != 2 or not options.has(key):
			push_error("Expected a supported --key=value option, got %s." % arg)
			return {}
		if key in ["capture", "benchmark"]:
			if not parts[1].is_absolute_path():
				push_error("--%s requires an absolute output path." % key)
				return {}
			options[key] = parts[1]
		elif key == "moss_tint":
			var tint := parts[1]
			if tint.length() != 7 or not tint.begins_with("#") or not Color.html_is_valid(tint):
				push_error("--moss-tint requires a #RRGGBB sRGB color.")
				return {}
			options[key] = tint.to_upper()
		elif parts[1].is_valid_int() and parts[1].to_int() > 0:
			options[key] = parts[1].to_int()
		else:
			push_error("--%s requires a positive integer." % parts[0])
			return {}
	return options


func load_wall() -> bool:
	for path in [WALL_PATH, COVERAGE_PATH, MOSS_COLOR_PATH, MOSS_NEUTRAL_PATH, MOSS_NORMAL_PATH]:
		if not ResourceLoader.exists(path):
			push_error("Generate and import the fixture before opening the viewer. Missing %s." % path)
			return false
	var scene := load(WALL_PATH) as PackedScene
	wall_material = ShaderMaterial.new()
	wall_material.shader = WALL_SHADER
	wall_material.set_shader_parameter("coverage", load(COVERAGE_PATH))
	moss_color = load(MOSS_COLOR_PATH)
	moss_neutral = load(MOSS_NEUTRAL_PATH)
	wall_material.set_shader_parameter("moss_color", moss_color)
	wall_material.set_shader_parameter("moss_normal", load(MOSS_NORMAL_PATH))
	var mortar := mineral_material(Vector3(0.074, 0.056, 0.038), 85.0)
	var earth := mineral_material(Vector3(0.064, 0.050, 0.035), 52.0)

	var wall := scene.instantiate()
	add_child(wall)
	for node in wall.find_children("*", "MeshInstance3D", true, false):
		var instance := node as MeshInstance3D
		for index in instance.mesh.get_surface_count():
			var surface := instance.mesh.surface_get_material(index)
			if surface == null:
				continue
			match surface.resource_name:
				"Stone":
					instance.set_surface_override_material(index, wall_material)
					stone_surface_count += 1
				"Mortar": instance.set_surface_override_material(index, mortar)
				"Earth": instance.set_surface_override_material(index, earth)
	if stone_surface_count == 0:
		push_error("The generated wall has no Stone material to receive moss.")
		return false
	return true


func mineral_material(color: Vector3, frequency: float) -> ShaderMaterial:
	var material := wall_material.duplicate() as ShaderMaterial
	material.set_shader_parameter("stone_receiver", false)
	material.set_shader_parameter("mineral_color", color)
	material.set_shader_parameter("texture_frequency", frequency)
	return material


func load_tufts() -> bool:
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(TUFT_PATH))
	if not data is Array or data.is_empty():
		push_error("The fixture needs a generated tuft placement array.")
		return false
	var instances := MultiMesh.new()
	instances.transform_format = MultiMesh.TRANSFORM_3D
	instances.use_colors = true
	instances.instance_count = data.size()
	for index in data.size():
		var entry: Dictionary = data[index]
		var position := array_vector(entry.position)
		var normal := array_vector(entry.normal).normalized()
		var tangent := Vector3.RIGHT.slide(normal).normalized()
		if tangent.length_squared() < 0.1:
			tangent = Vector3.FORWARD.slide(normal).normalized()
		var orientation := Basis(tangent, normal, tangent.cross(normal))
		orientation = orientation.rotated(normal, float(index) * 2.39996323)
		orientation = orientation.scaled(Vector3.ONE * float(entry.scale))
		instances.set_instance_transform(index, Transform3D(orientation, position))

	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.roughness = 0.92
	tufts = MultiMeshInstance3D.new()
	tufts.name = "Tufts"
	tufts.multimesh = instances
	tufts.material_override = material
	tufts.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	update_tuft_tint()
	add_child(tufts)
	return true


func update_tuft_tint() -> void:
	var tinted := not moss_tint.is_empty()
	var instances := tufts.multimesh
	instances.mesh = tuft_mesh(tinted)
	for index in instances.instance_count:
		var variation := 0.5 + 0.5 * sin(float(index) * 1.769)
		var color := Color(0.67, 0.83, 0.51).lerp(Color(0.95, 0.95, 0.71), variation)
		instances.set_instance_color(index, neutral_color(color) if tinted else color)
	var material := tufts.material_override as StandardMaterial3D
	material.albedo_color = Color.html(moss_tint) if tinted else Color.WHITE


func neutral_color(color: Color) -> Color:
	var luminance := Vector3(color.r, color.g, color.b).dot(LINEAR_LUMA)
	return Color(luminance, luminance, luminance)


func tuft_mesh(tinted: bool) -> ArrayMesh:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var shoot_count := 5
	var stem_color := Color(0.060, 0.100, 0.028)
	var leaf_color := Color(0.115, 0.155, 0.047)
	var tip_color := Color(0.163, 0.204, 0.069)
	if tinted:
		stem_color = neutral_color(stem_color)
		leaf_color = neutral_color(leaf_color)
		tip_color = neutral_color(tip_color)
	for shoot in shoot_count:
		var angle := float(shoot) * 2.39996323
		var radial := Vector3(cos(angle), 0.0, sin(angle))
		var side := Vector3(-radial.z, 0.0, radial.x)
		var reach := 0.008 + 0.004 * float(shoot % 3) / 2.0
		var rise := 0.004 + 0.005 * float(shoot % 4) / 3.0
		var root := radial * 0.0007
		var tip := radial * reach + Vector3.UP * rise
		add_tuft_face(surface, root - side * 0.0004, root + side * 0.0004, tip, stem_color)
		for leaf in 4:
			var offset := 0.32 + 0.16 * float(leaf)
			var base := root.lerp(tip, offset)
			var leaf_side := side if (shoot + leaf) % 2 == 0 else -side
			var leaf_tip := base + leaf_side * (0.0042 - 0.0005 * float(leaf)) + radial * 0.0016
			leaf_tip += Vector3.UP * (0.0008 + 0.0005 * float(leaf % 3))
			var edge := base.lerp(leaf_tip, 0.47)
			var ridge := edge + Vector3.UP * 0.0007
			add_tuft_face(surface, base, edge - radial * 0.0010, leaf_tip, leaf_color)
			add_tuft_face(surface, base, leaf_tip, ridge, tip_color)
	tuft_triangle_count = shoot_count * (1 + 4 * 2)
	surface.generate_normals()
	return surface.commit()


func add_tuft_face(surface: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, color: Color) -> void:
	for point in [a, b, c]:
		surface.set_color(color)
		surface.add_vertex(point)


func array_vector(value: Array) -> Vector3:
	return Vector3(value[0], value[1], value[2])


func setup_stage() -> void:
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.11, 0.15, 0.085)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.77, 0.82, 0.9)
	environment.ambient_light_energy = 0.28
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)

	var sun := DirectionalLight3D.new()
	sun.position = SUN_POSITION
	sun.light_color = Color(1.0, 0.97, 0.91)
	sun.light_energy = 1.12
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 14.0
	add_child(sun)
	sun.look_at(PLAY_TARGET)

	var backdrop := MeshInstance3D.new()
	var garden := QuadMesh.new()
	garden.size = Vector2(16.0, 8.0)
	backdrop.mesh = garden
	backdrop.position = Vector3(0.0, 2.0, -3.3)
	backdrop.material_override = mineral_material(Vector3(0.075, 0.101, 0.042), 8.0)
	backdrop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(backdrop)

	camera = Camera3D.new()
	camera.current = true
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	camera.fov = HORIZONTAL_FOV
	camera.near = 0.035
	camera.far = 20.0
	add_child(camera)


func set_view(view: String) -> void:
	position_on_path = -1.0
	if view == "play":
		look(PLAY_POSITION, PLAY_TARGET)
	else:
		look(NEAR_POSITION, NEAR_TARGET)


func set_variant(variant: String) -> void:
	var requested := variant == "tufts"
	if requested and tufts == null and not load_tufts():
		return
	show_tufts = requested
	if tufts != null:
		tufts.visible = show_moss and show_tufts
	update_hud()


func look(position: Vector3, target: Vector3) -> void:
	camera.position = position
	camera_target = target
	camera.look_at(target)


func grazing_path(progress: float) -> Array[Vector3]:
	var offset := lerpf(-0.25, 0.31, progress)
	var arc := sin(progress * PI)
	var center := NEAR_POSITION + Vector3(offset, -0.032 + 0.030 * arc, 0.08 + 0.05 * arc)
	var target := NEAR_TARGET + Vector3(offset + 0.03, -0.065, 0.0)
	return [center, target]


func set_path(progress: float) -> void:
	var pose := grazing_path(progress)
	look(pose[0], pose[1])


func setup_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Label.new()
	hud.position = Vector2(14.0, 12.0)
	hud.add_theme_color_override("font_shadow_color", Color.BLACK)
	hud.add_theme_constant_override("shadow_offset_x", 1)
	hud.add_theme_constant_override("shadow_offset_y", 2)
	layer.add_child(hud)
	update_hud()


func update_hud() -> void:
	if hud != null:
		var moss := "Surface + tufts" if show_tufts else "Surface only"
		if not show_moss:
			moss = "Moss off"
		var patina := "on" if show_patina else "off"
		var preset := MOSS_TINTS.find(moss_tint)
		var tint_name: String = MOSS_TINT_NAMES[preset] if preset >= 0 else moss_tint
		hud.text = "%s   ·   %s   ·   Patina %s\n1 Player   2 Near   G Graze   M Moss   T Tufts   C Tint   P Patina\nDrag to orbit   Scroll to dolly" % [moss, tint_name, patina]


func _unhandled_key_input(event: InputEvent) -> void:
	if automation or not event.is_pressed() or event.is_echo():
		return
	match event.physical_keycode:
		KEY_1: set_view("play")
		KEY_2: set_view("near")
		KEY_G:
			position_on_path = 0.0 if position_on_path < 0.0 else -1.0
			if position_on_path >= 0.0:
				set_path(0.0)
		KEY_M: set_moss(not show_moss)
		KEY_T: set_variant("surface" if show_tufts else "tufts")
		KEY_C:
			var next := (MOSS_TINTS.find(moss_tint) + 1) % MOSS_TINTS.size()
			set_moss_tint(MOSS_TINTS[next])
		KEY_P:
			set_patina(not show_patina)
		KEY_ESCAPE: get_tree().quit()


func _unhandled_input(event: InputEvent) -> void:
	if automation:
		return
	var offset := camera.position - camera_target
	if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
		position_on_path = -1.0
		var yaw: float = atan2(offset.x, offset.z) - event.relative.x * 0.006
		var pitch: float = asin(clampf(offset.normalized().y, -1.0, 1.0)) + event.relative.y * 0.006
		yaw = clampf(yaw, -1.25, 1.25)
		pitch = clampf(pitch, -0.32, 1.05)
		var direction := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
		var distance := maxf(offset.length(), 0.15 / direction.z)
		look(camera_target + direction * distance, camera_target)
	elif event is InputEventMouseButton and event.pressed:
		var factor := 1.0
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			factor = 0.87
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			factor = 1.15
		if factor != 1.0:
			position_on_path = -1.0
			var direction := offset.normalized()
			var distance := clampf(offset.length() * factor, 0.15 / direction.z, 8.0)
			look(camera_target + direction * distance, camera_target)


func set_moss(enabled: bool) -> void:
	show_moss = enabled
	if tufts != null:
		tufts.visible = show_moss and show_tufts
	wall_material.set_shader_parameter("show_moss", enabled)
	update_hud()


func set_moss_tint(value: String) -> void:
	moss_tint = value
	var tinted := not value.is_empty()
	wall_material.set_shader_parameter("moss_color", moss_neutral if tinted else moss_color)
	wall_material.set_shader_parameter("use_moss_tint", tinted)
	if tinted:
		var linear := Color.html(value).srgb_to_linear()
		wall_material.set_shader_parameter("moss_tint_linear", Vector3(linear.r, linear.g, linear.b))
	if tufts != null:
		update_tuft_tint()
	update_hud()


func set_patina(enabled: bool) -> void:
	show_patina = enabled
	wall_material.set_shader_parameter("show_patina", enabled)
	update_hud()


func _process(delta: float) -> void:
	if automation or position_on_path < 0.0:
		return
	position_on_path += delta / 3.0
	set_path(minf(position_on_path, 1.0))
	if position_on_path >= 1.0:
		position_on_path = -1.0


func run_capture(output: String, path_frames: int, verify_patina: bool) -> bool:
	if not make_directory(output):
		return false
	var receipt := run_context()
	receipt["views"] = {}
	receipt["path_frames_per_variant"] = path_frames
	receipt["path_poses"] = []
	for index in path_frames:
		var pose := grazing_path(path_progress(index, path_frames))
		receipt.path_poses.append(camera_record(pose[0], pose[1]))
	for view in VIEWS:
		set_view(view)
		var target := PLAY_TARGET if view == "play" else NEAR_TARGET
		receipt.views[view] = {"camera": camera_record(camera.position, target), "images": {}}
		for variant in VARIANTS:
			set_variant(variant)
			await next_render()
			await next_render()
			var image_name := "%s-%s.png" % [view, variant]
			if not save_frame(output.path_join(image_name)):
				return false
			receipt.views[view].images[variant] = image_name
	for variant in VARIANTS:
		set_variant(variant)
		var path_directory := output.path_join("graze-" + variant)
		if not make_directory(path_directory):
			return false
		for index in path_frames:
			set_path(path_progress(index, path_frames))
			await next_render()
			if not save_frame(path_directory.path_join("%04d.png" % index)):
				return false
	if verify_patina:
		set_view("play")
		set_variant("surface")
		var checks := {
			"surface-patina": {"moss": true, "patina": true},
			"bare": {"moss": false, "patina": false},
			"bare-patina": {"moss": false, "patina": true},
		}
		for check_name in checks:
			set_moss(checks[check_name].moss)
			set_patina(checks[check_name].patina)
			await next_render()
			await next_render()
			var image_name := "play-%s.png" % check_name
			if not save_frame(output.path_join(image_name)):
				return false
			checks[check_name]["image"] = image_name
		set_moss(true)
		set_patina(false)
		receipt["switch_verification_stills"] = checks
	return write_json(output.path_join("capture.json"), receipt)


func path_progress(index: int, count: int) -> float:
	return float(index) / float(maxi(1, count - 1))


func camera_record(position: Vector3, target: Vector3) -> Dictionary:
	return {
		"position_m": [position.x, position.y, position.z],
		"target_m": [target.x, target.y, target.z],
		"horizontal_fov_degrees": camera.fov,
		"near_clip_m": camera.near,
	}


func save_frame(path: String) -> bool:
	var image := get_viewport().get_texture().get_image()
	if image == null or image.is_empty() or image.save_png(path) != OK:
		push_error("Could not save viewport image: %s" % path)
		return false
	return true


func next_render() -> void:
	await get_tree().process_frame
	await RenderingServer.frame_post_draw


func run_benchmark(output: String, options: Dictionary) -> bool:
	if not make_directory(output):
		return false
	var viewport := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(viewport, true)
	await next_render()
	await next_render()
	var receipt := run_context()
	receipt["warmup_frames_per_pass"] = options.warmup
	receipt["samples_per_pass"] = options.samples
	receipt["abba_cycles_per_view"] = options.cycles
	receipt["pretimed_warmup_frames_per_variant"] = options.warmup
	receipt["passes"] = []
	receipt["combined"] = {}
	for view in VIEWS:
		set_view(view)
		var combined := {
			"surface": {"viewport_gpu_ms": [], "viewport_cpu_ms": []},
			"tufts": {"viewport_gpu_ms": [], "viewport_cpu_ms": []},
		}
		for variant in VARIANTS:
			await warm_variant(variant, options.warmup)
		var order := ["surface", "tufts", "tufts", "surface"]
		for pass_index in int(options.cycles) * order.size():
			var variant: String = order[pass_index % order.size()]
			await warm_variant(variant, options.warmup)

			var cpu: Array[float] = []
			var gpu: Array[float] = []
			for _sample in int(options.samples):
				await next_render()
				cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(viewport))
				gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(viewport))

			combined[variant].viewport_cpu_ms.append_array(cpu)
			combined[variant].viewport_gpu_ms.append_array(gpu)
			receipt.passes.append({
				"view": view, "variant": variant, "pass": pass_index + 1,
				"abba_cycle": floori(float(pass_index) / order.size()) + 1,
				"render_counts": viewport_counts(viewport),
				"viewport_cpu_ms": summarize_samples(cpu),
				"viewport_gpu_ms": summarize_samples(gpu),
				"samples_cpu_ms": cpu,
				"samples_gpu_ms": gpu,
			})
		for variant in VARIANTS:
			for metric in ["viewport_cpu_ms", "viewport_gpu_ms"]:
				combined[variant][metric] = summarize_samples(combined[variant][metric])
		receipt.combined[view] = combined
	RenderingServer.viewport_set_measure_render_time(viewport, false)
	return write_json(output.path_join("benchmark.json"), receipt)


func warm_variant(variant: String, frames: int) -> void:
	set_variant(variant)
	for _frame in frames:
		await next_render()


func viewport_counts(viewport: RID) -> Dictionary:
	var counts := {}
	for pass_key in ["visible", "shadow"]:
		var pass_type := RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE
		if pass_key == "shadow":
			pass_type = RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW
		counts[pass_key] = {
			"objects": RenderingServer.viewport_get_render_info(viewport, pass_type,
				RenderingServer.VIEWPORT_RENDER_INFO_OBJECTS_IN_FRAME),
			"primitives": RenderingServer.viewport_get_render_info(viewport, pass_type,
				RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME),
			"draw_calls": RenderingServer.viewport_get_render_info(viewport, pass_type,
				RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME),
		}
	return counts


func summarize_samples(raw: Array) -> Dictionary:
	var times: Array[float] = []
	for value in raw:
		if is_finite(value) and value > 0.0:
			times.append(value)
	var stats := {
		"collected": raw.size(), "positive": times.size(), "available": not times.is_empty(),
		"min": null, "median": null, "p95": null, "max": null,
	}
	if not times.is_empty():
		times.sort()
		var middle := times.size() >> 1
		stats.min = times.front()
		stats.median = times[middle] if times.size() % 2 else (times[middle - 1] + times[middle]) * 0.5
		stats.p95 = times[maxi(0, ceili(times.size() * 0.95) - 1)]
		stats.max = times.back()
	return stats


func run_context() -> Dictionary:
	var size := get_viewport().get_visible_rect().size
	var files := {}
	var source := {}
	for file in ["project.godot", "main.tscn", "wall_review.gd", "wall_material.gdshader"]:
		source[file] = FileAccess.get_sha256("res://" + file)
	for path in [WALL_PATH, TUFT_PATH, COVERAGE_PATH, MOSS_COLOR_PATH, MOSS_NEUTRAL_PATH, MOSS_NORMAL_PATH]:
		files[path.get_file()] = FileAccess.get_sha256(path)
	return {
		"godot": Engine.get_version_info().string,
		"os": OS.get_name(),
		"display_driver": DisplayServer.get_name(),
		"rendering_method": RenderingServer.get_current_rendering_method(),
		"rendering_driver": RenderingServer.get_current_rendering_driver_name(),
		"adapter_name": RenderingServer.get_video_adapter_name(),
		"adapter_vendor": RenderingServer.get_video_adapter_vendor(),
		"adapter_api_version": RenderingServer.get_video_adapter_api_version(),
		"resolution": [int(size.x), int(size.y)],
		"msaa_3d": get_viewport().msaa_3d,
		"vsync_mode": DisplayServer.window_get_vsync_mode(),
		"max_fps": Engine.max_fps,
		"patina": show_patina,
		"moss_tint_srgb": null if moss_tint.is_empty() else moss_tint,
		"stone_surfaces": stone_surface_count,
		"tufts": {
			"surface_instances": 0, "tufts_instances": tufts.multimesh.instance_count,
			"triangles_per_instance": tuft_triangle_count, "casts_shadows": false,
		},
		"fixture_sha256": files,
		"viewer_source_sha256": source,
		"cameras": {
			"play": camera_record(PLAY_POSITION, PLAY_TARGET),
			"near": camera_record(NEAR_POSITION, NEAR_TARGET),
		},
		"sun": {"position_m": [SUN_POSITION.x, SUN_POSITION.y, SUN_POSITION.z],
			"target_m": [PLAY_TARGET.x, PLAY_TARGET.y, PLAY_TARGET.z], "energy": 1.12},
	}


func make_directory(path: String) -> bool:
	if DirAccess.make_dir_recursive_absolute(path) == OK:
		return true
	push_error("Could not create output directory: %s" % path)
	return false


func write_json(path: String, value: Dictionary) -> bool:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		push_error("Could not write receipt: %s" % path)
		return false
	file.store_string(JSON.stringify(value, "\t") + "\n")
	return true
