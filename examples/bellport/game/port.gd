extends Node3D

const Loader := preload("res://addons/via_loader/loader.gd")
const Kit := preload("res://assembler.gd")
const SURVEY := "res://anchor.tscn"
const SHOTS := {
	"loge":[28.93, 44.82, 1.62, 31.45, 49.06, 7.39, 66],
	"bed":[-38, -27.42, -4.57, -45, -28.63, -4.18, 67],
	"outlet":[-40, -23.15, 1.62, -42, -28, 0.41, 65],
	"loom":[29.57, 46.11, 1.62, 27.5, 48.8, 4.39, 52],
	"hall":[51.02, 28.24, 1.62, 51, 33, 2.35, 77],
	"shutters":[26.75, 45.92, 1.62, 26.94, 48.63, 4.57, 58],
	"parlour":[32.86, 42.27, 1.62, 29, 49, 4.69, 69],
	"screen":[-13.44, 110.17, 9.62, -14, 114, 11.28, 69],
	"needle":[-14.74, 102.3, 9.62, -14, 114, 18.81, 38],
	"pass":[51, 27.8, 1.62, 51, 34, 2.73, 72],
	"work":[-49.21, -21.31, 1.62, -46, -25, 2.82, 68],
	"joint":[-46.31, -21.9, 1.62, -46.22, -25, 0.5, 67],
	"silk":[53.39, 12.39, 1.62, 49, 16, 1.97, 71],
	"spice":[39.2, 12.05, 1.62, 46, 16, 1.86, 70],
	"counter":[45.64, 12.36, 1.62, 46.4, 16, 1.8, 63],
	"tenants":[36.2, 11.38, 3.65, 49, 16, 3.25, 68],
	"copper":[26.3, 42, 1.62, 29, 50, 4.63, 75],
	"hinge":[29.9, 45.4, 1.62, 29.01, 49, 4.58, 60],
	"valley":[23, 41, 14, 29.4, 51, 7.6, 59],
	"minster":[-13, 98.2, 9.62, -14, 115, 17.3, 71],
	"rose":[-16.1, 106.8, 9.62, -14, 114.25, 18.4, 71],
	"precinct":[-2, 88, 15.3, -14, 121, 18.1, 55],
	"linen":[43, 27.4, 1.62, 50, 32.2, 2.28, 76],
	"pier":[49.96, 29, 1.62, 48.35, 32.25, 2.62, 73],
	"bourse":[36.5, 27.6, 5.96, 50, 33, 2.5, 65],
	"salt":[-41.7, -18.3, 1.62, -46, -25.7, 2.57, 75],
	"sluice":[-43, -22.1, 1.62, -43.5, -25.65, 0.82, 63],
	"piles":[-34.1, -36, 1.68, -46, -28, 1.1, 61],
	"vault":[.47,2.64,1.62, .45,36,9.1, 68],
	"market":[.4,12.3,1.62, -3,38,8, 69],
	"dock":[-4,-9.4,1.62, 2,3,4.6, 66],
	"shops":[-11.55,12.36,1.62,-14,23,2.35,69],
	"passage":[-11,22.5,1.62,-25,22.5,1.4,64],
	"balcony":[-8,26.9,1.62,-15,27,5.05,65],
	"court":[24.2,26,1.62,29,35,2,70],
	"link":[14.5,26.2,1.62,14,36,4,70],
	"roof":[9.82,33.46,18.42,2,1,3.8,78],
	"plan":[-76,-98,95,0,44,0,57],
	"channel":[6.41,-12.87,1.62,12,4,3.6,69],
	"quay":[-5,-9,1.62,-33,-24,4,67],
	"yard":[86,-18,1.62,92,6,4,74],
	"light":[-44,-72,1.62,-20,-73,8,64],
	"dyers":[-28,12,1.62,-28,31,2.76,65],
	"span":[3,84,1.62,0,98,3.4,72],
	"poles":[-23,69,1.62,-14,79,6,68],
	"timber":[31,-20,1.62,20,-16,3,74],
	"abbey":[-6,92,9.62,-16,117,15,70],
	"north":[-1.8,153,13.86,0,176,22,66],
	"terrace":[10.73,36.2,18.42,7.42,34,17.86,76],
	"inn":[-92,-12,1.62,-103,1,4.53,68],
	"service":[113,-2,1.62,105,8,3.21,68],
	"crane":[-10,-12,1.62,-21,-21,5.8,65],
	"gantry":[76,-22.55,1.62,92,-15,5.32,72],
	"upper":[22.8,39,5.82,14,34.71,3.62,74],
	"capstone":[-4.76,-21.87,1.62,-6,-23.94,.25,53],
	"guild":[-4,32,1.62,-6,39,6.69,76],
	"fountain":[-2.43,28.75,1.62,-6.24,30.53,1.67,66],
	"customs":[-2.97,-13.78,1.62,2.8,0,5.78,66],
	"waterside":[6.38,-20.87,1.62,9,-17.2,3.52,77],
	"belfry":[-14,101,9.62,-14,116,16.42,79],
	"vineyard":[-54,77.58,9.62,-66,76.48,9.82,71],
	"stonework":[-2.55,3.12,1.62,-3.55,4.82,2.41,76],
	"awning":[.46,22.35,1.62,5.1,22.5,1.7,71],
	"arcades":[-12,34,1.62,-4.2,39.4,3.4,77],
	"cart":[-11.36,23.83,1.62,-7.99,26.45,.939,62],
	"weigh":[2.62,21.64,1.62,4.59,22.84,1.514,63],
	"joinery":[14.63,32.34,1.62,17.81,35.5,4.84,72],
	"fivefoot":[-14.33,13.18,1.62,-15.12,23,1.32,78],
	"stairhouse":[-1.3,31.8,1.62,6,36.8,5.5,78],
	"returns":[-62,61,1.62,-59,86,6,70]
}
@export var paint_overrides := {"plots#loggia_3/upper0/0_w/shutter1":"rust"}
@onready var player: CharacterBody3D = $Walker
@onready var eye: Camera3D = $Walker/Eye
var args := OS.get_cmdline_user_args()
var reader := Loader.new()
var kit := Kit.new()
var data: Dictionary
var world: Node3D
var automated := false
var chart := preload("res://chart.gd").new()
var review := Camera3D.new()
var shot := -1
var inspecting := false
var last_camera := Transform3D.IDENTITY
var last_finish := false


func _ready() -> void:
	var start := Time.get_ticks_msec()
	var dir := "res://builds/"
	var path := dir + FileAccess.get_file_as_string(dir+"current.txt").strip_edges()
	if "--site" in args:
		path = args[args.find("--site")+1]
	var manifest = JSON.parse_string(FileAccess.get_file_as_string(path+"/manifest.json"))
	if not manifest:
		printerr("Run prepare.py in the example folder before playing.")
		get_tree().quit(1)
		return
	data = JSON.parse_string(FileAccess.get_file_as_string(path+"/"+manifest.exports.buildings.folder+"town.json"))
	reader.scene_bindings = {"plot":SURVEY,"pole":SURVEY,"seat":SURVEY}
	world = reader.make(path,{"water":"tag:water_level","features":true,"fields":["road"]})
	if not world or reader.diags.errors():
		printerr(reader.option_error, JSON.stringify(reader.diags.records))
		get_tree().quit(1)
		return
	add_child(world)
	var ready_at := Time.get_ticks_msec()
	kit.build(world,data,paint_overrides)
	print("Setup ms load ",ready_at-start," assemble ",Time.get_ticks_msec()-ready_at)
	daylight()
	add_child(review)
	chart.port = self
	$UI.add_child(chart)
	chart.visit(Vector3(0,2,9))
	player.position = Vector3(0,2.05,9)
	automated = "--views" in args or "--walk" in args
	if "--measure" in args:
		if "--structure" in args:
			kit.show_detail(false)
		preload("res://measure.gd").new().dump(self,args[args.find("--measure")+1])
		if not automated:
			get_tree().quit()
			return
	if "--views" in args:
		capture.call_deferred()
	elif "--walk" in args:
		if "--reload" in args and not get_tree().has_meta("first_port"):
			get_tree().set_meta("first_port",get_instance_id())
			check_reload.call_deferred()
		else:
			if "--reload" in args:
				if get_tree().get_meta("first_port")==get_instance_id():
					get_tree().quit(1)
					return
				print("PASS reload")
			walk.call_deferred()
	else:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func daylight() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	var sky := ShaderMaterial.new()
	sky.shader = preload("res://sky.gdshader")
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("c6dcff")
	env.ambient_light_energy = .315
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.fog_enabled = true
	env.fog_light_color = Color("f4e0cc")
	env.fog_density = .00165
	env.fog_sky_affect = .08
	env.fog_light_energy = 1.
	var skybox := WorldEnvironment.new()
	skybox.environment = env
	add_child(skybox)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45,35,0)
	sun.light_color = Color("ffebc6")
	sun.light_energy = .46
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 102
	sun.shadow_bias = .035
	sun.shadow_normal_bias = .72
	add_child(sun)


func capture() -> void:
	var check := preload("res://routes.gd").new()
	check.game = self
	if not check.rim_fit():
		get_tree().quit(1)
		return
	print("PASS rendered rim corners")
	$UI.hide()
	if "--structure" in args:
		kit.show_detail(false)
	var cam := Camera3D.new()
	add_child(cam)
	cam.make_current()
	var folder := args[args.find("--views")+1]
	DirAccess.make_dir_recursive_absolute(folder)
	if "--surface-dump" in args:
		preload("res://facades.gd").dump(kit,folder)
	if "--motion" in args:
		await preload("res://facades.gd").sweep(self,cam,folder)
	var shots := SHOTS
	if "--poses" in args:
		shots = JSON.parse_string(FileAccess.get_file_as_string(args[args.find("--poses")+1]))
	var keys := shots.keys()
	if "--shots" in args:
		keys = Array(args[args.find("--shots")+1].split(","))
	for id in paint_overrides:
		var binding: Array = kit.members[id]
		var c: Color = binding[0].get_instance_custom_data(binding[1])
		var want: Color = kit.colour(paint_overrides[id])
		if Vector3(c.r,c.g,c.b).distance_to(Vector3(want.r,want.g,want.b))>.01:
			printerr("Render override lost ",id,c,want)
			get_tree().quit(1)
			return
	for key in keys:
		chart.hover = ""
		if key=="map" or key=="arrival" or key=="inspect":
			chart.full = key=="map"
			$UI.show()
			chart.queue_redraw()
		else:
			$UI.hide()
		var p: Array = shots.get(key,[0,-9,1.62,0,24,3,66])
		if key=="inspect":
			p=[2,22.95,1.62,4.504,22.95,1.4,53]
		cam.position = Vector3(p[0],2+p[2],-p[1])
		cam.look_at(Vector3(p[3],2+p[5],-p[4]))
		cam.fov = p[6]
		if key=="inspect":
			await get_tree().physics_frame
			probe(cam)
			print("Inspector ",chart.member," ",chart.hover)
			chart.queue_redraw()
		# Allow the new view's lighting to settle before reading back the frame.
		for warmup in 3:
			await get_tree().process_frame
		RenderingServer.force_draw(false)
		var image := get_viewport().get_texture().get_image()
		if "--small" in args:
			image.resize(640,360,Image.INTERPOLATE_LANCZOS)
		if image.save_png(folder.path_join(key+".png")) != OK:
			get_tree().quit(1)
			return
	print("PASS views ",keys)
	get_tree().quit()


func _unhandled_input(event: InputEvent) -> void:
	if automated:
		return
	if event is InputEventMouseMotion and not chart.full and shot<0 and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		player.rotate_y(-event.relative.x*.002)
		eye.rotation.x = clampf(eye.rotation.x-event.relative.y*.002,-1.4,1.4)
	if event is InputEventMouseButton and event.pressed:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_ESCAPE:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
				chart.full = false
				end_review()
			KEY_K:
				kit.show_detail(not kit.finished)
			KEY_I:
				inspecting = not inspecting
				last_camera = Transform3D.IDENTITY
			KEY_M:
				end_review()
				chart.full = not chart.full
			KEY_B:
				chart.full = false
				shot += 1
				if shot == SHOTS.size():
					end_review()
				else:
					var name_key = SHOTS.keys()[shot]
					var p: Array = SHOTS[name_key]
					review.position = Vector3(p[0],2+p[2],-p[1])
					review.look_at(Vector3(p[3],2+p[5],-p[4]))
					review.fov = p[6]
					review.make_current()
					chart.look = "View   /   "+name_key+"     B   Next      Esc   Return"
			KEY_R: get_tree().reload_current_scene()


func end_review() -> void:
	shot = -1
	eye.make_current()
	chart.look = ""


func inspect(camera: Camera3D=eye) -> String:
	var start := camera.global_position
	var query := PhysicsRayQueryParameters3D.create(start,start-12*camera.global_basis.z)
	query.exclude = [player.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		return "—"
	var owner: Object = hit.collider.shape_owner_get_owner(hit.collider.shape_find_owner(hit.shape))
	return str(owner.get_meta("member",hit.collider.get_meta("via_instance","Terrain")))


func probe(camera: Camera3D) -> void:
	if last_camera == camera.global_transform and last_finish==kit.finished:
		return
	last_camera = camera.global_transform
	last_finish = kit.finished
	var start := camera.global_position
	var key := kit.pick(start,start-12*camera.global_basis.z)
	chart.hover = "Solid    /    "+inspect(camera)
	chart.member = "Kit        /    —"
	if key!="":
		var part: Array = data.groups[key.get_base_dir()][key.get_file()]
		var pigment: String = paint_overrides.get(key,part[1])
		var material := pigment + ("  (override)" if paint_overrides.has(key) else "")
		chart.member = "Kit        /    "+key+"     ·     "+material


func move(v: Vector3, delta: float) -> void:
	player.velocity = Vector3(v.x,minf(0,player.velocity.y)-24*delta,v.z)
	player.move_and_slide()


func _physics_process(delta: float) -> void:
	if automated or not world:
		return
	var side := int(Input.is_key_pressed(KEY_D))-int(Input.is_key_pressed(KEY_A))
	var back := int(Input.is_key_pressed(KEY_S))-int(Input.is_key_pressed(KEY_W))
	chart.queue_redraw()
	if inspecting:
		probe(review if shot>=0 else eye)
	else:
		chart.hover = ""
	if chart.full or shot>=0:
		return
	chart.visit(player.position)
	player.rotate_y(Input.get_axis("ui_right","ui_left")*delta*1.8)
	eye.rotation.x = clampf(eye.rotation.x+Input.get_axis("ui_down","ui_up")*delta,-1.4,1.4)
	move(player.basis * Vector3(side,0,back).normalized() * (7. if Input.is_key_pressed(KEY_SHIFT) else 3.75),delta)
	if player.position.y < -.2:
		player.position = Vector3(0,2.05,9)


func check_reload() -> void:
	var key := InputEventKey.new()
	key.keycode = KEY_R
	key.pressed = true
	automated = false
	_unhandled_input(key)


func walk() -> void:
	await preload("res://routes.gd").new().run(self)
