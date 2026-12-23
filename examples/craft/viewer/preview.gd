extends "res://capture.gd"
## Use the same studio and import settings as the detail comparison.
## Arguments after -- are pairs of drawing name and output folder.

const VIEWS := {
	"cinder": [Vector3(0.009, 0.104, 0.002), Vector3(0.56, 0.46, 1), 0.287],
	"meridian": [Vector3(0.0, -0.064, 0), Vector3(-0.39, 0.23, 1), 0.280],
	"rush": [Vector3(0, 0.106, 0), Vector3(0.50, 0.38, 1), 0.287],
	"cathedral": [Vector3(-2.4, 23.5, -32), Vector3(0.85, 0.38, 1), 91.0],
	"tourer": [Vector3(0, 0.60, 0), Vector3(1, 0.53, 1.02), 4.12],
	"ship": [Vector3(3.5, 14.8, 0), Vector3(0.62, 0.29, 1), 35.0],
	"banyan": [Vector3(0, 5.35, 0), Vector3(0.38, 0.174, 1), 18.35],
	"leviathan": [Vector3(3.6, 3.14, -1), Vector3(-0.17, 0.06, 1), 20.8],
	"regalia": [Vector3(0, 0.882, 0), Vector3(0.27, 0.165, 1), 1.98],
	"shipyard": [Vector3(478, 52, 0), Vector3(1.2, 0.90, 1), 1410.0],
	"locomotive": [Vector3(-1.4, 1.4, 0), Vector3(1.10, 0.63, 1), 9.45],
	"door": [Vector3(0, 1.73, 0), Vector3(-0.29, 0.13, 1), 3.89],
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
	# Fit the preview copy into the studio's shadow range. Source metres stay unchanged.
	var ratio: float = 0.28 / view[2] if view[2] > 1.0 else 1.0
	model.scale *= ratio
	var aim: Vector3 = view[0] * ratio
	camera.size = view[2] * ratio
	camera.position = aim + view[1].normalized() * 1.25
	camera.look_at(aim)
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
			push_error("Unknown drawing " + key)
			quit(1)
			return
		var levels = ["close", "play", "far"] if key in ["cinder", "rush"] else ["close"]
		for level in levels:
			if not photograph(args[i+1].path_join(level), VIEWS[key]):
				quit(1)
				return
	quit()
