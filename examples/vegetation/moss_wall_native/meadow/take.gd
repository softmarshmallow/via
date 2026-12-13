## Render four seconds at 24 fps, two temporal samples per frame.
extends "res://meadow/review.gd"

func save_views() -> void:
	if DisplayServer.get_name() == "headless" or DirAccess.make_dir_recursive_absolute(capture) != OK:
		get_tree().quit(1)
		return
	get_window().size = Vector2i(1920, 1080)
	var lens := CameraAttributesPractical.new()
	camera.attributes = lens
	lens.dof_blur_far_enabled = true
	lens.dof_blur_near_enabled = true
	lens.dof_blur_amount = 0.22
	camera.fov = 32
	var env := camera.environment
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_white = 5.5
	env.ambient_light_energy = 0.23
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.18
	env.adjustment_contrast = 1.16
	env.glow_enabled = true
	env.glow_intensity = 0.43
	env.glow_bloom = 0.046
	env.fog_sky_affect = 0.02
	var sky := env.sky.sky_material as ProceduralSkyMaterial
	sky.sky_horizon_color = Color(0.92, 0.86, 0.74)
	sky.sky_top_color = Color(0.20, 0.58, 0.95)
	sky.sky_curve = 0.21
	sky.sky_energy_multiplier = 0.89
	var sun := find_children("*", "DirectionalLight3D", false, false)[0] as DirectionalLight3D
	sun.light_color = Color(1.0, 0.83, 0.63)
	sun.light_energy = 3.65
	sun.light_angular_distance = 1.03
	sun.directional_shadow_max_distance = 7
	sun.shadow_bias = 0.025
	sun.look_at_from_position(Vector3(5.0, 3.4, 0.63), Vector3.ZERO)
	var count := 96
	for i in count * 2:
		var frame := float(i >> 1) + (-0.125 if i % 2 == 0 else 0.125)
		var t := frame / float(count - 1)
		var target := Vector3(-1.96, 0.22, 1.56).lerp(Vector3(-0.60, 0.52, -0.09), t)
		var eye := Vector3(-2.49, 0.3, 2.74).lerp(Vector3(0.01, 0.86, 1.1), t)
		eye.z += 0.045 * sin(t * PI)
		eye.y -= 0.13 * sin(t * PI)
		camera.look_at_from_position(eye, target)
		grass.set_shader_parameter("breeze_seconds", (frame + 1.0) / 24.0)
		update_lod()
		var focus := camera.position.distance_to(target) * (0.67 + 0.32 * smoothstep(0.0, 0.43, t))
		focus += 0.05 * smoothstep(0.77, 1.0, t)
		lens.dof_blur_near_distance = focus * 0.82
		lens.dof_blur_near_transition = focus * 0.6
		lens.dof_blur_far_distance = focus * 1.09
		lens.dof_blur_far_transition = focus * 1.8
		for s in (8 if i == 0 else 2):
			await RenderingServer.frame_post_draw
		if get_viewport().get_texture().get_image().save_png(capture.path_join("%03d.png" % i)) != OK:
			get_tree().quit(1)
			return
	get_tree().quit()
