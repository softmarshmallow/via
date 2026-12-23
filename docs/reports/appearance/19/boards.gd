extends SceneTree
## Present the captured viewports, without re-lighting, compositing model parts or repainting.

const PAPER = Color("#f4f3ec")
const INK = Color("#15282c")
const DIM = Color("#506368")
const TEAL = Color("#076863")
const RULE = Color("#cbd2cd")
const GOLD = Color("#d88c27")
var canvas: SubViewport
var screens: String
var values: Dictionary
var maps := {}
var normal = SystemFont.new()
var bold = SystemFont.new()

func _initialize():
	run.call_deferred()

func rect(x, y, w, h, colour):
	var box = ColorRect.new()
	box.position = Vector2(x, y)
	box.size = Vector2(w, h)
	box.color = colour
	canvas.add_child(box)

func label(text, x, y, size, color = INK, strong = false, width = 0, align = HORIZONTAL_ALIGNMENT_LEFT):
	var line = Label.new()
	line.add_theme_font_override("font", bold if strong else normal)
	line.add_theme_font_size_override("font_size", size)
	line.add_theme_color_override("font_color", color)
	line.text = text
	line.position = Vector2(x, y)
	line.size.x = width
	line.horizontal_alignment = align
	canvas.add_child(line)

func photo(tag, shot, x, y, w, h, region = Rect2()):
	var name = screens + "/" + tag + "/" + shot + ".png"
	if not maps.has(name):
		var im = Image.load_from_file(name)
		im.generate_mipmaps()
		maps[name] = ImageTexture.create_from_image(im)
	var image = TextureRect.new()
	var frame = AtlasTexture.new()
	frame.atlas = maps[name]
	frame.region = region
	image.texture = frame
	image.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	image.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	image.position = Vector2(x, y)
	image.size = Vector2(w, h)
	canvas.add_child(image)

func start(w, h, topic, title, note):
	canvas = SubViewport.new()
	canvas.size = Vector2i(w, h)
	canvas.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	canvas.disable_3d = true
	root.add_child(canvas)
	rect(0, 0, w, h, PAPER)
	rect(48, 42, 42, 6, TEAL)
	label("VIA    /    APPEARANCE", 106, 29, 20, TEAL, true)
	label(topic, 40, 29, 20, TEAL, true, w-88, HORIZONTAL_ALIGNMENT_RIGHT)
	label(title, 46, 66, 49, INK, true)
	label(note, 49, 136, 23, DIM)
	rect(48, 186, w-96, 2, INK)

func save(name):
	for frame in 3:
		await RenderingServer.frame_post_draw
	var image = canvas.get_texture().get_image()
	if image.save_png(screens + "/" + name + ".png") != OK:
		quit(3)
		return
	canvas.free()

func placement():
	start(1400, 1410, "GODOT   /   SELECTED PLACEMENTS", "Two covers, three finishes",
		"Light stone marks shelter. Green marks exposure. The compass and the old spill stay in place.")
	label("Offline rebuild", 48, 206, 21, DIM, true)
	for i in 3:
		label(["Hand placed", "Generated", "Ordinary copy"][i], 328+244*i, 206, 21, DIM, true, 198, HORIZONTAL_ALIGNMENT_CENTER)
	label("Maps", 1062, 206, 21, DIM, true, 82, HORIZONTAL_ALIGNMENT_CENTER)
	label("Image data", 1168, 206, 21, DIM, true, 180, HORIZONTAL_ALIGNMENT_CENTER)
	var tags = ["stock", "west", "both", "middle", "undo"]
	var actions = ["Start", "Shift west cover", "Shift middle cover", "Reset west cover", "Reset middle cover"]
	var notes = ["Both centred", "500 mm right", "500 mm left", "Middle still offset", "Both centred again"]
	for i in 5:
		var top = 255 + 218*i
		var tag = tags[i]
		var item = values[tag]
		rect(48, top-10, 1304, 1, RULE)
		label("0%d" % (i+1), 48, top+42, 20, TEAL, true)
		label(actions[i], 48, top+75, 25, INK, true)
		label(notes[i], 48, top+114, 21, DIM)
		for j in 3:
			var left = 328 + 244*j
			if j == [-1, 0, 1, 0, 1][i]:
				rect(left-5, top-5, 208, 208, GOLD)
			photo(tag, "group", left, top, 198, 198, Rect2(38+400*j, 108, 324, 324))
		label(str(item.texture_resources), 1062, top+70, 42, TEAL, true, 82, HORIZONTAL_ALIGNMENT_CENTER)
		label("%.2f MiB" % (item.texture_image_bytes/1048576.0), 1168, top+81, 26, INK, true, 180, HORIZONTAL_ALIGNMENT_CENTER)
	rect(48, 1337, 1304, 1, RULE)
	rect(48, 1362, 17, 17, GOLD)
	label("Changed since the preceding rebuild", 81, 1355, 21, DIM)
	label("Decoded panel images only    /    512 × 512 RGB each", 620, 1355, 21, DIM, false, 732, HORIZONTAL_ALIGNMENT_RIGHT)
	await save("placement")

func delivery():
	start(1480, 1360, "GODOT   /   INSTALLED WHEEL", "What reached the game",
		"Each pair uses the same loaded model, lights and camera angle. The right view covers 3.25 times the width.")
	label("Asset", 48, 206, 21, DIM, true)
	label("Close view", 292, 206, 21, DIM, true)
	label("Play view", 870, 206, 21, DIM, true)
	var names = ["Outside model", "Walnut rail", "Ash rail", "Studio plaque"]
	var notes = ["Kenney · supplied PNG", "Original damage", "Stroke moved 128 mm", "Colour and gloss"]
	var tags = ["outside", "walnut", "ash", "studio"]
	for i in 4:
		var y = 255 + 267*i
		var tag = tags[i]
		var item = values[tag]
		rect(48, y-7, 1384, 1, RULE)
		label("0%d" % (i+1), 48, y+43, 19, TEAL, true)
		label(names[i], 48, y+80, 26, INK, true)
		label(notes[i], 48, y+122, 20, DIM)
		var maps_count = int(item.texture_resources)
		var unit = "map" if maps_count == 1 else "maps"
		label("%d %s   /   %d triangles" % [maps_count, unit, item.model_triangles], 48, y+161, 19, DIM)
		photo(tag, "close", 292, y, 560, 252)
		photo(tag, "play", 870, y, 560, 252)
	label("Godot 4.7.2    /    Compatibility    /    First model in each pack", 48, 1309, 19, DIM)
	await save("delivery")

func undo():
	start(1440, 1030, "GODOT   /   REPEATABILITY", "What a world ID cannot tell you",
		"Each row keeps its source world ID through an edit. The first and last frames match pixel for pixel on this device.")
	for i in 3:
		label(["Original", "Edited", "Undo"][i], 48+452*i, 204, 22, TEAL, true)
	label("01     Replace the timber and move one scratch 128 mm", 48, 258, 26, INK, true)
	for i in 3:
		var x = 48+452*i
		photo(["walnut", "ash", "restored"][i], "close", x, 314, 440, 198)
		label(["Walnut with the saved damage", "Ash with the chosen stroke", "Walnut restored"][i], x, 526, 20, DIM)
	rect(48, 577, 1344, 1, RULE)
	label("02     Change only the saved spill on the middle panel", 48, 599, 26, INK, true)
	for i in 3:
		var x = 48+452*i
		photo(["undo", "clean", "spill"][i], "close", x, 656, 440, 275, Rect2(360, 180, 480, 300))
		label(["Same shelter and compass", "Saved spill switched off", "Spill restored"][i], x, 945, 20, DIM)
	await save("undo")

func run():
	screens = OS.get_cmdline_user_args()[0] + "/screens"
	values = JSON.parse_string(FileAccess.get_file_as_string(screens + "/loaded.json")).cases
	for key in values:
		var row = values[key]
		row.texture_resources = row.textures.size()
		row.texture_image_bytes = 0
		for tex in row.textures:
			row.texture_image_bytes += tex.bytes
		row.model_triangles = 0
		for name in row.instances:
			for surface in row.surfaces[row.instances[name][0]]:
				row.model_triangles += surface.triangles
	for font in [normal, bold]:
		font.font_names = PackedStringArray(["Avenir Next", "Inter", "Noto Sans", "Arial"])
	bold.font_weight = 700
	await placement()
	if values.has("outside"):
		await delivery()
	await undo()
	quit()
