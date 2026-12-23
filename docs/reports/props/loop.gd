extends "res://capture.gd"
## Photograph successive builds of one prop from a fixed camera in the Craft studio.
## Arguments after -- are the view, the output folder and the models. A model named
## twice with a + between shows the first above the second.

const VIEWS := {
	"crank": [Vector3(-0.033, 0.108, 0.002), Vector3(0.56, 0.46, 1), 0.272],
	"rail": [Vector3(0.127, 0.015, 0.0), Vector3(0.40, 0.34, 1), 0.174],
}
const APART := 0.036


func add(path, lift):
	var doc := GLTFDocument.new()
	var data := GLTFState.new()
	if doc.append_from_file(path, data) != OK:
		return null
	var model = doc.generate_scene(data)
	model.position.y = lift
	viewport.add_child(model)
	prepare(model)
	return model


func run():
	studio()
	camera.environment.ambient_light_energy = 0.76
	for light in viewport.find_children("*", "DirectionalLight3D", true, false):
		light.light_energy *= 0.77
	await process_frame
	var args := OS.get_cmdline_user_args()
	var view = VIEWS[args[0]]
	viewport.size = Vector2i(1920, 1200)
	camera.size = view[2]
	camera.position = view[0] + view[1].normalized() * 1.25
	camera.look_at(view[0])
	for i in range(2, args.size()):
		var paths = args[i].split("+")
		var models := []
		for j in paths.size():
			var lift = 0.0 if paths.size() == 1 else APART * (1 - 2 * j)
			models.append(add(paths[j], lift))
		if models.has(null):
			quit(1)
			return
		for node in viewport.find_children("*", "Node3D", true, false):
			node.force_update_transform()
		for frame in 3:
			RenderingServer.force_draw(false)
		if viewport.get_texture().get_image().save_png(args[1].path_join("%02d.png" % (i - 2))) != OK:
			quit(1)
			return
		for model in models:
			model.free()
	quit()
