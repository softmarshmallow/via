extends SceneTree
const Loader = preload("res://addons/via_loader/loader.gd")

var camera := Camera3D.new()
var light := DirectionalLight3D.new()
var key := DirectionalLight3D.new()
var output: String

func _initialize():
	run.call_deferred()

func fail(message):
	printerr(message)
	quit(2)

func setup():
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	camera.near = 0.004
	camera.far = 48
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#293439")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#e1e9f3")
	env.ambient_light_energy = 0.34
	camera.environment = env
	root.add_child(camera)
	camera.current = true
	key.rotation_degrees = Vector3(-39, 137, 0)
	key.light_color = Color("#fff1df")
	key.light_energy = 0.81
	key.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	key.directional_shadow_max_distance = 4.0
	key.shadow_bias = 0.35
	key.shadow_normal_bias = 2.2
	root.add_child(key)
	light.rotation_degrees = Vector3(-38, -42, 0)
	light.light_color = Color("#c8e4ff")
	light.light_energy = 0.22
	root.add_child(light)

func inspect(model, path):
	var rows = {}
	var textures = {}
	var resources = []
	var surfaces = {}
	for node in model.find_children("*", "MultiMeshInstance3D", true, false):
		var label = node.get_meta("asset")
		var m = node.multimesh
		var mesh = m.mesh
		for k in range(m.instance_count):
			var t = node.global_transform * m.get_instance_transform(k)
			var name = node.get_meta("names")[k]
			if rows.has(name):
				return null
			rows[name] = [label, t.origin.x, t.origin.y, t.origin.z]
		surfaces[label] = []
		for i in range(mesh.get_surface_count()):
			var mat = mesh.surface_get_material(i)
			var count = mesh.surface_get_array_index_len(i)
			if count < 1:
				count = mesh.surface_get_array_len(i)
			var entry = {"triangles": int(count/3.0)}
			surfaces[label].append(entry)
			if not mat is BaseMaterial3D:
				continue
			var bound = {"color": mat.albedo_texture}
			if mat is ORMMaterial3D:
				bound["orm"] = mat.orm_texture
			elif mat is StandardMaterial3D:
				bound["roughness"] = mat.roughness_texture
				bound["metallic"] = mat.metallic_texture
			for channel in bound:
				var tex = bound[channel]
				if not tex:
					continue
				var rid = tex.get_rid()
				if not textures.has(rid):
					var image = tex.get_image()
					var size = image.get_data_size()
					var mipmaps = image.get_mipmap_count()
					image.clear_mipmaps()
					image.convert(Image.FORMAT_RGB8)
					var file = "map%d.png" % resources.size()
					if image.save_png(path + "/" + file) != OK:
						return null
					textures[rid] = resources.size()
					resources.append({"file": file, "width": image.get_width(), "height": image.get_height(),
						"bytes": size, "mipmaps": mipmaps})
				entry[channel] = textures[rid]
	return {"id": model.get_meta("id"), "instances": rows, "textures": resources, "surfaces": surfaces}

func capture(path, width, centre, offset):
	camera.size = width
	camera.position = centre + offset
	camera.look_at(centre, Vector3.FORWARD if offset.x == 0 and offset.z == 0 else Vector3.UP)
	for n in 4:
		await RenderingServer.frame_post_draw
	var screen = root.get_texture().get_image()
	if screen.save_png(path) != OK:
		fail("Cannot save " + path)

func pictures(tag, path, rows):
	var is_site = rows.has("west")
	key.shadow_enabled = not is_site
	if is_site:
		var top = Vector3(8, 0.125, -8)
		await capture(path + "/group.png", 7.8, top, Vector3(0, 2.25, 0))
		await capture(path + "/close.png", 4.9, top, Vector3(0, 2.25, 0))
		await capture(path + "/play.png", 12.0, top, Vector3(0, 2.15, 0))
		if tag in ["stock", "both"]:
			await capture(path + "/covers.png", 9.8, Vector3(8, 1.4, -8), Vector3(2.6, 5.3, 8))
		return
	var width = 0.305
	var centre = Vector3(8, 0.021, -8)
	var offset = Vector3(-0.155, 0.144, -0.57)
	if tag == "outside":
		width = 3.05
		centre.y = 0.32
		offset = Vector3(-1.15, 0.96, -2.6)
	elif tag == "studio":
		width = 0.336
		centre.y = 0.06
		offset = Vector3(-0.18, 0.088, -0.68)
	key.directional_shadow_max_distance = 12.0 if tag == "outside" else 2.4
	await capture(path + "/close.png", width, centre, offset)
	await capture(path + "/play.png", width*3.25, centre, offset * 3)

func run():
	if DisplayServer.get_name() == "headless":
		fail("Captures require a real renderer.")
		return
	var folder = OS.get_cmdline_user_args()[0]
	output = folder + "/screens"
	setup()
	var cases = JSON.parse_string(FileAccess.get_file_as_string(folder + "/cases.json"))
	var records = {}
	for tag in cases:
		var path = output + "/" + tag
		DirAccess.make_dir_recursive_absolute(path)
		var loader = Loader.new()
		var model = loader.load_build(folder + "/" + cases[tag].folder + "/build")
		if model == null or not loader.diags.records.is_empty():
			fail([tag, loader.diags.records])
			return
		root.add_child(model)
		# A neutral display floor for models on the otherwise unpainted terrain.
		# Leave the models, bound materials and the landing's own slate untouched.
		if tag in ["outside", "studio", "walnut", "ash", "restored", "repeat"]:
			var floor_mat = StandardMaterial3D.new()
			floor_mat.albedo_color = Color("#34434a")
			floor_mat.roughness = 0.96
			for ground in model.find_children("ground", "MeshInstance3D", true, false):
				ground.material_override = floor_mat
		var record = inspect(model, path)
		if record == null or record.id != cases[tag].build:
			fail("Cannot read " + tag)
			return
		await pictures(tag, path, record.instances)
		records[tag] = record
		print(tag, " ", record.textures.size(), " texture resources")
		model.free()
	var report = {"godot": Engine.get_version_info().string, "renderer": RenderingServer.get_current_rendering_method(),
		"device": RenderingServer.get_video_adapter_name(), "cases": records}
	var f = FileAccess.open(output + "/loaded.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(report, "  ") + "\n")
	f.close()
	quit()
