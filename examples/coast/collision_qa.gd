extends SceneTree

const CELL: float = 0.5
const RADIUS: float = 0.33
const PLAYER_HEIGHT: float = 1.8
const FLOOR_GAP: float = 0.08
const MAX_GRADE: float = 0.65
const MAX_STEP: float = 0.23
const HEADROOM_CAST: float = 5.0
const REPORT_PREFIX: String = "COAST_COLLISION_REPORT "
const DIRECTIONS: Array[Vector2i] = [
	Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1),
	Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1),
]

var space: PhysicsDirectSpaceState3D
var capsule: CapsuleShape3D = CapsuleShape3D.new()
var query: PhysicsShapeQueryParameters3D = PhysicsShapeQueryParameters3D.new()
var floor_z: float
var min_column: Vector2i
var max_column: Vector2i
var min_height: float = INF
var max_height: float = -INF
var mesh_counts: Dictionary = {}
var columns: Dictionary = {}
var floors: Array[Vector3] = []
var cell_by_floor: Array[Vector2i] = []


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.size() != 2:
		push_error("Expected the mesh exchange path and variant name.")
		quit(2)
		return
	var exchange: Variant = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	if not exchange is Dictionary or exchange.get("frame") != "east_north_up":
		push_error("Expected a coast mesh exchange in east_north_up coordinates.")
		quit(2)
		return

	_add_geometry(exchange)
	await physics_frame
	await physics_frame
	space = root.world_3d.direct_space_state
	capsule.radius = RADIUS
	capsule.height = PLAYER_HEIGHT
	query.shape = capsule
	query.collision_mask = 1

	var variant: String = args[1]
	var report: Dictionary = _check_cave(variant)
	report["engine"] = Engine.get_version_info()["string"]
	report["mesh_triangles"] = mesh_counts
	report["passed"] = report["failures"].is_empty()
	print(REPORT_PREFIX + JSON.stringify(report))
	quit(0 if report["passed"] else 1)


func _add_geometry(exchange: Dictionary) -> void:
	var survey: Dictionary = exchange["survey"]
	var mouth_east: float = survey["mouth"][0]
	var mouth_north: float = survey["mouth"][1]
	var heading: Vector2 = Vector2(survey["heading"][0], survey["heading"][1]).normalized()
	var right: Vector2 = Vector2(heading.y, -heading.x)
	floor_z = float(survey["floor_z"])
	var low: Vector2 = Vector2(INF, INF)
	var high: Vector2 = Vector2(-INF, -INF)
	for name: String in exchange["meshes"]:
		var data: Dictionary = exchange["meshes"][name]
		var vertices: PackedVector3Array = []
		for point: Array in data["vertices"]:
			var delta: Vector2 = Vector2(float(point[0]) - mouth_east, float(point[1]) - mouth_north)
			var local: Vector2 = Vector2(delta.dot(right), -delta.dot(heading))
			var y: float = float(point[2]) - floor_z
			vertices.append(Vector3(local.x, y, local.y))
			low = low.min(local)
			high = high.max(local)
			min_height = minf(min_height, y)
			max_height = maxf(max_height, y)
		var faces: PackedVector3Array = []
		for triangle: Array in data["triangles"]:
			for index: int in triangle:
				faces.append(vertices[index])
		if faces.is_empty():
			continue
		var shape: ConcavePolygonShape3D = ConcavePolygonShape3D.new()
		shape.backface_collision = true
		shape.set_faces(faces)
		var body: StaticBody3D = StaticBody3D.new()
		body.name = name.validate_node_name()
		var collision: CollisionShape3D = CollisionShape3D.new()
		collision.shape = shape
		body.add_child(collision)
		root.add_child(body)
		mesh_counts[name] = faces.size() / 3
	min_column = Vector2i((low / CELL).floor()) - Vector2i.ONE
	max_column = Vector2i((high / CELL).ceil()) + Vector2i.ONE


func _ray(from: Vector3, to: Vector3) -> Dictionary:
	var ray: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(from, to, 1)
	ray.hit_back_faces = true
	return space.intersect_ray(ray)


func _set_capsule(feet: Vector3) -> void:
	query.transform = Transform3D(Basis.IDENTITY, feet + Vector3.UP * (capsule.height * 0.5 + FLOOR_GAP))


func _fits(feet: Vector3) -> bool:
	_set_capsule(feet)
	return space.intersect_shape(query, 1).is_empty()


func _sweep(from: Vector3, to: Vector3) -> float:
	_set_capsule(from)
	query.motion = to - from
	var result: PackedFloat32Array = space.cast_motion(query)
	query.motion = Vector3.ZERO
	return result[0]


func _point(east: float, north: float, up: float = 0.0) -> Vector3:
	return Vector3(east, up, -north)


func _walkable_floors(column: Vector2i) -> void:
	var x: float = column.x * CELL
	var z: float = column.y * CELL
	var top: Vector3 = Vector3(x, max_height + 1.0, z)
	var bottom: Vector3 = Vector3(x, min_height - 1.0, z)
	var accepted: Array[int] = []
	while top.y > bottom.y:
		var hit: Dictionary = _ray(top, bottom)
		if hit.is_empty():
			break
		var floor_point: Vector3 = hit["position"]
		var normal: Vector3 = hit["normal"]
		if normal.y >= 0.8 and _fits(floor_point):
			accepted.append(floors.size())
			floors.append(floor_point)
			cell_by_floor.append(column)
		top.y = floor_point.y - 0.025
	if not accepted.is_empty():
		columns[column] = accepted


func _nearest_floor(point: Vector3) -> int:
	var column: Vector2i = Vector2i(roundi(point.x / CELL), roundi(point.z / CELL))
	var best: float = 0.45
	var result: int = -1
	for index: int in columns.get(column, []):
		var difference: float = absf(floors[index].y - point.y)
		if difference < best:
			best = difference
			result = index
	return result


func _can_walk(from: Vector3, to: Vector3) -> bool:
	var delta: Vector3 = to - from
	var distance: float = Vector2(delta.x, delta.z).length()
	if absf(delta.y) > MAX_GRADE * distance:
		return false
	var midpoint: Vector3 = from.lerp(to, 0.5)
	var support: Dictionary = _ray(midpoint + Vector3.UP * 0.12, midpoint - Vector3.UP * MAX_STEP)
	if support.is_empty() or Vector3(support["normal"]).y < 0.8:
		return false
	if _sweep(from, to) >= 0.999:
		return true
	# A walk may step onto a low lip. Sweep vertically, across and down at both ends.
	var high: float = maxf(from.y, to.y)
	var start_high: Vector3 = Vector3(from.x, high + MAX_STEP, from.z)
	var finish_high: Vector3 = Vector3(to.x, high + MAX_STEP, to.z)
	return (
		absf(delta.y) <= MAX_STEP
		and _fits(start_high) and _fits(finish_high)
		and _sweep(from, start_high) >= 0.999
		and _sweep(start_high, finish_high) >= 0.999
		and _sweep(finish_high, to) >= 0.999
	)


func _component(start: int) -> Dictionary:
	if start < 0:
		return {}
	var parents: Dictionary = {start: -1}
	var queue: Array[int] = [start]
	var cursor: int = 0
	while cursor < queue.size():
		var current: int = queue[cursor]
		cursor += 1
		for step: Vector2i in DIRECTIONS:
			for neighbor: int in columns.get(cell_by_floor[current] + step, []):
				if not parents.has(neighbor) and _can_walk(floors[current], floors[neighbor]):
					parents[neighbor] = current
					queue.append(neighbor)
	return parents


func _witness(parents: Dictionary, target: int) -> Array:
	var path: Array = []
	var at: int = target
	while at >= 0 and parents.has(at):
		var point: Vector3 = floors[at]
		path.append([snappedf(point.x, 0.01), snappedf(-point.z, 0.01), snappedf(point.y + floor_z, 0.01)])
		at = parents[at]
	path.reverse()
	return path


func _ceiling(point: Vector3) -> Variant:
	var hit: Dictionary = _ray(point + Vector3.UP * 0.3, point + Vector3.UP * (max_height + 5.0))
	if hit.is_empty():
		return null
	return snappedf(Vector3(hit["position"]).y - point.y, 0.001)


func _check_cave(variant: String) -> Dictionary:
	var failures: Array[String] = []
	var throat: Vector3 = _point(0.0, 4.0)
	var clearance: Variant = _ceiling(throat)
	var throat_fits: bool = _fits(throat)
	var upward_sweep: float = _sweep(throat, throat + Vector3.UP * HEADROOM_CAST) if throat_fits else 0.0
	capsule.height = 4.2
	var tall_fits: bool = _fits(throat)
	capsule.height = PLAYER_HEIGHT
	if clearance == null or clearance <= 0.6 or clearance >= 4.0 or tall_fits:
		failures.append("throat lacks a low collision ceiling")
	if variant == "low_roof":
		if throat_fits:
			failures.append("lowered roof admits the player capsule")
	elif not throat_fits or upward_sweep <= 0.0 or upward_sweep >= 0.8:
		failures.append("standard player cannot fit beneath the throat ceiling or sweep into it")

	var skylight: Vector3 = _point(-3.05, 26.25, 5.0)
	var sky_visible: bool = _ceiling(skylight) == null
	if not sky_visible:
		failures.append("skylight center is obstructed")
	var unexpected_sky: Array = []
	if _ceiling(_point(0.0, 10.0, 2.0)) == null:
		unexpected_sky.append([0, 10])
	for probe: Vector2i in [Vector2i(0, 34), Vector2i(-7, 27), Vector2i(7, 27)]:
		if _ceiling(_point(probe.x, probe.y, 5.0)) == null:
			unexpected_sky.append([probe.x, probe.y])
	for north: int in range(18, 34, 2):
		for east: int in range(-6, 8, 2):
			if Vector2(east - skylight.x, north + skylight.z).length() <= 4.25:
				continue
			if _ceiling(_point(east, north, 5.2)) == null:
				unexpected_sky.append([east, north])
	if not unexpected_sky.is_empty():
		failures.append("open sky outside the skylight footprint")

	for z: int in range(min_column.y, max_column.y + 1):
		for x: int in range(min_column.x, max_column.x + 1):
			_walkable_floors(Vector2i(x, z))
	var lower: int = _nearest_floor(_point(0.0, 22.0))
	var upper: int = _nearest_floor(_point(0.0, 22.0, 5.0))
	var upper_exit: int = _nearest_floor(_point(-6.0, 22.0, 5.0))
	var slab_clearance: Variant = _ceiling(_point(0.0, 22.0))
	if slab_clearance == null or slab_clearance <= 2.0 or slab_clearance > 5.0:
		failures.append("no solid overhead crossing above the lower floor")
	var entry_north: float = -2.0 if mesh_counts.has("Coastal Terrain") else 0.0
	var entrance: int = _nearest_floor(_point(0.0, entry_north))
	var mouth: int = _nearest_floor(_point(0.0, 0.0))
	var entrance_component: Dictionary = _component(entrance)
	var lower_component: Dictionary = entrance_component if entrance_component.has(lower) else _component(lower)
	var connected: bool = lower_component.has(upper)
	var exit_connected: bool = lower_component.has(upper_exit)
	if lower < 0 or upper < 0:
		failures.append("same-XY crossing lacks two capsule-clear walking surfaces")
	if upper_exit < 0:
		failures.append("no capsule-clear support at the upper exit")
	if entrance < 0 or mouth < 0 or not entrance_component.has(mouth):
		failures.append("no walkable approach to the cave mouth")
	var upper_component_size: int = 0
	if variant == "without_ramp":
		var upper_component: Dictionary = _component(upper)
		upper_component_size = upper_component.size()
		if not upper_component.has(upper_exit):
			failures.append("ramp removal also breaks the retained upper route")
	if variant != "low_roof" and not entrance_component.has(lower):
		failures.append("entrance cannot reach the lower floor")
	if variant == "with_ramp" and (not connected or not exit_connected):
		failures.append("entrance and lower floor cannot reach the upper crossing and exit")
	if variant == "without_ramp" and (connected or exit_connected):
		failures.append("upper floor is reachable after removing the ramp")
	if variant == "low_roof":
		if entrance_component.has(lower):
			failures.append("lowered roof admits an alternate entry route")
		if not connected or not exit_connected:
			failures.append("lowered roof also breaks the interior ramp route")
	return {
		"failures": failures,
		"player_height_m": PLAYER_HEIGHT,
		"player_diameter_m": 2.0 * RADIUS,
		"throat_headroom_m": clearance,
		"throat_fits_player": throat_fits,
		"throat_fits_4_2m_capsule": tall_fits,
		"upward_capsule_contact_travel_m": snappedf(upward_sweep * HEADROOM_CAST, 0.001),
		"skylight_open": sky_visible,
		"unexpected_sky_probes": unexpected_sky,
		"grid_spacing_m": CELL,
		"max_walk_grade_rise_over_run": MAX_GRADE,
		"max_step_m": MAX_STEP,
		"lower_to_crossing_underside_m": slab_clearance,
		"grid_bounds_local_east_north_m": [
			[min_column.x * CELL, -max_column.y * CELL],
			[max_column.x * CELL, -min_column.y * CELL],
		],
		"walkable_samples": floors.size(),
		"entry_north_m_relative_to_mouth": entry_north,
		"entrance_component_samples": entrance_component.size(),
		"upper_component_samples_without_ramp": upper_component_size if variant == "without_ramp" else null,
		"lower_component_samples": lower_component.size(),
		"lower_altitude_m": snappedf(floors[lower].y + floor_z, 0.001) if lower >= 0 else null,
		"upper_altitude_m": snappedf(floors[upper].y + floor_z, 0.001) if upper >= 0 else null,
		"lower_reachable_from_entrance": entrance_component.has(lower),
		"upper_reachable_from_lower": connected,
		"upper_exit_reachable_from_lower": exit_connected,
		"path_points_local_east_north_and_altitude_m": _witness(entrance_component, upper_exit),
	}
