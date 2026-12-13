extends SceneTree
## Render four cave views from a compiled Via coast build using the normal Godot reader.
## Run from the Via repository root with the Forward+ renderer:
## godot --path engines/godot --rendering-method forward_plus \
##   --script "$PWD/examples/coast/cavern_showcase.gd" -- "$PWD/build/coast" "$PWD/build/coast-views"

class CavernShowcase extends "res://showcase.gd":
	# Positions use the cave's mouth frame. Cycles also renders lower and upper.
	const VIEWS := {
		"lower": [Vector3(0.65, 9.5, 1.69), Vector3(-1.6, 25.0, 6.1), 56.0],
		"upper": [Vector3(5.30, 28.5, 6.64), Vector3(-3.60, 25.9, 3.1), 51.4],
		"light-court": [Vector3(7.10, 28.6, 1.66), Vector3(-3.1, 27.20, 4.72), 74.0],
		"shelf-edge": [Vector3(5.37, 30.2, 6.65), Vector3(-3.65, 24.7, 3.61), 56.0],
	}
	var mouth: Vector3
	var bearing: Vector2
	var output: String

	func _ready() -> void:
		var args := OS.get_cmdline_user_args()
		if args.size() != 2:
			_fail("expected a compiled coast build directory and an output directory", 2)
			return
		build = _abs(args[0])
		output = _abs(args[1])
		_park_window()
		_run.call_deferred()

	func _fail(message: String, code: int) -> void:
		printerr("cavern showcase: " + message)
		get_tree().quit(code)

	func _survey() -> bool:
		var manifest: Variant = JSON.parse_string(FileAccess.get_file_as_string(build.path_join("manifest.json")))
		if not manifest is Dictionary:
			return false
		var file := build.path_join(str(manifest.get("features", "features.json")))
		var report: Variant = JSON.parse_string(FileAccess.get_file_as_string(file))
		if not report is Dictionary:
			return false
		for feature: Dictionary in report.get("features", []):
			if feature.get("name") != "sea_cave":
				continue
			var points: Array = feature.get("points", [])
			if points.size() < 2:
				return false
			var attrs: Dictionary = feature.get("attrs", {})
			var first: Array = points[0]
			var second: Array = points[1]
			bearing = Vector2(second[0] - first[0], second[1] - first[1]).normalized()
			mouth = Vector3(first[0], first[1], attrs.get("z0", first[2]))
			return not bearing.is_zero_approx()
		return false

	func _point(local: Vector3) -> Vector3:
		var e := mouth.x + bearing.y * local.x + bearing.x * local.y
		var n := mouth.y - bearing.x * local.x + bearing.y * local.y
		return Rig.g(e, n, mouth.z + local.z)

	func _rig(vp: SubViewport) -> void:
		var environment := Environment.new()
		environment.background_mode = Environment.BG_SKY
		environment.sky = Sky.new()
		var sky := ProceduralSkyMaterial.new()
		sky.sky_top_color = Color(0.57, 0.73, 0.92)
		sky.sky_horizon_color = Color(0.76, 0.84, 0.94)
		sky.ground_horizon_color = sky.sky_horizon_color
		sky.ground_bottom_color = sky.sky_horizon_color
		environment.sky.sky_material = sky
		environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		environment.ambient_light_color = Color(0.68, 0.76, 0.89)
		environment.ambient_light_energy = 0.11
		environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
		environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
		environment.tonemap_white = 5.0
		environment.ssao_enabled = true
		environment.ssao_radius = 1.0
		environment.ssao_intensity = 1.55
		environment.volumetric_fog_enabled = true
		environment.volumetric_fog_density = 0.0014
		environment.volumetric_fog_albedo = Color(0.94, 0.97, 1.0)
		environment.volumetric_fog_length = 46.0
		environment.volumetric_fog_anisotropy = 0.12
		environment.volumetric_fog_ambient_inject = 0.0
		environment.volumetric_fog_sky_affect = 0.0
		var world := WorldEnvironment.new()
		world.environment = environment
		vp.add_child(world)

		var sun := DirectionalLight3D.new()
		sun.name = "Sun through the solution shaft"
		sun.light_color = Color(0.82, 0.91, 1.0)
		sun.light_energy = 2.05
		sun.light_angular_distance = 2.15
		sun.light_volumetric_fog_energy = 0.20
		sun.shadow_enabled = true
		sun.shadow_blur = 0.9
		sun.directional_shadow_max_distance = 62.0
		sun.directional_shadow_blend_splits = true
		vp.add_child(sun)
		sun.look_at_from_position(_point(Vector3(-4.5, 26.0, 22.0)), _point(Vector3(1.5, 28.0, 0.0)))

		var aperture := Vector3(-3.7, 25.55, 13.2)
		var floor := Vector3(0.8, 30.2, 0.05)
		_shaft_haze(vp, aperture, floor)
		_bounce(vp, "Diffuse aperture daylight", aperture, floor,
			Color(0.95, 0.97, 1.0), 3.8, 25.0, 11.5, 9.4)
		_bounce(vp, "Beach skylight", Vector3(0, -1.9, 2.04), Vector3(0.2, 9.5, 1.2),
			Color(0.73, 0.83, 0.97), 1.6, 18.0, 40.0)
		_bounce(vp, "Daylight returned from the east landing", Vector3(1.5, 28.8, 1.7), Vector3(6.5, 27.5, 8.9),
			Color(1.0, 0.87, 0.72), 2.7, 17.0, 68.0)
		_bounce(vp, "Warm bounce onto exposed vault", Vector3(2.1, 25.5, 2.1), Vector3(3.0, 26.7, 10.6),
			Color(1.0, 0.86, 0.73), 2.15, 16.5, 70.0)
		_bounce(vp, "Rim bounce into west shelf", Vector3(4.4, 20.7, 7.4), Vector3(-4.6, 26.6, 3.4),
			Color(1.0, 0.92, 0.82), 2.3, 19.0, 54.0)
		_bounce(vp, "Cool spill into rear recess", Vector3(1.5, 29.1, 8.8), Vector3(1.8, 38.0, 3.1),
			Color(0.72, 0.83, 0.96), 2.1, 17.0, 51.0)
		_bounce(vp, "Cool return on the west beds", Vector3(0.0, 25.2, 9.9), Vector3(-5.5, 26.0, 3.1),
			Color(0.75, 0.85, 0.97), 1.8, 16.0, 49.0)

	func _shaft_haze(vp: SubViewport, aperture: Vector3, floor: Vector3) -> void:
		var top := _point(aperture)
		var bottom := _point(floor)
		var volume := FogVolume.new()
		volume.name = "Water droplets below the aperture"
		volume.shape = RenderingServer.FOG_VOLUME_SHAPE_BOX
		volume.size = Vector3(6.0, 6.0, top.distance_to(bottom))
		var material := ShaderMaterial.new()
		var shader := Shader.new()
		shader.code = """
shader_type fog;

void fog() {
	float fall = 1.0 - UVW.z;
	float radius = mix(0.095, 0.37, fall);
	float edge = 1.0 - smoothstep(radius * 0.46, radius, length(UVW.xy - vec2(0.5)));
	float ends = smoothstep(0.0, 0.035, fall) * (1.0 - smoothstep(0.88, 1.0, fall));
	DENSITY = edge * ends * (0.025 + 0.29 * pow(1.0 - fall, 1.8));
	ALBEDO = vec3(0.91, 0.95, 1.0);
}
"""
		material.shader = shader
		volume.material = material
		vp.add_child(volume)
		volume.look_at_from_position(top.lerp(bottom, 0.5), bottom)

	func _bounce(vp: SubViewport, label: String, source: Vector3, target: Vector3, color: Color,
			energy: float, distance: float, angle: float, fog_energy := 0.0) -> void:
		var light := SpotLight3D.new()
		light.name = label
		light.light_color = color
		light.light_energy = energy
		light.light_size = 2.8
		light.light_specular = 0.20
		light.light_volumetric_fog_energy = fog_energy
		light.spot_range = distance
		light.spot_angle = angle
		light.spot_angle_attenuation = 1.65
		light.shadow_enabled = true
		vp.add_child(light)
		light.look_at_from_position(_point(source), _point(target))

	func _run() -> void:
		if not _survey():
			_fail("the build has no resolved sea_cave bearing", 1)
			return
		if DirAccess.make_dir_recursive_absolute(output) != OK:
			_fail("cannot create output directory " + output, 1)
			return
		var loader := Loader.new()
		var scene := loader.make(build, {"water": "tag:water_level"})
		loader.diags.print_all()
		if scene == null:
			_fail("the Via build did not load", 1)
			return

		var vp := SubViewport.new()
		vp.size = Vector2i(1440, 810)
		vp.msaa_3d = Viewport.MSAA_4X
		vp.use_taa = true
		vp.world_3d = World3D.new()
		vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		add_child(vp)
		_rig(vp)
		vp.add_child(scene)
		var camera := Camera3D.new()
		camera.near = 0.10
		camera.far = 85.0
		vp.add_child(camera)
		camera.make_current()
		for name: String in VIEWS:
			var pose: Array = VIEWS[name]
			camera.fov = pose[2]
			camera.look_at_from_position(_point(pose[0]), _point(pose[1]))
			for frame in SETTLE_FRAMES:
				await RenderingServer.frame_post_draw
			var image := vp.get_texture().get_image()
			image.convert(Image.FORMAT_RGB8)
			var file := output.path_join("%s.png" % name)
			if image.save_png(file) != OK:
				_fail("cannot write " + file, 1)
				return
			print("cavern showcase: " + file)
		get_tree().quit()


func _initialize() -> void:
	root.add_child.call_deferred(CavernShowcase.new())
