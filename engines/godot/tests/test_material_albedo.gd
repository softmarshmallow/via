extends SceneTree
## Build a real two-chunk world, change a pixel source at the same path, then reload it.
## Run with the Compatibility renderer and a display:
##   godot --path engines/godot --script res://tests/test_material_albedo.gd -- VIA_EXE TEST_DIR
## Both arguments are absolute paths; TEST_DIR should be a fresh directory.

const Loader := preload("res://addons/via_loader/loader.gd")
const Stream := preload("res://addons/via_loader/stream.gd")
const REPEAT_METRES := 2.5
const WORLD := """name = "material_albedo"
extent = [0, 0, 8, 4]
resolution = 1
chunk = 4
pack = "pack.toml"

[field.height]
role = "surface"
base = 0

[field.cover]
type = "weights"
role = "material"

[field.cover.then.tile]
paint = "tile"
mask = "= 1 - smoothstep(3, 4, x)"

[field.cover.then.plain]
paint = "plain"
mask = "= smoothstep(4, 5, x)"
"""
const PACK := """root = "art"

[material.tile]
colour = [0.5, 0.5, 0.5]
file = "tile.png"
repeat = %s

[material.plain]
colour = [0.2, 0.3, 0.4]
"""

var _failed := false


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2 or not args[0].is_absolute_path() or not args[1].is_absolute_path():
		printerr("Pass the absolute Via executable and a fresh absolute test directory after --.")
		quit(2)
		return
	var via := args[0]
	var dir := args[1]
	var build := dir.path_join("build")
	var art := dir.path_join("art")
	if DirAccess.make_dir_recursive_absolute(art) != OK \
			or not _write(dir.path_join("world.toml"), WORLD) \
			or not _write(dir.path_join("pack.toml"), PACK % REPEAT_METRES):
		printerr("Cannot write material test inputs in ", dir)
		quit(1)
		return
	var tile := Image.create_empty(4, 4, false, Image.FORMAT_RGBA8)
	var path := art.path_join("tile.png")
	tile.fill(Color.RED)
	if tile.save_png(path) != OK or not _build(via, dir, build):
		quit(1)
		return
	var before := Loader.new()
	var before_root := before.prepare(build)
	if before_root == null:
		printerr("Cannot prepare first material build: ", before.diags.records)
		quit(1)
		return
	get_root().add_child(before_root)
	var stream := Stream.new(before, before_root)
	stream.threaded = false
	stream.fill(Vector2.ZERO, INF)
	var textured := before_root.get_node_or_null("c_0_0")
	var plain := before_root.get_node_or_null("c_1_0")
	if stream.loaded.size() != 2 or textured == null or plain == null:
		printerr("Expected exactly two chunks, textured at (0, 0) and plain at (1, 0).")
		stream.end()
		before_root.free()
		quit(1)
		return
	var textured_id := textured.get_instance_id()
	var plain_id := plain.get_instance_id()
	_check_shader(before_root, Color.RED, "initial build")

	tile.fill(Color.BLUE)
	if tile.save_png(path) != OK or not _build(via, dir, build):
		stream.end()
		before_root.free()
		quit(1)
		return
	var after := Loader.new()
	var after_root := after.prepare(build)
	if after_root == null:
		printerr("Cannot prepare warm material build: ", after.diags.records)
		stream.end()
		before_root.free()
		quit(1)
		return
	get_root().add_child(after_root)
	var report := stream.reload(after, after_root)
	before_root.free()
	var new_textured := after_root.get_node_or_null("c_0_0")
	var kept_plain := after_root.get_node_or_null("c_1_0")
	_check("same-path pixel edit remakes exactly the textured chunk",
		report.made == [[0, 0]] and report.dropped.is_empty()
		and new_textured != null and new_textured.get_instance_id() != textured_id)
	_check("unrelated chunk keeps the same node after reload",
		report.kept == [[1, 0]] and kept_plain != null and kept_plain.get_instance_id() == plain_id)
	_check_shader(after_root, Color.BLUE, "warm rebuild")
	stream.end()
	after_root.free()
	if not _failed:
		print("PASS: built material albedo and warm reload")
	quit(1 if _failed else 0)


func _check_shader(world: Node3D, colour: Color, phase: String) -> void:
	var ground := world.get_node_or_null("c_0_0/ground") as MeshInstance3D
	var material := ground.material_override as ShaderMaterial if ground != null else null
	_check(phase + ": ground has one material layer",
		material != null and material.get_shader_parameter("count") == 1)
	if material == null:
		return
	var albedo := material.get_shader_parameter("albedo") as Texture2DArray
	var layer := albedo.get_layer_data(0) if albedo != null and albedo.get_layers() == 1 else null
	_check(phase + ": albedo shader layer contains the pack image's pixels",
		layer != null and not layer.is_empty() and layer.get_pixel(0, 0).is_equal_approx(colour))
	var params := material.get_shader_parameter("params") as ImageTexture
	var image := params.get_image() if params != null else null
	_check(phase + ": shader parameters enable the image and bind its repeat in metres",
		image != null and not image.is_empty() and image.get_pixel(0, 0).a == 1.0
		and is_equal_approx(image.get_pixel(0, 1).r, REPEAT_METRES))


func _build(via: String, dir: String, output: String) -> bool:
	var logs: Array = []
	var status := OS.execute(via, ["build", dir.path_join("world.toml"), "--out", output,
		"--store", dir.path_join("store")], logs, true)
	if status != 0:
		printerr("via build exited ", status, ": ", "".join(logs))
	return status == 0


func _write(path: String, content: String) -> bool:
	var file := FileAccess.open(path, FileAccess.WRITE)
	return file != null and file.store_string(content)


func _check(label: String, result: bool) -> void:
	print("%s %s" % ["ok" if result else "FAIL", label])
	_failed = _failed or not result
