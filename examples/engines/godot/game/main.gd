extends Node3D

const Loader := preload("res://addons/via_loader/loader.gd")
const Stream := preload("res://addons/via_loader/stream.gd")
const Minimap := preload("res://addons/via_loader/minimap.gd")
const BINDINGS := {
	"lamp": "res://lamp.tscn", "bracket": "res://bracket.tscn", "sign": "res://sign.tscn",
	"bay": "res://bay.tscn", "return_sign": "res://return_sign.tscn"
}
const OPTIONS := {"features": true, "water": "tag:water_level"}
const RADIUS := 24.0

# The rotating map can place half a label beyond the edge of this narrow valley.
# Keep the turn visible there and show the names on the north-up map.
class PlayerMap extends Minimap:
	func shown_labels() -> Array:
		return super.shown_labels() if full else []


@export var brightness: Dictionary
@onready var player: CharacterBody3D = $Player
@onready var eye: Camera3D = $Player/Eye
var world: Node3D
var map: Minimap
var stream: Stream
var reader: Loader
var automated := false
var timed := false
var load_usec := 0
var whole := false
var walker := preload("res://walk.gd").new()


func selected() -> String:
	var folder := "res://worlds"
	if not OS.has_feature("editor"):
		folder = OS.get_executable_path().get_base_dir().path_join("worlds")
		if OS.get_name() == "macOS":
			folder = OS.get_executable_path().get_base_dir().path_join("../Resources/worlds").simplify_path()
	return folder.path_join(FileAccess.get_file_as_string(folder.path_join("current.txt")).strip_edges())


func _ready() -> void:
	var started := Time.get_ticks_usec()
	var args := OS.get_cmdline_user_args()
	timed = "--trace" in args
	var validate := args.find("--validate")
	automated = validate >= 0 or "--walk" in args
	whole = "--whole" in args or validate >= 0
	var err := load_world(args[validate + 1] if validate >= 0 else selected())
	if not err.is_empty():
		printerr(err)
		get_tree().quit(1)
		return
	if validate >= 0:
		print("PASS import ", world.get_meta("id"))
		get_tree().quit()
		return
	reset_player()
	load_usec = Time.get_ticks_usec() - started
	if automated:
		walker.run.call_deferred(self, args)
	else:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func load_world(folder: String, bindings := BINDINGS) -> String:
	# Read every dependency of the proposed replacement before retiring the current world.
	var next := Loader.new()
	next.scene_bindings = bindings
	var incoming := next.make(folder, OPTIONS) if whole else next.prepare(folder, OPTIONS)
	var minimap := PlayerMap.new()
	var err := next.option_error
	if next.diags.errors():
		err = JSON.stringify(next.diags.records)
	if incoming != null and err.is_empty():
		err = minimap.read(folder)
	if incoming != null and err.is_empty():
		# A valid Via world can lack this game's spawn or destination.
		for id in ["workshop", "overlook", "crossing"]:
			if not incoming.get_node_or_null("features/" + id) is Marker3D:
				err = "world.toml: restore the point [feature.%s] before reloading" % id
				break
		for id in ["bridge", "return_lane"]:
			if not incoming.get_node_or_null("features/" + id) is Path3D:
				err = "world.toml: restore the path [feature.%s] before reloading" % id
				break
	if incoming == null or not err.is_empty():
		if incoming != null:
			incoming.free()
		minimap.free()
		return "%s: %s" % [folder, err]
	if not whole:
		if stream == null:
			stream = Stream.new(next, incoming, RADIUS)
			# Timed runs use the same asynchronous policy as a player.
			stream.lockstep = automated and (not timed or "--lockstep" in OS.get_cmdline_user_args())
		else:
			var delta := stream.reload(next, incoming)
			print("Reloaded chunks ", JSON.stringify(delta))
	if world != null:
		world.free()
		map.free()
	reader = next
	world = incoming
	map = minimap
	add_child(world)
	$HUD.add_child(map)
	eye.make_current()
	return ""


func reset_player() -> void:
	player.position = world.get_node("features/workshop").position + Vector3.UP * 0.08
	player.velocity = Vector3.ZERO
	player.rotation.y = -PI / 2
	eye.rotation.x = -0.08
	if stream != null:
		stream.fill(plan(), RADIUS)


func plan() -> Vector2:
	return Vector2(player.position.x, -player.position.z)


func _unhandled_input(event: InputEvent) -> void:
	if automated:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		if event.keycode == KEY_R:
			var err := load_world(selected())
			if err.is_empty():
				reset_player()
			else:
				printerr(err)
	if event is InputEventMouseButton and event.pressed:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		player.rotate_y(-event.relative.x * 0.003)
		eye.rotation.x = clampf(eye.rotation.x - event.relative.y * 0.003, -1.3, 1.3)


func _physics_process(dt: float) -> void:
	if automated or world == null:
		return
	var turn := Input.get_axis("ui_right", "ui_left")
	player.rotate_y(turn * dt * 2)
	var x := int(Input.is_physical_key_pressed(KEY_D)) - int(Input.is_physical_key_pressed(KEY_A))
	var z := int(Input.is_physical_key_pressed(KEY_S)) - int(Input.is_physical_key_pressed(KEY_W))
	var speed := 8.0 if Input.is_physical_key_pressed(KEY_SHIFT) else 4.5
	move(player.basis * Vector3(x, 0, z).normalized() * speed, dt)
	if player.position.y < -5.0:
		reset_player()


func move(direction: Vector3, dt: float) -> void:
	if stream != null:
		stream.update(plan())
	player.velocity.x = direction.x
	player.velocity.z = direction.z
	player.velocity.y = minf(0, player.velocity.y) - 14 * dt
	player.move_and_slide()
	map.set_walker(plan(), Vector2(-player.basis.z.x, player.basis.z.z), player.position.y)


func _exit_tree() -> void:
	if stream != null:
		stream.end()
