extends Node3D

const Tuft := preload("res://meadow/tuft.gd")
const FIELDS := preload("res://meadow/fields.png")
const VIEWS := {
	"eye": [Vector3(1.34, 1.48, 4.1), Vector3(0.05, 0.16, -0.4), 54.0],
	"close": [Vector3(0.12, 0.52, 1.44), Vector3(-0.50, 0.22, 0.16), 49.0],
	"distant": [Vector3(3.2, 7.9, 11.0), Vector3(0.0, 0.0, 2.1), 40.0]
}

var camera := Camera3D.new()
var grass := ShaderMaterial.new()
var soil := ShaderMaterial.new()
var cells: Array[MultiMeshInstance3D] = []
var meshes: Array[ArrayMesh] = []
var macro_enabled := true
var capture := ""
var last_position := Vector3.INF


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if not arg.begins_with("--capture=") or not arg.trim_prefix("--capture=").is_absolute_path():
			push_error("Expected --capture=/absolute/path")
			get_tree().quit(1)
			return
		capture = arg.trim_prefix("--capture=")
	grass.shader = preload("res://meadow/grass.gdshader")
	grass.set_shader_parameter("leaf", preload("res://generated/meadow-blade.png"))
	soil.shader = preload("res://meadow/soil.gdshader")
	for mat in [soil, grass]:
		mat.set_shader_parameter("fields", FIELDS)
	stage()
	terrain()
	scatter()
	set_view("eye")
	if not capture.is_empty():
		await save_views()


func stage() -> void:
	var environment := Environment.new()
	environment.background_mode = Environment.BG_SKY
	var sky := ProceduralSkyMaterial.new()
	sky.sky_top_color = Color(0.29, 0.58, 0.82)
	sky.sky_horizon_color = Color(0.97, 0.96, 0.85)
	sky.sky_curve = 0.22
	environment.sky = Sky.new()
	environment.sky.sky_material = sky
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.81, 0.89, 1.0)
	environment.ambient_light_energy = 0.44
	environment.ssao_enabled = true
	environment.ssao_radius = 0.22
	environment.ssao_intensity = 2.8
	environment.fog_enabled = true
	environment.fog_density = 0.005
	environment.fog_light_color = Color(0.69, 0.79, 0.85)
	camera.environment = environment
	camera.near = 0.025
	camera.far = 60.0
	add_child(camera)
	var sun := DirectionalLight3D.new()
	sun.position = Vector3(-5.0, 4.5, 2.0)
	sun.light_color = Color(1.0, 0.94, 0.79)
	sun.light_energy = 1.65
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 20.0
	add_child(sun)
	sun.look_at(Vector3.ZERO)
	var scene := preload("res://rock/receiver.glb").instantiate() as Node3D
	add_child(scene)
	scene.position = Vector3(-1.0, elevation(-1, 0), 0)
	var rock := scene.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var moss := ShaderMaterial.new()
	moss.shader = preload("res://rock/rock.gdshader")
	moss.set_shader_parameter("moss_color", preload("res://generated/moss001-mat-color.png"))
	moss.set_shader_parameter("moss_normal", preload("res://generated/moss001-mat-normal-gl.png"))
	rock.material_override = moss


func elevation(x: float, z: float) -> float:
	var rim := smoothstep(6.0, 16.0, maxf(absf(x), absf(z)))
	return 0.11 * sin(0.68 * x + z * 0.26) + 0.09 * cos(z * 0.79) \
			+ rim * (1.25 + 0.65 * sin(x * 0.43 + z * 0.29))


func terrain() -> void:
	var mesh := PlaneMesh.new()
	mesh.size = Vector2(32, 32)
	mesh.subdivide_width = 95
	mesh.subdivide_depth = 95
	var surface := SurfaceTool.new()
	var arrays := mesh.get_mesh_arrays()
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	for i in vertices.size():
		vertices[i].y = elevation(vertices[i].x, vertices[i].z)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	surface.create_from_arrays(arrays)
	surface.generate_normals()
	var floor_mesh := MeshInstance3D.new()
	floor_mesh.mesh = surface.commit()
	floor_mesh.material_override = soil
	add_child(floor_mesh)


func scatter() -> void:
	var image := FIELDS.get_image()
	for variant in 3:
		for tier in 3:
			meshes.append(Tuft.build(variant, tier))
	for z in range(-16, 16, 4):
		for x in range(-16, 16, 4):
			var rng := RandomNumberGenerator.new()
			rng.seed = 30337 + z * 64 + x
			var groups := [[], [], []]
			for i in 900:
				var px := x + (i % 30 + rng.randf()) * (4.0 / 30.0)
				var pz := z + (floorf(i / 30.0) + rng.randf()) * (4.0 / 30.0)
				var cover := image.get_pixel(roundi((px + 16) * 8), roundi((pz + 16) * 8)).r
				if rng.randf() >= cover:
					continue
				var scale_factor := rng.randf_range(0.57, 1.22) * (0.46 + cover * 0.54)
				var basis := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * scale_factor)
				var root := Vector3(px - x - 2, elevation(px, pz) - 0.011, pz - z - 2)
				var variant := rng.randi_range(0, 11)
				# Reserve the moss receiver's elliptical footprint.
				if Vector2((px + 1.0) / 0.71, pz / 0.56).length_squared() < 1.0:
					continue
				var shape := 2 if variant == 2 else variant % 2
				groups[shape].append(
						Transform3D(basis, root))
			for variant in 3:
				if groups[variant].is_empty():
					continue
				var batch := MultiMesh.new()
				batch.transform_format = MultiMesh.TRANSFORM_3D
				batch.use_custom_data = true
				batch.mesh = meshes[variant * 3]
				batch.instance_count = groups[variant].size()
				for i in batch.instance_count:
					batch.set_instance_transform(i, groups[variant][i])
					batch.set_instance_custom_data(i, Color(rng.randf_range(0.67, 1.29), 0, 0))
				var cell := MultiMeshInstance3D.new()
				cell.position = Vector3(x + 2, 0, z + 2)
				cell.multimesh = batch
				cell.material_override = grass
				cell.set_meta("variant", variant)
				add_child(cell)
				cells.append(cell)


func update_lod() -> void:
	last_position = camera.position
	for cell in cells:
		var d := camera.position.distance_to(cell.position)
		# Interleaved cohorts switch independently within each four-metre square.
		var variant: int = cell.get_meta("variant")
		var clearance := (camera.position - cell.position).abs() - Vector3(2.0, 0.0, 2.0)
		var threshold := clearance.max(Vector3.ZERO).length() - variant * 0.45
		var tier := 0 if threshold < 3.0 else (1 if threshold < 7.0 else 2)
		var mesh := meshes[variant * 3 + tier]
		if cell.multimesh.mesh != mesh:
			cell.multimesh.mesh = mesh
		cell.visible = d < 30.0
		cell.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if tier == 2 \
				else GeometryInstance3D.SHADOW_CASTING_SETTING_ON


func set_view(view: String) -> void:
	camera.position = VIEWS[view][0]
	camera.look_at(VIEWS[view][1])
	camera.fov = VIEWS[view][2]
	update_lod()


func set_macro(enabled: bool) -> void:
	macro_enabled = enabled
	for mat in [grass, soil]:
		mat.set_shader_parameter("macro_enabled", enabled)


func _process(delta: float) -> void:
	if not capture.is_empty():
		return
	var move := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	if move.is_zero_approx():
		return
	var p := camera.position
	var offset := p.y - elevation(p.x, p.z)
	var direction := camera.basis * Vector3(move.x, 0, move.y)
	direction.y = 0
	p += direction.normalized() * delta * 2.6
	p.x = clampf(p.x, -13, 13)
	p.z = clampf(p.z, -13, 13)
	p.y = elevation(p.x, p.z) + offset
	camera.position = p
	if p.distance_to(last_position) > 0.3:
		update_lod()


func _unhandled_input(event: InputEvent) -> void:
	if not capture.is_empty():
		return
	if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		camera.rotation.y -= event.relative.x * 0.004
		camera.rotation.x = clampf(camera.rotation.x - event.relative.y * 0.004, -1.5, 1.4)
	if event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_1: set_view("eye")
			KEY_2: set_view("close")
			KEY_3: set_view("distant")
			KEY_M: set_macro(not macro_enabled)
			KEY_ESCAPE: get_tree().quit()


func save_views() -> void:
	if DisplayServer.get_name() == "headless" or DirAccess.make_dir_recursive_absolute(capture) != OK:
		push_error("Capture requires a native window and writable directory.")
		get_tree().quit(1)
		return
	get_window().size = Vector2i(1600, 1000)
	var stats := {}
	for view in VIEWS:
		set_view(view)
		for enabled in [true, false]:
			set_macro(enabled)
			for frame in 6:
				await RenderingServer.frame_post_draw
			var name_stem := "%s-%s" % [view, "macro" if enabled else "flat"]
			var image := get_viewport().get_texture().get_image()
			if image.save_png(capture.path_join(name_stem + ".png")) != OK:
				push_error("Failed to save " + name_stem)
				get_tree().quit(1)
				return
			stats[name_stem] = {
				"width": image.get_width(), "height": image.get_height(),
				"viewport_draw_calls": get_viewport().get_render_info(
						Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME),
				"viewport_primitives": get_viewport().get_render_info(
						Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
			}
	var file := FileAccess.open(capture.path_join("stats.json"), FileAccess.WRITE)
	if file == null:
		push_error("Failed to open stats.json")
		get_tree().quit(1)
		return
	file.store_string(JSON.stringify(stats, "\t") + "\n")
	file.close()
	get_tree().quit()
