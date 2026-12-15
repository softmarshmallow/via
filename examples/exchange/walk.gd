extends SceneTree
## One kit resolution. Read both channels back from instantiated nodes.

var camera := Camera3D.new()


func point(x: float, y: float, z: float) -> Vector3:
	return Vector3(x,z,-y)*.001


func bounds(center: Vector3, size: Vector3) -> Array:
	var a := (center-size/2)*1000
	var b := (center+size/2)*1000
	return [roundi(a.x),roundi(-b.z),roundi(a.y),roundi(b.x),roundi(-a.z),roundi(b.y)]


func bind_boxes(stock: Dictionary, kit: StaticBody3D, coarse: bool) -> Dictionary:
	var observed := {}
	for key: String in stock:
		var part: Dictionary = stock[key]
		var q: Array = part.bounds
		var a := point(q[0],q[1],q[2])
		var b := point(q[3],q[4],q[5])
		var c := (a+b)/2
		var size := (b-a).abs()
		var row := {}
		if part.mesh and not (coarse and "/post" in key):
			var obj := MeshInstance3D.new()
			var box := BoxMesh.new()
			box.size = size
			obj.mesh = box
			obj.position = c
			var mat := StandardMaterial3D.new()
			mat.albedo_color = Color("e7c599")
			if "stair" in key or key=="gallery" or "/floor" in key:
				mat.albedo_color = Color("ab7251")
			if "stop" in key or "/post" in key or "/top" in key or key=="wall":
				mat.albedo_color = Color("174950")
			if "cooper" in key or "shutter" in key or key=="vendor/sign":
				mat.albedo_color = Color("a34028")
			if key=="tower/pane":
				mat.albedo_color = Color("2d869b")
			if "blind/" in key:
				mat.albedo_color = Color("386667")
			if "cornice/" in key or key=="tower/cap":
				mat.albedo_color = Color("785546")
			if key=="street":
				mat.albedo_color = Color("948977")
			obj.material_override = mat
			kit.add_child(obj)
			row.mesh = bounds(obj.global_position,obj.get_aabb().size)
		if part.body:
			var node := CollisionShape3D.new()
			var shape := BoxShape3D.new()
			shape.size = size
			node.shape = shape
			node.position = c
			kit.add_child(node)
			row.body = bounds(node.global_position,shape.size)
		if not row.is_empty():
			observed[key] = row
	return observed


func cross_at(x: float, h: float, start: float, finish: float, gravity: bool) -> Dictionary:
	# Floor contact from a prior move must not snap a new probe to the deck.
	var player := CharacterBody3D.new()
	var capsule := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = .28
	shape.height = 1.76
	capsule.shape = shape
	capsule.position.y = .88
	player.add_child(capsule)
	player.floor_snap_length = .25
	player.position = point(x,start,h+15)
	root.add_child(player)
	var trace := []
	for tick in 72:
		await physics_frame
		if absf(player.position.z + finish*.001)<.055 or player.position.y<h*.001-.3:
			break
		player.velocity = Vector3(0, player.velocity.y-.4 if gravity else 0,signf(start-finish)*3)
		player.move_and_slide()
		trace.append([roundi(player.position.x*1000),roundi(-player.position.z*1000),roundi(player.position.y*1000)])
	var result := {"reached":absf(player.position.z + finish*.001)<.055,"at":str(player.position),"trace":trace}
	player.free()
	return result


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var folder := OS.get_cmdline_user_args()[0]
	var jobs = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("jobs.json")))
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-48,-32,0)
	light.light_energy = .62
	light.shadow_enabled = true
	root.add_child(light)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("badbe5")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("f2ece6")
	env.ambient_light_energy = .39
	camera.environment = env
	root.add_child(camera)
	var results := {}
	for key in jobs:
		var data = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join(jobs[key])))
		var h: float = data.brief.level
		var r := {}
		for coarse in [false,true]:
			var kit := StaticBody3D.new()
			root.add_child(kit)
			var level := "coarse" if coarse else "full"
			var observed := bind_boxes(data.stock,kit,coarse)
			await physics_frame
			var probes := {}
			for x in [500,3200]:
				probes[str(x)+"/out"] = await cross_at(x,h,900,-850,false)
				probes[str(x)+"/in"] = await cross_at(x,h,-850,900,false)
			probes.lower = await cross_at(data.brief.door,0,900,3300,true)
			probes.upper = await cross_at(data.brief.door,h,900,3300,true)
			probes.landing = await cross_at(data.brief.stair+500,h,-150,1200,true)
			r[level] = {"parts":observed,"probes":probes}
			if DisplayServer.get_name()!="headless" and (not coarse or key in ["base","empty","ghost","shift","shift_join","shift_quayside","refit_join","refit_join_slide"]):
				var views := {"street":[Vector3(3.3,1.62,5.9),Vector3(3.4,2.9,-1)],
					"rim":[Vector3(5.47,h*.001+1.62,-1.25),Vector3(1.6,h*.001+.63,.25)],
					"pane":[Vector3(4.6,h*.001+1.62,-.55),Vector3(7,4.45,-2.36)]}
				for id in views:
					camera.position = views[id][0]
					camera.look_at(views[id][1])
					for i in 3:
						await process_frame
					RenderingServer.force_draw(false)
					if root.get_texture().get_image().save_png(folder.path_join(key+"-"+level+"-"+id+".png"))!=OK:
						quit(1)
						return
			kit.queue_free()
			await process_frame
		results[key] = r
	var output := FileAccess.open(folder.path_join("native.json"),FileAccess.WRITE)
	output.store_string(JSON.stringify(results))
	output.close()
	print("PASS exchange ",results.size())
	quit()
