extends RefCounted
## Process-frame intervals in wall time. Keep samples in memory until the walk ends.

var game
var phase := "warmup"
var leg := "spawn"
var samples := []
var reloads := []
var last := 0
var origin := 0
var draws := 0
var loads := 0
var unloads := 0
var stalls := 0
var movement := 0
var streaming := 0
var tick_count := 0
var pre_draw := 0
var draw_usec := 0


func begin(scene) -> void:
	game = scene
	origin = Time.get_ticks_usec()
	last = origin
	draws = Engine.get_frames_drawn()
	if game.stream != null:
		loads = game.stream.loads
		unloads = game.stream.unloads
		stalls = game.stream.stalls
	game.get_tree().process_frame.connect(sample)
	RenderingServer.frame_pre_draw.connect(before_draw)
	RenderingServer.frame_post_draw.connect(after_draw)


func before_draw() -> void:
	pre_draw = Time.get_ticks_usec()


func after_draw() -> void:
	if pre_draw:
		draw_usec += Time.get_ticks_usec() - pre_draw
		pre_draw = 0


func moved(usec: int) -> void:
	tick_count += 1
	movement += usec
	if game.stream != null:
		streaming += game.stream.work_usec


func sample() -> void:
	var now := Time.get_ticks_usec()
	var pos: Vector2 = game.plan()
	var frames := Engine.get_frames_drawn()
	var row := {
		"phase": phase, "leg": leg, "t_us": now - origin, "interval_us": now - last,
		"xy_m": [snappedf(pos.x, 0.01), snappedf(pos.y, 0.01)], "ticks": tick_count,
		"draws": frames - draws, "draw_us": draw_usec, "move_us": movement,
		"focused": game.get_window().has_focus()
	}
	if game.stream != null:
		row.merge({"loads": game.stream.loads - loads, "unloads": game.stream.unloads - unloads,
			"stalls": game.stream.stalls - stalls, "stream_us": streaming})
		loads = game.stream.loads
		unloads = game.stream.unloads
		stalls = game.stream.stalls
	# The interval from setup to the first signal is partial.
	if last != origin:
		samples.append(row)
	last = now
	draws = frames
	movement = 0
	streaming = 0
	tick_count = 0
	draw_usec = 0


func finish(path: String) -> void:
	game.get_tree().process_frame.disconnect(sample)
	RenderingServer.frame_pre_draw.disconnect(before_draw)
	RenderingServer.frame_post_draw.disconnect(after_draw)
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify({
		"scene_load_us": game.load_usec, "whole": game.whole, "reloads": reloads,
		"renderer": RenderingServer.get_current_rendering_method(),
		"adapter": RenderingServer.get_video_adapter_name(), "samples": samples
	}))
	file.close()
