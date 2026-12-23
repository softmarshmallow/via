extends SceneTree
## Inspect the exported files independently, without a world or the editor importer.

var viewport := SubViewport.new()
var camera := Camera3D.new()


func _initialize():
	call_deferred("run")


func studio():
	viewport.own_world_3d = true
	viewport.msaa_3d = Viewport.MSAA_4X
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.mesh_lod_threshold = 0.0
	root.add_child(viewport)
	viewport.add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.near = 0.01
	camera.far = 4
	var sky := ProceduralSkyMaterial.new()
	sky.sky_top_color = Color("8091a1")
	sky.sky_horizon_color = Color("dbdfe1")
	sky.ground_horizon_color = Color("968c85")
	sky.ground_bottom_color = Color("514a46")
	var env := Environment.new()
	env.sky = Sky.new()
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.ambient_light_energy = 0.62
	env.background_energy_multiplier = 0.69
	env.background_color = Color("22303b")
	env.background_mode = Environment.BG_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	camera.environment = env
	for rot in [Vector3(-44, -36, 0), Vector3(14, 56, 0), Vector3(-12, 160, 0)]:
		var light := DirectionalLight3D.new()
		light.rotation_degrees = rot
		light.shadow_enabled = rot.y == -36
		light.light_energy = 0.49 if light.shadow_enabled else 0.21
		light.directional_shadow_max_distance = 3
		light.shadow_bias = 0.012
		viewport.add_child(light)


func prepare(model):
	var images := {}
	var count := 0
	for part in model.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			count += part.mesh.surface_get_array_index_len(i) / 3
			var mat = part.mesh.surface_get_material(i)
			for channel in ["albedo_texture", "metallic_texture", "roughness_texture", "normal_texture"]:
				var tex = mat.get(channel)
				if tex == null:
					continue
				if not images.has(tex):
					var pixels = tex.get_image()
					if not pixels.has_mipmaps():
						pixels.generate_mipmaps(channel == "normal_texture")
					images[tex] = ImageTexture.create_from_image(pixels)
				mat.set(channel, images[tex])
			mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return count


func run():
	studio()
	await process_frame
	for folder in OS.get_cmdline_user_args():
		for level in ["close", "play", "far"]:
			var path = folder.path_join(level)
			var doc := GLTFDocument.new()
			var data := GLTFState.new()
			if doc.append_from_file(path + ".glb", data) != OK:
				quit(1)
				return
			var model = doc.generate_scene(data)
			viewport.add_child(model)
			var triangles = prepare(model)
			print(path, " triangles ", triangles)
			for px in [620, 180, 54]:
				var side = {620: 806, 180: 234, 54: 72}[px]
				viewport.size = Vector2i(side, side)
				camera.size = 0.260 * side / px
				var aim := Vector3(0.018, 0.122, 0.001)
				camera.position = aim + Vector3(0.56, 0.46, 1).normalized() * 1.25
				camera.look_at(aim)
				for node in viewport.find_children("*", "Node3D", true, false):
					node.force_update_transform()
				for frame in 3:
					RenderingServer.force_draw(false)
				var image = viewport.get_texture().get_image()
				if triangles == 0 or image.save_png(path + "-%d.png" % px) != OK:
					quit(1)
					return
			model.free()
	quit()
