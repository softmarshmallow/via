extends SceneTree
## Exercise the exact box kit sent to review. World east, north, up in millimetres.
var player := CharacterBody3D.new()


func point(p: Array) -> Vector3:
	return Vector3(p[0],p[2],-p[1])*.001


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var folder: String = args[0]
	var doc = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("summary.json")))
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-53,28,0)
	sun.shadow_enabled = true
	root.add_child(sun)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("a6d5e9")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("b3c1d7")
	env.ambient_light_energy = .82
	var cam := Camera3D.new()
	cam.environment = env
	root.add_child(cam)
	var shape := CollisionShape3D.new()
	shape.shape = CapsuleShape3D.new()
	shape.shape.radius = .31
	shape.shape.height = 1.78
	shape.position.y = .89
	player.add_child(shape)
	player.floor_snap_length = .37
	root.add_child(player)
	for key in ["base","turn","lift","block","away","undo"]:
		var data: Dictionary = doc["base" if key=="undo" else key]
		var kit := StaticBody3D.new()
		root.add_child(kit)
		for id in data.boxes:
			var row: Dictionary = data.boxes[id]
			var a := point(row.bounds[0])
			var b := point(row.bounds[1])
			var mesh := MeshInstance3D.new()
			mesh.mesh = BoxMesh.new()
			mesh.mesh.size = (b-a).abs()
			mesh.position = (b+a)/2
			var mat := StandardMaterial3D.new()
			mat.albedo_color = Color("e2b888")
			if id.contains("floor") or id=="bridge":
				mat.albedo_color = Color("987057")
			elif id.contains("roof") or id.contains("rail"):
				mat.albedo_color = Color("304552")
			elif id.begins_with("sign"):
				mat.albedo_color = Color("c7392c")
			mesh.material_override = mat
			kit.add_child(mesh)
			if row.solid:
				var body := CollisionShape3D.new()
				body.shape = BoxShape3D.new()
				body.shape.size = mesh.mesh.size
				body.position = mesh.position
				kit.add_child(body)
		await physics_frame
		var trip: Array = data.walk
		if DisplayServer.get_name()!="headless":
			for side in [-1,1]:
				for station in [9,16,23]:
					var x: float = float(station) if side==1 else 32.-station
					var tag := "%s-%d-%d.png" % [key, side, station]
					cam.position = Vector3(x,4.62,-10)
					if x==9 and key=="lift":
						cam.position.y += .45
					if x==23 and key=="turn":
						print("UNVERIFIED pose ",tag," inside turned jamb")
						continue
					if x==16:
						cam.position.x -= side*1.2
					cam.look_at(cam.position+Vector3(side*3.,-.64,0))
					for i in 3:
						await process_frame
					RenderingServer.force_draw(false)
					if root.get_texture().get_image().save_png(folder.path_join(tag))!=OK:
						quit(1)
						return
		for direction in [1,-1]:
			var route := trip.duplicate()
			if direction<0:
				route.reverse()
			var reached: bool = await travel(route, .45 if key=="lift" and direction==1 else 0.)
			print(key," direction ",direction," reached=",reached," final=",player.position)
			if (key in ["base","block","away","undo"] and not reached) or (key=="lift" and direction==-1 and reached):
				quit(1)
				return
		kit.queue_free()
		await process_frame
	print("PASS bridge")
	quit()


func travel(route: Array, lift: float) -> bool:
	player.position = point(route[0])+Vector3.UP*(lift+.05)
	player.velocity = Vector3.ZERO
	for dest in route.slice(1):
		var goal := point(dest)
		for tick in 420:
			var delta := goal-player.position
			delta.y = 0
			if delta.length()<.09:
				break
			if tick==419 or player.position.y<2.5:
				return false
			await physics_frame
			player.velocity = delta.normalized()*4 + Vector3.UP*(minf(0,player.velocity.y)-.4)
			player.move_and_slide()
	return absf(player.position.y-point(route[-1]).y)<.10
