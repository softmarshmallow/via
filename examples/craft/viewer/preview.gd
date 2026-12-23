extends "res://capture.gd"
## Use the same studio and import settings as the detail comparison.
## Arguments after -- are pairs of drawing name and output folder.

const VIEWS := {
	"cinder": [Vector3(0.009, 0.104, 0.002), Vector3(0.56, 0.46, 1), 0.287],
	"meridian": [Vector3(0.0, -0.064, 0), Vector3(-0.39, 0.23, 1), 0.280],
	"rush": [Vector3(0, 0.106, 0), Vector3(0.50, 0.38, 1), 0.287]
}


func photograph(path, view):
	var doc := GLTFDocument.new()
	var data := GLTFState.new()
	if doc.append_from_file(path + ".glb", data) != OK:
		return false
	var model = doc.generate_scene(data)
	if model == null:
		return false
	viewport.add_child(model)
	var triangles = prepare(model)
	print(path, " triangles ", triangles)
	camera.size = view[2]
	camera.position = view[0] + view[1].normalized() * 1.25
	camera.look_at(view[0])
	for node in viewport.find_children("*", "Node3D", true, false):
		node.force_update_transform()
	for side in [960, 320]:
		viewport.size = Vector2i(side, side * 7 / 8)
		for frame in 3:
			RenderingServer.force_draw(false)
		var image = viewport.get_texture().get_image()
		var suffix = ".webp" if side == 960 else "-card.webp"
		if triangles == 0 or image.save_webp(path + suffix, true, 0.94) != OK:
			return false
	model.free()
	return true


func run():
	var args := OS.get_cmdline_user_args()
	if args.is_empty() or args.size() % 2:
		push_error("Supply drawing and folder pairs after --")
		quit(1)
		return
	studio()
	camera.environment.ambient_light_energy = 0.76
	for light in viewport.find_children("*", "DirectionalLight3D", true, false):
		light.light_energy *= 0.77
	await process_frame
	for i in range(0, args.size(), 2):
		var key = args[i]
		if not VIEWS.has(key):
			push_error("Choose cinder, meridian or rush")
			quit(1)
			return
		var levels = ["close"] if key == "meridian" else ["close", "play", "far"]
		for level in levels:
			if not photograph(args[i+1].path_join(level), VIEWS[key]):
				quit(1)
				return
	quit()
