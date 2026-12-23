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
	"excavator": [Vector3(1.95, 2.64, 0), Vector3(0.62, 0.39, 1), 8.04],
	"storefront": [Vector3(-0.59, 2.55, -1.70), Vector3(-0.16, 0.17, 1), 8.73],
	"powerkit": [Vector3(0, -0.025, -0.015), Vector3(0.26, 0.38, 1), 0.790],
	"pump": [Vector3(0, 1.28, 0), Vector3(-0.5, 0.49, 1), 6.70],
	"excavator-detail": [Vector3(0.14, 2.14, 0.8), Vector3(0.54, 0.26, 1), 3.60],
	"storefront-detail": [Vector3(-2.30, 1.64, -0.72), Vector3(-0.80, 0.03, 1), 3.78],
	"powerkit-detail": [Vector3(-0.120, 0.189, 0.023), Vector3(0.45, 0.24, 1), 0.242],
	"pump-detail": [Vector3(-0.90, 1.48, 0.46), Vector3(-0.48, 0.31, 1), 1.92],
	"storefront-wide": [Vector3(-1.18, 2.55, -2.20), Vector3(-0.16, 0.17, 1), 9.90],
	"storefront-row": [Vector3(-0.35, 2.40, -0.75), Vector3(-0.22, 0.13, 1), 10.4],
	"excavator-wide": [Vector3(2.18, 2.9, 0), Vector3(0.62, 0.39, 1), 9.32],
	"hammer": [Vector3(0.055, 0.084, 0), Vector3(0.49, 0.19, 1), 0.366],
	"impact": [Vector3(0.02, 0.068, 0), Vector3(0.45, 0.18, 1), 0.284],
	"camera": [Vector3(0.001, 0.044, 0.009), Vector3(0.54, 0.45, 1), 0.160],
	"camera-wide": [Vector3(0, 0.044, 0.022), Vector3(0.66, 0.45, 1), 0.191],
	"camera-back": [Vector3(0.003, 0.041, -0.034), Vector3(-0.61, 0.5, -1), 0.228],
	"camera-detail": [Vector3(0.004, 0.033, 0.057), Vector3(0.29, 0.25, 1), 0.084],
	"camera-lens": [Vector3(0, 0, 0.013), Vector3(0.63, 0.43, 1), 0.082],
	"escape": [Vector3(0, 4.68, 0.43), Vector3(-0.48, 0.28, 1), 12.05],
	"escape-detail": [Vector3(-1.4, 3.42, 1.8), Vector3(-0.54, 0.36, 1), 4.05],
	"escape-run": [Vector3(0, 3.71, 1.93), Vector3(-0.57, 0.48, 1), 4.6],
	"interior": [Vector3(-0.08, 1.46, 1.5), Vector3(0.58, 0.41, 1), 5.95],
	"interior-detail": [Vector3(1.3, 1.58, 0), Vector3(0.54, 0.21, 1), 3.65],
	"interior-sash": [Vector3(0, 1.84, 0), Vector3(0.31, 0.18, 1), 2.92],
	"forklift": [Vector3(0.17, 1.04, 0), Vector3(0.59, 0.37, 1), 3.83],
	"forklift-detail": [Vector3(-0.35, 1.35, 0), Vector3(0.35, 0.28, 1), 1.96],
	"forklift-pick": [Vector3(-0.25, 1.1, 0), Vector3(0.51, 0.29, 1), 5.25],
	"forklift-rack": [Vector3(1.98, 1.24, 0), Vector3(0.47, 0.31, 1), 5.34],
	"forklift-pallet": [Vector3(0.5, 0.46, 0), Vector3(0.62, 0.42, 1), 1.83],
	"forklift-carriage": [Vector3(0.28, 0.47, 0), Vector3(0.85, 0.4, 1), 2.06],
	"forklift-bay": [Vector3(0.5, 1.1, 0), Vector3(1, 0.38, 0.49), 3.49],
	"racer": [Vector3(0.015, 0.491, 0), Vector3(0.66, 0.34, 1), 1.805],
	"racer-wide": [Vector3(0.057, 0.52, 0), Vector3(0.66, 0.34, 1), 1.942],
	"racer-detail": [Vector3(0.036, 0.508, 0.090), Vector3(0.25, 0.19, 1), 0.81],
	"racer-explode": [Vector3(0, 0.58, 0), Vector3(0.37, 0.36, 1), 2.63],
	"armour": [Vector3(0, 0.467, 0), Vector3(0.36, 0.14, 1), 1.08],
	"armour-detail": [Vector3(0, 0.692, 0.09), Vector3(-0.42, 0.10, 1), 0.583],
	"armour-explode": [Vector3(0, 0.555, 0), Vector3(-0.69, 0.16, 1), 1.32],
	"guitar": [Vector3(0.008, 0.488, -0.002), Vector3(0.41, -0.43, 1), 0.917, 45.0],
	"guitar-detail": [Vector3(0.008, 0.254, 0), Vector3(0.42, -0.25, 1), 0.46, 23.0],
	"guitar-explode": [Vector3(0, 0.526, 0.097), Vector3(1, -0.28, 0.65), 1.235, 31.0],
	"guitar-head": [Vector3(0, 0.969, 0.011), Vector3(-0.48, -0.3, 1), 0.235, 14.0],
	"guitar-back": [Vector3(0, 0.477, 0), Vector3(0.36, 0.16, -1), 1.05, -42.0],
	"typewriter": [Vector3(0, 0.105, 0), Vector3(0.446, 0.655, 1), 0.39],
	"typewriter-wide": [Vector3(0, 0.095, 0), Vector3(0.446, 0.655, 1), 0.46],
	"typewriter-detail": [Vector3(0, 0.069, 0.03), Vector3(-0.30, 0.77, 1), 0.23],
	"typewriter-explode": [Vector3(0, 0.129, 0), Vector3(0.59, 0.45, 1), 0.525],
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
	if view.size() == 4:
		camera.rotate_object_local(Vector3.BACK, deg_to_rad(view[3]))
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
		var levels = ["close"]
		if key.get_slice("-", 0) in [
			"cinder", "rush", "excavator", "pump", "powerkit", "storefront", "hammer", "impact",
			"camera", "escape", "interior", "forklift", "racer", "armour", "guitar", "typewriter",
		] and not key.ends_with("-detail") and key != "guitar-head":
			levels.append_array(["play", "far"])
		for level in levels:
			if not photograph(args[i+1].path_join(level), VIEWS[key]):
				quit(1)
				return
	quit()
